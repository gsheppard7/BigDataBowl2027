"""Load the wide-receiver traces used by the frozen experiment."""

from __future__ import annotations

from datetime import datetime
from typing import Any

import numpy as np
import polars as pl

from routedna.config import Settings
from routedna.data.load import collect_lf, scan_raw_csv
from routedna.features.phases import clip_to_events, face_offense, is_nullified, segment_trace
from routedna.features.sensor_qc import compare_trace

_NULLIFIED = {"Y", "TRUE", "T", "1"}


def load_receivers(settings: Settings, experiment: dict[str, Any]) -> pl.DataFrame:
    position = experiment["cohort"]["position"]
    players = collect_lf(
        scan_raw_csv(settings.raw_dir / "players.csv").select(
            ["nfl_id", "nfl_position", "draft_year", "draft_round"]
        )
    )
    return players.filter(pl.col("nfl_position") == position)


def load_route_plays(
    settings: Settings, experiment: dict[str, Any], receivers: pl.DataFrame
) -> pl.DataFrame:
    routes = [experiment["routes"]["breaking"], experiment["routes"]["control"]]
    plays = collect_lf(
        scan_raw_csv(settings.raw_dir / "player_play.csv").select(
            [
                "game_id",
                "play_id",
                "nfl_id",
                "route_ran",
                "separation_at_pass_forward",
                "play_nullified_by_penalty",
                "play_direction",
            ]
        )
    )
    games = collect_lf(
        scan_raw_csv(settings.raw_dir / "games.csv").select(["game_id", "season", "season_type"])
    )
    joined = plays.join(games, on="game_id", how="inner").join(
        receivers.select(["nfl_id", "draft_year", "draft_round"]),
        on="nfl_id",
        how="inner",
    )
    return joined.filter(
        (pl.col("season_type") == experiment["cohort"]["season_type"])
        & pl.col("route_ran").is_in(routes)
    )


def load_combine_traces(
    settings: Settings,
    experiment: dict[str, Any],
    receivers: pl.DataFrame,
) -> pl.DataFrame:
    drills = experiment["candidate_drills"]
    ids = receivers["nfl_id"].to_list()
    return collect_lf(
        scan_raw_csv(settings.raw_dir / "combine_tracking.csv")
        .filter(pl.col("entity_type") == experiment["cohort"]["entity_type"])
        .filter(pl.col("nfl_id").is_in(ids))
        .filter(pl.col("drill_name").is_in(drills))
        .select(
            ["nfl_id", "drill_name", "attempt", "event_id", "time", "x", "y", "s", "dis", "dir"]
        )
    )


def load_combine_measurements(settings: Settings, receivers: pl.DataFrame) -> pl.DataFrame:
    return collect_lf(
        scan_raw_csv(settings.raw_dir / "combine_results.csv")
        .select(["nfl_id", "forty", "ten_yd_split"])
        .filter(pl.col("nfl_id").is_in(receivers["nfl_id"].to_list()))
    )


def load_tracking_for_plays(
    settings: Settings,
    plays: pl.DataFrame,
    *,
    log: Any = print,
) -> pl.DataFrame:
    """Read only the tracked frames that belong to the selected plays."""
    frames: list[pl.DataFrame] = []
    if plays.height == 0 or "season" not in plays.columns:
        return pl.DataFrame()
    seasons = plays.select("season").unique().sort("season")
    for season in seasons["season"].to_list():
        path = settings.raw_dir / f"game_tracking_{int(season)}.csv"
        if not path.is_file():
            log(f"  missing {path.name}")
            continue
        keys = (
            plays.filter(pl.col("season") == season)
            .select(["game_id", "play_id", "nfl_id"])
            .unique()
        )
        log(f"  reading {path.name} for {keys.height} plays")
        part = collect_lf(
            scan_raw_csv(path)
            .select(["game_id", "play_id", "nfl_id", "time", "x", "y", "s", "dis", "dir", "event"])
            .join(keys.lazy(), on=["game_id", "play_id", "nfl_id"], how="inner")
        )
        frames.append(part)
    if not frames:
        return pl.DataFrame()
    return pl.concat(frames, how="vertical")


