#!/usr/bin/env python3
"""Fit player-level mean, forty, and movement baselines."""

from __future__ import annotations

import json

import polars as pl

from routedna.analysis.baselines import build_player_table, run_models, write_baseline_report
from routedna.analysis.cohort import load_combine_measurements, load_receivers
from routedna.config import load_settings
from routedna.features.experiment import load_experiment


def main() -> None:
    settings = load_settings()
    experiment = load_experiment(settings)
    choice_path = settings.reports_dir / "drill_choice.json"
    attempts_path = settings.processed_dir / "phase_attempts.parquet"
    plays_path = settings.processed_dir / "phase_plays.parquet"
    if not choice_path.is_file() or not attempts_path.is_file() or not plays_path.is_file():
        raise SystemExit("Run scripts/segment_routes.py and scripts/choose_drill.py first.")
    choice = json.loads(choice_path.read_text(encoding="utf-8"))
    if choice.get("status") != "chosen":
        write_baseline_report(
            settings,
            {
                "status": "stopped",
                "reason": choice.get("reason")
                or "No drill was chosen, so the baselines were not fit.",
            },
        )
        print("Baselines not fit.")
        print(f"Wrote {settings.display_path(settings.reports_dir / 'baseline_results.md')}")
        return
    receivers = load_receivers(settings, experiment)
    measurements = load_combine_measurements(settings, receivers)
    table = build_player_table(
        pl.read_parquet(attempts_path),
        pl.read_parquet(plays_path),
        measurements,
        receivers,
        str(choice["drill_name"]),
        experiment["routes"]["breaking"],
    )
    settings.processed_dir.mkdir(parents=True, exist_ok=True)
    table_path = settings.processed_dir / "player_model_table.parquet"
    table.write_parquet(table_path)
    payload = run_models(table, experiment, str(choice["drill_name"]))
    write_baseline_report(settings, payload)
    print(f"Wrote {settings.display_path(settings.reports_dir / 'baseline_results.md')}")
    print(f"Wrote {settings.display_path(table_path)}")


if __name__ == "__main__":
    main()
