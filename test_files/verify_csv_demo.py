"""CLI entry point for the local bundled CSV reference validation."""
import json
import sys

from demo_validation import verify


if __name__ == "__main__":
    report = verify()
    print(json.dumps(report, indent=2))
    sys.exit(not report["verified"])
