#!/usr/bin/env python3
"""Exit non-zero when git is tracking competition data or credentials."""

from __future__ import annotations

import sys

from routedna.config import load_settings
from routedna.data.safety import git_tracked_paths, tracked_data_violations


def main() -> None:
    settings = load_settings()
    try:
        tracked = git_tracked_paths(settings.repo_root)
    except Exception as exc:
        print(f"Could not list git files: {exc}", file=sys.stderr)
        sys.exit(1)
    violations = tracked_data_violations(tracked)
    if violations:
        print("Tracked competition data or credentials:", file=sys.stderr)
        for path in violations:
            print(f"  {path}", file=sys.stderr)
        sys.exit(1)
    print("No tracked CSV, Parquet, archive, trajectory HTML, or credential files.")


if __name__ == "__main__":
    main()
