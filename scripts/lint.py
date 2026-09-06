#!/usr/bin/env python
"""Local lint runner — mirrors the CI `lint` job in `.github/workflows/ci.yml`.

Usage:
    python scripts/lint.py

Runs, in order (stopping on the first failure, exactly like GitHub Actions):
    ruff check apps/backend/
    mypy --config-file apps/backend/pyproject.toml apps/backend/app

The repo root is resolved from this file, so the script works from any
working directory. It invokes `python -m ruff` / `python -m mypy`, so it
uses whatever Python environment you run it with — activate your virtualenv
(or pass its python explicitly) so ruff, mypy, and the mypy plugins
(pydantic, SQLAlchemy) are all importable.

Examples:
    # Windows (Git Bash or PowerShell), project venv:
    .venv/Scripts/python.exe scripts/lint.py

    # Unix / activated virtualenv:
    python scripts/lint.py
"""
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

# Keep in sync with the `lint` job in .github/workflows/ci.yml.
CHECKS: list[tuple[str, tuple[str, ...]]] = [
    ("ruff", ("check", "apps/backend/")),
    (
        "mypy",
        (
            "--config-file",
            "apps/backend/pyproject.toml",
            "apps/backend/app",
        ),
    ),
]


def main() -> int:
    for tool, args in CHECKS:
        cmd = " ".join((tool, *args))
        print(f"=== {cmd} ===", flush=True)
        result = subprocess.run(
            [sys.executable, "-m", tool, *args],
            cwd=REPO_ROOT,
        )
        if result.returncode != 0:
            print(
                f"FAILED: {cmd} (exit {result.returncode}) — "
                "stopping here, exactly like CI.",
                file=sys.stderr,
            )
            return result.returncode
    print("Lint passed: ruff and mypy are clean (same commands as CI).")
    return 0


if __name__ == "__main__":
    sys.exit(main())