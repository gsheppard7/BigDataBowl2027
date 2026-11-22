"""Build attempt and play phase tables from the frozen rule."""

from __future__ import annotations

from typing import Any

import polars as pl

from routedna.analysis.cohort import segment_attempt_frame
from routedna.config import Settings
from routedna.features.experiment import load_experiment


def _record(
    keys: dict[str, Any], result: dict[str, object] | None, *, missing_reason: str
) -> dict[str, Any]:
    base = {
        "stable": False,
        "reason": missing_reason,
        "aligned": False,
        "censored_exit": True,
        "break_index": None,
        "approach_speed": None,
        "peak_braking": None,
        "speed_retention": None,
        "heading_change": None,
        "heading_change_signed": None,
        "path_length": None,
        "net_displacement": None,
        "path_ratio": None,
        "n_frames": 0,
    }
    if result is not None:
        for key in base:
            if key in result:
                base[key] = result[key]
    base.update(keys)
    return base


def segment_combine(traces: pl.DataFrame, experiment: dict[str, Any]) -> pl.DataFrame:
    rows: list[dict[str, Any]] = []
    if traces.height == 0:
        return pl.DataFrame()
    keys = ["nfl_id", "drill_name", "event_id", "attempt"]
    for part in traces.partition_by(keys, maintain_order=False):
        identity = {key: part[key][0] for key in keys}
        result = segment_attempt_frame(part, experiment, play_direction=None, clip_events=False)
        rows.append(_record(identity, result, missing_reason="no_frames"))
    return pl.DataFrame(rows)


def segment_plays(
    plays: pl.DataFrame, tracking: pl.DataFrame, experiment: dict[str, Any]
) -> pl.DataFrame:
    rows: list[dict[str, Any]] = []
    if plays.height == 0:
        return pl.DataFrame()
    lookup: dict[tuple[object, object, object], pl.DataFrame] = {}
    if tracking.height:
        for part in tracking.partition_by(["game_id", "play_id", "nfl_id"], maintain_order=False):
            lookup[(part["game_id"][0], part["play_id"][0], part["nfl_id"][0])] = part
    for index in range(plays.height):
        game_id = plays["game_id"][index]
        play_id = plays["play_id"][index]
        nfl_id = plays["nfl_id"][index]
        direction = plays["play_direction"][index] if "play_direction" in plays.columns else None
        frames = lookup.get((game_id, play_id, nfl_id))
        result = None
        reason = "no_tracking"
        if frames is not None:
            result = segment_attempt_frame(
                frames,
                experiment,
                play_direction=None if direction is None else str(direction),
                clip_events=True,
            )
            reason = "missing_snap_or_throw" if result is None else "ok"
        record = _record(
            {
                "game_id": game_id,
                "play_id": play_id,
                "nfl_id": nfl_id,
                "route_ran": plays["route_ran"][index],
                "draft_year": plays["draft_year"][index],
                "separation_at_pass_forward": plays["separation_at_pass_forward"][index],
                "nullified": bool(plays["nullified"][index])
                if "nullified" in plays.columns
                else False,
            },
            result,
            missing_reason=reason,
        )
        rows.append(record)
    return pl.DataFrame(rows)


def write_phase_tables(
    settings: Settings, attempts: pl.DataFrame, play_rows: pl.DataFrame
) -> dict[str, str]:
    settings.processed_dir.mkdir(parents=True, exist_ok=True)
    attempt_path = settings.processed_dir / "phase_attempts.parquet"
    play_path = settings.processed_dir / "phase_plays.parquet"
    attempts.write_parquet(attempt_path)
    play_rows.write_parquet(play_path)
    return {
        "attempts": settings.display_path(attempt_path),
        "plays": settings.display_path(play_path),
    }


def require_experiment(settings: Settings) -> dict[str, Any]:
    return load_experiment(settings)
