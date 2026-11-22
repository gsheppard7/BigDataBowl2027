#!/usr/bin/env python3
"""Compare derived movement with published speed, step distance, and direction."""

from __future__ import annotations

import polars as pl

from routedna.analysis.cohort import (
    load_combine_traces,
    load_receivers,
    load_route_plays,
    load_tracking_for_plays,
    primary_plays,
)
from routedna.analysis.sensor_report import score_groups, write_sensor_report
from routedna.config import load_settings
from routedna.features.experiment import load_experiment


def main() -> None:
    settings = load_settings()
    experiment = load_experiment(settings)
    print("Sensor check: loading receivers and Combine traces")
    receivers = load_receivers(settings, experiment)
    combine = load_combine_traces(settings, experiment, receivers)
    groups = {
        drill: score_groups(
            combine.filter(pl.col("drill_name") == drill),
            ["nfl_id", "drill_name", "event_id", "attempt"],
            experiment,
            drill,
        )
        for drill in experiment["candidate_drills"]
    }
    plays = primary_plays(load_route_plays(settings, experiment, receivers))
    limit = int(experiment["sensor_qc"]["nfl_plays_per_route"])
    sampled_parts = []
    for route in (experiment["routes"]["breaking"], experiment["routes"]["control"]):
        route_plays = plays.filter(pl.col("route_ran") == route)
        seasons = route_plays.select("season").unique().sort("season")["season"].to_list()
        per_season = max(1, limit // max(len(seasons), 1))
        for season in seasons:
            sampled_parts.append(
                route_plays.filter(pl.col("season") == season)
                .sort(["game_id", "play_id", "nfl_id"])
                .head(per_season)
            )
    sampled = pl.concat(sampled_parts) if sampled_parts else plays.head(0)
    print(f"Sensor check: loading {sampled.height} NFL plays")
    tracking = load_tracking_for_plays(settings, sampled)
    if tracking.height:
        labeled = tracking.join(
            sampled.select(["game_id", "play_id", "nfl_id", "route_ran"]),
            on=["game_id", "play_id", "nfl_id"],
            how="inner",
        )
        for route in (experiment["routes"]["breaking"], experiment["routes"]["control"]):
            groups[f"nfl_{route}"] = score_groups(
                labeled.filter(pl.col("route_ran") == route),
                ["game_id", "play_id", "nfl_id"],
                experiment,
                route,
            )
    write_sensor_report(settings, groups)
    print(f"Wrote {settings.display_path(settings.reports_dir / 'sensor_qc.md')}")


if __name__ == "__main__":
    main()
