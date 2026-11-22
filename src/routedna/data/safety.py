"""Fail if competition extracts or credentials are tracked by git."""

from __future__ import annotations

import subprocess
from pathlib import Path


def tracked_data_violations(paths: list[str]) -> list[str]:
    """Return tracked paths that should stay out of git."""
    violations: list[str] = []
    for raw in paths:
        path = raw.strip()
        if not path or path.endswith(".gitkeep"):
            continue
        name = Path(path).name
        suffix = Path(path).suffix.lower()
        if name in {".env", "kaggle.json"} or path.endswith("kaggle.json"):
            violations.append(path)
            continue
        if suffix in {".csv", ".parquet", ".zip", ".7z"}:
            violations.append(path)
            continue
        if path.startswith("outputs/figures/") and suffix == ".html":
            violations.append(path)
    return violations


def git_tracked_paths(repo_root: Path) -> list[str]:
    result = subprocess.run(
        ["git", "ls-files"],
        cwd=repo_root,
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.splitlines()
