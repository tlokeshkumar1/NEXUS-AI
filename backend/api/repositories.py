"""Read-only inspection of operator-configured local Git repositories."""
import json
import os
import re
import subprocess
from pathlib import Path

from fastapi import HTTPException


def allowed_repositories() -> dict[str, Path]:
    value = os.getenv("NEXUS_REPOSITORIES", "{}")
    try:
        decoded = json.loads(value)
        if not isinstance(decoded, dict) or len(decoded) > 20:
            raise ValueError
        if not all(isinstance(k, str) and re.fullmatch("[a-z0-9_-]{1,40}", k) and isinstance(v, str) and Path(v).is_absolute() for k, v in decoded.items()):
            raise ValueError
        return {k: Path(v) for k, v in decoded.items()}
    except (ValueError, TypeError) as exc:
        raise HTTPException(503, "Repository configuration is invalid") from exc


def git_bytes(root: Path, *arguments: str) -> bytes:
    try:
        clean_env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
        result = subprocess.run(
            ["git", "--no-optional-locks", "-C", str(root), *arguments],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=True, timeout=5,
            env={**clean_env, "GIT_TERMINAL_PROMPT": "0", "GIT_NO_LAZY_FETCH": "1", "GIT_NO_REPLACE_OBJECTS": "1"}, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise HTTPException(422, "Configured Git repository is unavailable") from exc
    if len(result.stdout) > 250_000:
        raise HTTPException(413, "Repository inventory exceeds the local limit")
    return result.stdout


def git(root: Path, *arguments: str) -> str:
    return git_bytes(root, *arguments).decode("utf-8", errors="replace")


def _exact_root(alias: str) -> Path:
    root = allowed_repositories().get(alias)
    if root is None:
        raise HTTPException(404, "Repository not found")
    try:
        actual = root.resolve(strict=True)
        git_root = Path(git(actual, "rev-parse", "--show-toplevel").rstrip("\r\n")).resolve()
    except (OSError, ValueError) as exc:
        raise HTTPException(422, "Configured Git repository is unavailable") from exc
    if actual != git_root:
        raise HTTPException(422, "Repository must be configured at its exact root")
    return actual


def inventory(alias: str, branch: str | None = None) -> dict:
    actual = _exact_root(alias)
    branches = git(actual, "for-each-ref", "--count=100", "--format=%(refname:short)", "refs/heads").splitlines()
    ref = "HEAD"
    if branch is not None:
        if branch not in branches:
            raise HTTPException(404, "Local branch not found")
        ref = f"refs/heads/{branch}"
    commit = git(actual, "rev-parse", "--verify", "--end-of-options", f"{ref}^{{commit}}").strip()
    if not re.fullmatch(r"[a-f0-9]{40}|[a-f0-9]{64}", commit):
        raise HTTPException(422, "Repository revision unavailable")
    names = git(actual, "ls-tree", "-z", "--name-only", commit).split("\0")
    markers = {
        "Python": {"pyproject.toml", "requirements.txt", "setup.py", "backend"},
        "JavaScript / TypeScript": {"package.json", "tsconfig.json", "frontend"},
        "Java": {"pom.xml", "build.gradle", "build.gradle.kts"},
        "Go": {"go.mod"},
        "Rust": {"Cargo.toml"},
    }
    return {
        "alias": alias, "commit": commit, "branch": branch,
        "branches": branches, "branches_may_be_truncated": len(branches) == 100,
        "detected": [name for name, filenames in markers.items() if filenames.intersection(names)],
        "entries": [n for n in names if n and not n.startswith(".")][:100],
        "mode": "read-only committed tree",
    }


SOURCE_EXTENSIONS = {".py", ".js", ".jsx", ".ts", ".tsx", ".java", ".go", ".rs", ".cs", ".rb", ".php", ".kt", ".swift"}
EXCLUDED_DIRS = {"node_modules", "vendor", "venv", "dist", "build", "__pycache__", "target"}
TERM_STOP = {"about", "against", "application", "from", "should", "test", "that", "their", "this", "when", "with", "wrong"}


def inspect_revision(alias: str, commit: str, title: str, details: str) -> dict:
    """Return bounded path-level leads, never execute code or read working files."""
    if not re.fullmatch(r"[a-f0-9]{40}|[a-f0-9]{64}", commit):
        raise HTTPException(422, "Repository revision unavailable")
    root = _exact_root(alias)
    entries = git(root, "ls-tree", "-r", "-z", commit).split("\0")
    terms = sorted(set(re.findall(r"[a-z][a-z0-9]{3,31}", (title + " " + details).lower())) - TERM_STOP)[:24]
    hits, tests = [], []
    count = 0
    for entry in entries:
        meta, separator, name = entry.partition("\t")
        if not separator:
            continue
        mode, kind, oid = meta.split()
        parts = name.split("/")
        if (kind != "blob" or mode not in {"100644", "100755"}
                or any(part.startswith(".") or part.lower() in EXCLUDED_DIRS for part in parts)
                or any(ord(ch) < 32 or ord(ch) == 127 for ch in name) or len(name) > 240
                or not re.fullmatch(r"[a-f0-9]{40}|[a-f0-9]{64}", oid)):
            continue
        if Path(parts[-1]).suffix.lower() not in SOURCE_EXTENSIONS:
            continue
        count += 1
        words = set(re.findall(r"[a-z0-9]+", re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", name).lower()))
        matched = sorted(words.intersection(terms))
        is_test = bool(words.intersection({"test", "tests", "spec", "specs"}))
        lead = {"path": name, "object": oid, "matched_terms": matched}
        if matched and not is_test:
            hits.append(lead)
        if is_test:
            tests.append(lead)

    def choose(leads):
        return sorted(leads, key=lambda lead: (-len(lead["matched_terms"]), lead["path"]))[:8]

    return {"revision": commit, "source_paths_examined": count, "source_leads": choose(hits),
            "test_leads": choose(tests),
            "scope": "Filename evidence from the pinned Git tree; leads are not a root-cause finding."}
