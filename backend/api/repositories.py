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


def git(root: Path, *arguments: str) -> str:
    try:
        clean_env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
        result = subprocess.run(
            ["git", "--no-optional-locks", "-C", str(root), *arguments],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=True, timeout=5,
            env={**clean_env, "GIT_TERMINAL_PROMPT": "0"}, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise HTTPException(422, "Configured Git repository is unavailable") from exc
    if len(result.stdout) > 250_000:
        raise HTTPException(413, "Repository inventory exceeds the local limit")
    return result.stdout.decode("utf-8", errors="replace")


def inventory(alias: str, branch: str | None = None) -> dict:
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
