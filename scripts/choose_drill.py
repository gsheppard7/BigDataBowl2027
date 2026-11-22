#!/usr/bin/env python3
"""Pick the Combine drill whose break is closest to regular-season POST."""

from __future__ import annotations

import polars as pl

from routedna.analysis.drill_choice import choose_drill, write_choice
from routedna.config import load_settings
from routedna.features.experiment import load_experiment


def main() -> None:
    settings = load_settings()
    experiment = load_experiment(settings)
    attempts_path = settings.processed_dir / "phase_attempts.parquet"
    plays_path = settings.processed_dir / "phase_plays.parquet"
    if not attempts_path.is_file() or not plays_path.is_file():
        raise SystemExit("Run scripts/segment_routes.py before choosing a drill.")
    attempts = pl.read_parquet(attempts_path)
    plays = pl.read_parquet(plays_path)
    choice = choose_drill(attempts, plays, experiment)
    write_choice(settings, choice)
    print(f"{choice['status']}: {choice.get('drill_name')}")
    print(f"Wrote {settings.display_path(settings.reports_dir / 'drill_choice.md')}")


if __name__ == "__main__":
    main()
