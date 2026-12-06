"""Narrow, syntax-only defensive gate; no execution and no source in findings."""
import ast
from collections import Counter

MAX_SOURCE_BYTES = 64 * 1024
RESTRICTED_MODULES = {"ctypes", "pickle", "socket", "subprocess"}
DYNAMIC_CALLS = {"eval", "exec", "compile", "__import__"}


def _indicators(tree):
    findings = Counter()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for item in node.names:
                if item.name.split(".")[0] in RESTRICTED_MODULES:
                    findings[("restricted_import", item.name)] += 1
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            if module.split(".")[0] in RESTRICTED_MODULES:
                for item in node.names:
                    findings[("restricted_import", module + "." + item.name)] += 1
        elif isinstance(node, ast.Call):
            target = node.func
            name = target.id if isinstance(target, ast.Name) else target.attr if isinstance(target, ast.Attribute) else ""
            if name in DYNAMIC_CALLS:
                findings[("dynamic_execution", name)] += 1
    return findings


def review_python_change(baseline: bytes, candidate: bytes) -> dict:
    """Compare pre/post policy indicators; this does not prove safety."""
    result = {"policy": "python-syntax-delta.v1", "status": "blocked", "findings": []}
    if max(len(baseline), len(candidate)) > MAX_SOURCE_BYTES:
        result["findings"] = ["source_too_large"]
        return result
    try:
        before = _indicators(ast.parse(baseline))
        after = _indicators(ast.parse(candidate))
    except (SyntaxError, ValueError, RecursionError):
        result["findings"] = ["source_not_parseable"]
        return result
    result["findings"] = sorted({rule for rule, _ in after - before})
    if not result["findings"]:
        result["status"] = "passed"
    return result
