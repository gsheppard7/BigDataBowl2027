"""Local lookups for one receiver's movement traits and one plotted path.

These helpers feed the Streamlit viewer. They do not define a composite skill score.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import plotly.graph_objects as go
import polars as pl

from routedna.analysis.cohort import seconds_from_start
from routedna.analysis.phase_plot import build_phase_figure
from routedna.config import Settings
from routedna.features.experiment import load_experiment
from routedna.features.phases import clip_to_events, face_offense, segment_trace

TRAITS: tuple[str, ...] = (
    "approach_speed",
    "peak_braking",
    "speed_retention",
    "heading_change",
)

TRAIT_NOTES: dict[str, str] = {
    "approach_speed": "Median speed on the approach, yards/s. Higher is faster into the break.",
    "peak_braking": (
        "Most negative tangential acceleration in the break window, yards/s^2. "
        "A lower (more negative) value is a harder brake."
    ),
    "speed_retention": (
        "Exit speed divided by approach speed. Higher means more speed kept after the break."
    ),
    "heading_change": (
        "Absolute heading change across the break, radians. Higher is a sharper turn."
    ),
}


def percentile_rank(value: float | None, cohort: np.ndarray) -> float | None:
    """Share of finite cohort values strictly below ``value``, as a percent."""
    if value is None or not np.isfinite(value):
        return None
    finite = cohort[np.isfinite(cohort)]
    if finite.size == 0:
        return None
    return float(np.mean(finite < value) * 100.0)


def load_player_bundle(settings: Settings) -> dict[str, pl.DataFrame]:
    """Read the processed tables the viewer needs. Names stay in this process."""
    players = pl.read_parquet(settings.processed_dir / "players.parquet").select(
        ["nfl_id", "display_name", "draft_year", "draft_round", "nfl_position"]
    )
    attempts = pl.read_parquet(settings.processed_dir / "phase_attempts.parquet")
    plays = pl.read_parquet(settings.processed_dir / "phase_plays.parquet")
    model = pl.read_parquet(settings.processed_dir / "player_model_table.parquet")
    ids = set(attempts["nfl_id"].unique().to_list()) | set(model["nfl_id"].unique().to_list())
    roster = (
        players.filter(pl.col("nfl_id").is_in(sorted(ids)))
        .filter(pl.col("nfl_position") == "WR")
        .sort(["display_name", "nfl_id"])
    )
    return {
        "roster": roster,
        "attempts": attempts,
        "plays": plays,
        "model": model,
    }


def cohort_for(
    frame: pl.DataFrame,
    *,
    drill_name: str | None = None,
    route_ran: str | None = None,
) -> pl.DataFrame:
    """Stable rows for one drill or one route. The percentile base."""
    subset = frame.filter(pl.col("stable"))
    if drill_name is not None:
        subset = subset.filter(pl.col("drill_name") == drill_name)
    if route_ran is not None:
        subset = subset.filter(pl.col("route_ran") == route_ran)
        if "nullified" in subset.columns:
            subset = subset.filter(~pl.col("nullified"))
    return subset


def trait_rows(row: dict[str, Any], cohort: pl.DataFrame) -> list[dict[str, Any]]:
    """One display row per movement trait, with a cohort percentile."""
    rows = []
    for name in TRAITS:
        raw = row.get(name)
        value = None if raw is None else float(raw)
        if value is not None and not np.isfinite(value):
            value = None
        series = (
            cohort[name].to_numpy().astype(float)
            if name in cohort.columns and cohort.height
            else np.array([])
        )
        rows.append(
            {
                "trait": name,
                "value": value,
                "percentile": percentile_rank(value, series),
                "note": TRAIT_NOTES[name],
                "cohort_n": int(np.isfinite(series).sum()) if series.size else 0,
            }
        )
    return rows


def segment_combine_attempt(
    settings: Settings,
    *,
    nfl_id: int,
    drill_name: str,
    attempt: int,
    event_id: str,
) -> dict[str, Any]:
    """Re-segment one Combine attempt so the plot windows match the frozen rule."""
    experiment = load_experiment(settings)
    frame = (
        pl.scan_parquet(settings.processed_dir / "combine_tracking.parquet")
        .filter(pl.col("entity_type") == "PLAYER")
        .filter(pl.col("nfl_id") == nfl_id)
        .filter(pl.col("drill_name") == drill_name)
        .filter(pl.col("attempt") == attempt)
        .filter(pl.col("event_id") == event_id)
        .select(["time", "x", "y"])
        .collect()
        .sort("time")
    )
    if frame.height < 2:
        raise LookupError(f"No Combine frames for nfl_id {nfl_id} on {drill_name}.")
    faced_x, faced_y = face_offense(frame["x"].to_numpy(), frame["y"].to_numpy(), None)
    result = segment_trace(
        faced_x,
        faced_y,
        seconds_from_start(frame["time"].to_list()),
        **_segmentation_kwargs(experiment),
    )
    title = f"{drill_name} | attempt {attempt}"
    result["figure"] = _figure_from_result(result, title)
    result["title"] = title
    return result


def segment_nfl_play(
    settings: Settings,
    *,
    game_id: int,
    play_id: int,
    nfl_id: int,
    route_ran: str,
) -> dict[str, Any]:
    """Clip one regular-season route to snap through throw and segment it."""
    experiment = load_experiment(settings)
    season_rows = (
        pl.scan_parquet(settings.processed_dir / "games.parquet")
        .filter(pl.col("game_id") == game_id)
        .select("season")
        .collect()
    )
    if season_rows.height == 0:
        raise LookupError(f"No games row for game {game_id}.")
    season = int(season_rows["season"][0])
    tracking_path = settings.processed_dir / f"game_tracking_{season}.parquet"
    if not tracking_path.is_file():
        raise FileNotFoundError(tracking_path)
    frame = (
        pl.scan_parquet(tracking_path)
        .filter(pl.col("game_id") == game_id)
        .filter(pl.col("play_id") == play_id)
        .filter(pl.col("nfl_id") == nfl_id)
        .select(["time", "x", "y", "event"])
        .collect()
        .sort("time")
    )
    if frame.height < 2:
        raise LookupError(f"No tracking frames for game {game_id} play {play_id}.")
    direction_frame = (
        pl.scan_parquet(settings.processed_dir / "player_play.parquet")
        .filter(pl.col("game_id") == game_id)
        .filter(pl.col("play_id") == play_id)
        .filter(pl.col("nfl_id") == nfl_id)
        .select("play_direction")
        .collect()
    )
    direction = None
    if direction_frame.height and direction_frame["play_direction"][0] is not None:
        direction = str(direction_frame["play_direction"][0])
    bounds = clip_to_events(
        frame["event"].to_list(),
        experiment["events"]["start"],
        experiment["events"]["end"],
    )
    if bounds is None:
        raise LookupError("This play is missing ball_snap or pass_forward, so it was not clipped.")
    clipped = frame.slice(bounds[0], bounds[1] - bounds[0])
    faced_x, faced_y = face_offense(
        clipped["x"].to_numpy(), clipped["y"].to_numpy(), direction
    )
    result = segment_trace(
        faced_x,
        faced_y,
        seconds_from_start(clipped["time"].to_list()),
        **_segmentation_kwargs(experiment),
    )
    title = f"NFL {route_ran} | game {game_id} play {play_id}"
    result["figure"] = _figure_from_result(result, title)
    result["title"] = title
    return result


def _figure_from_result(result: dict[str, Any], title: str) -> go.Figure:
    aligned_x = result.get("x_aligned")
    aligned_y = result.get("y_aligned")
    if aligned_x is None or aligned_y is None:
        raise LookupError(result.get("reason") or "The trace could not be aligned.")
    return build_phase_figure(
        np.asarray(aligned_x),
        np.asarray(aligned_y),
        result["approach"],
        result["break_window"],
        result["exit"],
        title,
    )


def _segmentation_kwargs(experiment: dict[str, Any]) -> dict[str, int | float]:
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
