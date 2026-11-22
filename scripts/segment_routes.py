#!/usr/bin/env python3
"""Segment Combine attempts and regular-season POST and GO plays."""

from __future__ import annotations

from typing import Any

import polars as pl

from routedna.analysis.cohort import (
    load_combine_traces,
    load_receivers,
    load_route_plays,
    load_tracking_for_plays,
    nullified_mask,
    seconds_from_start,
    segmentation_kwargs,
)
from routedna.analysis.phase_plot import write_phase_overlay
from routedna.analysis.segments import segment_combine, segment_plays, write_phase_tables
from routedna.config import Settings, load_settings
from routedna.features.experiment import load_experiment
from routedna.features.phases import clip_to_events, face_offense, segment_trace


def main() -> None:
    settings = load_settings()
    experiment = load_experiment(settings)
    print("Segment: loading cohort")
    receivers = load_receivers(settings, experiment)
    combine = load_combine_traces(settings, experiment, receivers)
    attempts = segment_combine(combine, experiment)
    plays = load_route_plays(settings, experiment, receivers)
    plays = plays.with_columns(nullified_mask(plays))
    n_nullified = int(plays.filter(pl.col("nullified")).height)
    primary = plays.filter(~pl.col("nullified"))
    print(f"Segment: {primary.height} primary plays, {n_nullified} nullified plays set aside")
    tracking = load_tracking_for_plays(settings, primary)
    play_rows = segment_plays(primary, tracking, experiment)
    paths = write_phase_tables(settings, attempts, play_rows)
    print(f"Wrote {paths['attempts']} and {paths['plays']}")
    _write_examples(settings, experiment, combine, primary, tracking)


def _write_examples(
    settings: Settings,
    experiment: dict[str, Any],
    combine: pl.DataFrame,
    plays: pl.DataFrame,
    tracking: pl.DataFrame,
) -> None:
    for drill in experiment["candidate_drills"]:
        subset = combine.filter(pl.col("drill_name") == drill).sort(
            ["nfl_id", "attempt", "event_id", "time"]
        )
        if subset.height == 0:
            continue
        identity_rows = subset.select(["nfl_id", "attempt", "event_id"]).unique(maintain_order=True)
        for identity in identity_rows.head(30).iter_rows(named=True):
            first = subset.filter(
                (pl.col("nfl_id") == identity["nfl_id"])
                & (pl.col("attempt") == identity["attempt"])
                & (pl.col("event_id") == identity["event_id"])
            )
            if _overlay_combine(
                first,
                experiment,
                f"{drill} | nfl_id {identity['nfl_id']}",
                settings.figures_dir / f"phases_{drill.lower()}.html",
            ):
                break
    if tracking.height == 0:
        return
    labeled = tracking.join(
        plays.select(["game_id", "play_id", "nfl_id", "route_ran", "play_direction"]),
        on=["game_id", "play_id", "nfl_id"],
        how="inner",
    )
    for route in (experiment["routes"]["breaking"], experiment["routes"]["control"]):
        route_frames = labeled.filter(pl.col("route_ran") == route).sort(
            ["game_id", "play_id", "nfl_id", "time"]
        )
        if route_frames.height == 0:
            continue
        keys = route_frames.select(["game_id", "play_id", "nfl_id", "play_direction"]).unique(
            maintain_order=True
        )
        for identity in keys.head(40).iter_rows(named=True):
            first = route_frames.filter(
                (pl.col("game_id") == identity["game_id"])
                & (pl.col("play_id") == identity["play_id"])
                & (pl.col("nfl_id") == identity["nfl_id"])
            )
            direction = identity["play_direction"]
            if _overlay_play(
                first,
                experiment,
                None if direction is None else str(direction),
                f"NFL {route} | nfl_id {identity['nfl_id']}",
                settings.figures_dir / f"phases_nfl_{route.lower()}.html",
            ):
                break


def _overlay_combine(frame: pl.DataFrame, experiment: dict[str, Any], title: str, path) -> bool:
    ordered = frame.sort("time")
    faced_x, faced_y = face_offense(ordered["x"].to_numpy(), ordered["y"].to_numpy(), None)
    result = segment_trace(
        faced_x,
        faced_y,
        seconds_from_start(ordered["time"].to_list()),
        **segmentation_kwargs(experiment),
    )
    if not result.get("stable"):
        return False
    write_phase_overlay(
        result["x_aligned"],
        result["y_aligned"],
        result["approach"],
        result["break_window"],
        result["exit"],
        title,
        path,
    )
    return True


def _overlay_play(
    frame: pl.DataFrame,
    experiment: dict[str, Any],
    direction: str | None,
    title: str,
    path,
) -> bool:
    ordered = frame.sort("time")
    bounds = clip_to_events(
        ordered["event"].to_list(),
        experiment["events"]["start"],
        experiment["events"]["end"],
    )
    if bounds is None:
        return False
    ordered = ordered.slice(bounds[0], bounds[1] - bounds[0])
    faced_x, faced_y = face_offense(ordered["x"].to_numpy(), ordered["y"].to_numpy(), direction)
    result = segment_trace(
        faced_x,
        faced_y,
        seconds_from_start(ordered["time"].to_list()),
        **segmentation_kwargs(experiment),
    )
    if not result.get("stable"):
        return False
    write_phase_overlay(
        result["x_aligned"],
        result["y_aligned"],
        result["approach"],
        result["break_window"],
        result["exit"],
        title,
        path,
    )
    return True


if __name__ == "__main__":
    main()
