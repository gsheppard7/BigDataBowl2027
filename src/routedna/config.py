"""Repository paths and the confirmed column-mapping checklist."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

EXPECTED_FILES: tuple[str, ...] = (
    "players.csv",
    "combine_results.csv",
    "combine_tracking.csv",
    "player_play.csv",
    "games.csv",
    "player_career_successes.csv",
    "game_tracking_2023.csv",
    "game_tracking_2024.csv",
    "game_tracking_2025.csv",
)

# Token used by the competition CSVs for missing values. "N" and "FALSE" are real codes.
NULL_TOKEN = "NA"

# Files at least this large use sampled cardinality for non-key columns.
LARGE_FILE_BYTES = 20_000_000

# Quick mode reads this many records from each game-tracking file.
QUICK_TRACKING_ROWS = 200_000


@dataclass(frozen=True)
class Settings:
    """Locations for code, docs, and the local data directory."""

    repo_root: Path
    data_dir: Path
    raw_dir: Path
    interim_dir: Path
    processed_dir: Path
    metadata_dir: Path
    outputs_dir: Path
    figures_dir: Path
    reports_dir: Path
    docs_dir: Path
    mappings_path: Path
    aliases_path: Path

    def display_path(self, path: Path) -> str:
        """Return a repo-relative path when the location lives inside the repo."""
        try:
            return str(path.resolve().relative_to(self.repo_root.resolve()))
        except ValueError:
            return str(path)


def find_repo_root(start: Path | None = None) -> Path:
    """Walk upward until a directory contains both pyproject.toml and config/paths.yaml."""
    starts: list[Path] = []
    if start is not None:
        starts.append(start if start.is_dir() else start.parent)
    starts.append(Path.cwd())
    starts.append(Path(__file__).resolve().parent)
    seen: set[Path] = set()
    for origin in starts:
        for parent in [origin, *origin.parents]:
            if parent in seen:
                continue
            seen.add(parent)
            if (parent / "pyproject.toml").is_file() and (
                parent / "config" / "paths.yaml"
            ).is_file():
                return parent
    raise FileNotFoundError(
        "Could not find the RouteDNA repo root (pyproject.toml and config/paths.yaml)."
    )


def _resolve_data_dir(repo_root: Path, configured: str | None) -> Path:
    env = os.environ.get("ROUTEDNA_DATA_DIR")
    raw = env if env else (configured or "data")
    path = Path(raw).expanduser()
    if not path.is_absolute():
        path = repo_root / path
    return path.resolve()


def load_settings(repo_root: Path | None = None) -> Settings:
    """Load paths. ROUTEDNA_DATA_DIR wins over config/paths.yaml."""
    root = (repo_root or find_repo_root()).resolve()
    paths_file = root / "config" / "paths.yaml"
    configured = "data"
    if paths_file.is_file():
        payload = yaml.safe_load(paths_file.read_text(encoding="utf-8")) or {}
        if not isinstance(payload, dict):
            raise ValueError(f"{paths_file} must contain a mapping")
        configured = str(payload.get("data_dir") or "data")
    data_dir = _resolve_data_dir(root, configured)
    return Settings(
        repo_root=root,
        data_dir=data_dir,
        raw_dir=data_dir / "raw",
        interim_dir=data_dir / "interim",
        processed_dir=data_dir / "processed",
        metadata_dir=data_dir / "metadata",
        outputs_dir=root / "outputs",
        figures_dir=root / "outputs" / "figures",
        reports_dir=root / "outputs" / "reports",
        docs_dir=root / "docs",
        mappings_path=root / "config" / "column_mappings.yaml",
        aliases_path=root / "config" / "drill_aliases.yaml",
    )


def with_data_dir(settings: Settings, data_dir: Path) -> Settings:
    """Return settings that read and write data under a different data directory."""
    data_dir = data_dir.expanduser().resolve()
    return Settings(
        repo_root=settings.repo_root,
        data_dir=data_dir,
        raw_dir=data_dir / "raw",
        interim_dir=data_dir / "interim",
        processed_dir=data_dir / "processed",
        metadata_dir=data_dir / "metadata",
        outputs_dir=settings.outputs_dir,
        figures_dir=settings.figures_dir,
        reports_dir=settings.reports_dir,
        docs_dir=settings.docs_dir,
        mappings_path=settings.mappings_path,
        aliases_path=settings.aliases_path,
    )


def load_yaml(path: Path) -> dict[str, Any]:
    payload = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"{path} must contain a YAML mapping")
    return payload


def load_mappings(settings: Settings) -> dict[str, Any]:
    if not settings.mappings_path.is_file():
        raise FileNotFoundError(f"Missing column mapping checklist: {settings.mappings_path}")
    return load_yaml(settings.mappings_path)


def column_defaults(raw: dict[str, Any] | None) -> dict[str, Any]:
    """Fill a mapping entry so later code can read a stable set of keys."""
    raw = raw or {}
    return {
        "role": raw.get("role", "ignore-pending-review"),
        "semantic": raw.get("semantic", ""),
        "units": raw.get("units", "unknown"),
        "unit_confidence": raw.get("unit_confidence", "unverified"),
        "cardinality": raw.get("cardinality", "sample_if_large"),
        "provenance": raw.get("provenance", "unverified"),
        "description": raw.get("description", ""),
        "vocabulary": bool(raw.get("vocabulary", False)),
        "suppress_values": bool(raw.get("suppress_values", False)),
        "range": bool(raw.get("range", False)),
        "quality_note": raw.get("quality_note") or "",
        "format": raw.get("format") or "",
    }