def seconds_from_start(times: list[object]) -> np.ndarray:
    parsed = [datetime.fromisoformat(str(value)) for value in times]
    origin = parsed[0]
    return np.array([(value - origin).total_seconds() for value in parsed], dtype=float)


def segmentation_kwargs(experiment: dict[str, Any]) -> dict[str, int | float]:
    rules = experiment["segmentation"]
    return {
        "smooth_window": int(rules["smooth_window"]),
        "smooth_polyorder": int(rules["smooth_polyorder"]),
        "min_speed": float(rules["min_speed"]),
        "break_half_window": int(rules["break_half_window"]),
        "min_break_radians": float(rules["min_break_radians"]),
        "approach_heading_frames": int(rules["approach_heading_frames"]),
        "min_frames": int(rules["min_frames"]),
        "min_approach_frames": int(rules["min_approach_frames"]),
        "min_exit_frames": int(rules["min_exit_frames"]),
    }


def segment_attempt_frame(
    frame: pl.DataFrame,
    experiment: dict[str, Any],
    *,
    play_direction: str | None = None,
    clip_events: bool = False,
) -> dict[str, object] | None:
    """Segment one sorted attempt. NFL traces can be clipped to the throw."""
    ordered = frame.sort("time")
    if clip_events:
        bounds = clip_to_events(
            ordered["event"].to_list(),
            experiment["events"]["start"],
            experiment["events"]["end"],
        )
        if bounds is None:
            return None
        ordered = ordered.slice(bounds[0], bounds[1] - bounds[0])
    if ordered.height < 2:
        return None
    x_raw = ordered["x"].to_numpy().astype(float)
    y_raw = ordered["y"].to_numpy().astype(float)
    x_arr, y_arr = face_offense(x_raw, y_raw, play_direction)
    result = segment_trace(
        x_arr,
        y_arr,
        seconds_from_start(ordered["time"].to_list()),
        **segmentation_kwargs(experiment),
    )
    result.pop("x_aligned", None)
    result.pop("y_aligned", None)
    result.pop("speed", None)
    return result


def sensor_kwargs(experiment: dict[str, Any]) -> dict[str, float | int]:
    rules = experiment["sensor_qc"]
    return {
        "min_speed": float(experiment["segmentation"]["min_speed"]),
        "min_compared_frames": int(rules["min_compared_frames"]),
        "max_speed_mae": float(rules["max_speed_mae"]),
        "max_path_relative_error": float(rules["max_path_relative_error"]),
        "max_heading_mae_deg": float(rules["max_heading_mae_deg"]),
    }


def score_trace_frame(frame: pl.DataFrame, experiment: dict[str, Any]) -> dict[str, object] | None:
    ordered = frame.sort("time")
    if ordered.height < 2:
        return None
    return compare_trace(
        ordered["x"].to_numpy().astype(float),
        ordered["y"].to_numpy().astype(float),
        seconds_from_start(ordered["time"].to_list()),
        ordered["s"].to_numpy().astype(float),
        ordered["dis"].to_numpy().astype(float),
        ordered["dir"].to_numpy().astype(float),
        **sensor_kwargs(experiment),
    )


def nullified_mask(frame: pl.DataFrame) -> pl.Series:
    if "play_nullified_by_penalty" not in frame.columns:
        return pl.Series("nullified", [False] * frame.height)
    values = frame["play_nullified_by_penalty"].cast(pl.Utf8).str.to_uppercase()
    return values.is_in(list(_NULLIFIED)).fill_null(False).alias("nullified")


def primary_plays(plays: pl.DataFrame) -> pl.DataFrame:
    """Regular-season route plays that a penalty did not nullify."""
    flagged = plays.with_columns(nullified_mask(plays))
    return flagged.filter(~pl.col("nullified"))


def is_play_nullified(value: object) -> bool:
    return is_nullified(value)
