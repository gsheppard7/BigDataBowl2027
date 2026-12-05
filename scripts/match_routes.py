#!/usr/bin/env python3
"""Compare Combine GO_ROUTE_RIGHT with regular-season GO.

The dagger-versus-POST fit is left untouched. This script asks the same-route
question: does the Combine go drill predict NFL go movement and separation?

A go is not required to break. The primary table keeps every segmented trace.
A second table applies the old 20-degree break rule so that sample can be seen.
The snap-to-throw window stays. Extending it to the catch does not make POST
more lateral than GO, so the window is not retuned.
"""

from __future__ import annotations

import json
from typing import Any

import numpy as np
import polars as pl

from routedna.analysis.baselines import build_player_table, render_baselines, run_models
from routedna.analysis.cohort import load_combine_measurements, load_receivers
from routedna.analysis.segments import segment_combine
from routedna.config import load_settings
from routedna.data.load import collect_lf
from routedna.features.experiment import load_experiment

DRILL = "GO_ROUTE_RIGHT"
ROUTE = "GO"


def main() -> None:
    settings = load_settings()
    experiment = load_experiment(settings)
    plays = pl.read_parquet(settings.processed_dir / "phase_plays.parquet")
    receivers = load_receivers(settings, experiment)
    traces = _load_go_traces(settings, receivers)
    attempts = segment_combine(traces, experiment)
    attempts_path = settings.processed_dir / "phase_attempts_go.parquet"
    attempts.write_parquet(attempts_path)
    measurements = load_combine_measurements(settings, receivers)
    geometry = _field_geometry(settings, plays)
    primary = _fit(
        attempts, plays, measurements, receivers, experiment, require_stable=False
    )
    stable_only = _fit(
        attempts, plays, measurements, receivers, experiment, require_stable=True
    )
    payload = {
        "drill_name": DRILL,
        "route": ROUTE,
        "combine_attempts": attempts.height,
        "combine_receivers": int(attempts["nfl_id"].n_unique()) if attempts.height else 0,
        "combine_stable_receivers": int(
            attempts.filter(pl.col("stable"))["nfl_id"].n_unique()
        )
        if attempts.height
        else 0,
        "geometry": geometry,
        "primary_require_stable": False,
        "primary": _public(primary),
        "stable_break_rule": _public(stable_only),
    }
    settings.reports_dir.mkdir(parents=True, exist_ok=True)
    (settings.reports_dir / "matched_go.json").write_text(
        json.dumps(payload, indent=2), encoding="utf-8"
    )
    (settings.reports_dir / "matched_go.md").write_text(
        _render(payload, primary, stable_only), encoding="utf-8"
    )
    print(f"Wrote {settings.display_path(settings.reports_dir / 'matched_go.md')}")
    print(f"Wrote {settings.display_path(attempts_path)}")


def _load_go_traces(settings, receivers: pl.DataFrame) -> pl.DataFrame:
    ids = receivers["nfl_id"].to_list()
    return collect_lf(
        pl.scan_parquet(settings.processed_dir / "combine_tracking.parquet")
        .filter(pl.col("entity_type") == "PLAYER")
        .filter(pl.col("drill_name") == DRILL)
        .filter(pl.col("nfl_id").is_in(ids))
        .select(["nfl_id", "drill_name", "attempt", "event_id", "time", "x", "y"])
    )


def _fit(attempts, plays, measurements, receivers, experiment, *, require_stable: bool):
    table = build_player_table(
        attempts,
        plays,
        measurements,
        receivers,
        DRILL,
        ROUTE,
        require_stable=require_stable,
    )
    return run_models(table, experiment, DRILL)


def _field_geometry(settings, plays: pl.DataFrame) -> dict[str, Any]:
    """Downfield and sideways yards for GO and POST, offense facing +x."""
    games = pl.read_parquet(settings.processed_dir / "games.parquet").select(["game_id", "season"])
    direction = collect_lf(
        pl.scan_parquet(settings.processed_dir / "player_play.parquet").select(
            ["game_id", "play_id", "nfl_id", "play_direction"]
        )
    )
    keys = (
        plays.filter(~pl.col("nullified"))
        .join(games, on="game_id", how="inner")
        .join(direction, on=["game_id", "play_id", "nfl_id"], how="left")
    )
    frames: list[pl.DataFrame] = []
    for season in keys["season"].unique().sort().to_list():
        part = keys.filter(pl.col("season") == season).select(
            ["game_id", "play_id", "nfl_id", "route_ran", "play_direction"]
        )
        path = settings.processed_dir / f"game_tracking_{int(season)}.parquet"
        frames.append(
            collect_lf(
                pl.scan_parquet(path)
                .select(["game_id", "play_id", "nfl_id", "time", "x", "y"])
                .join(part.lazy(), on=["game_id", "play_id", "nfl_id"], how="inner")
            )
        )
    tracked = pl.concat(frames).sort(["game_id", "play_id", "nfl_id", "time"])
    sign = (
        pl.when(pl.col("play_direction").str.to_lowercase() == "left").then(-1.0).otherwise(1.0)
    )
    tracked = tracked.with_columns(
        (pl.col("x") * sign).alias("xf"),
        (pl.col("y") * sign).alias("yf"),
    )
    # Event times come from the phase table's source files. Re-read events only.
    event_frames: list[pl.DataFrame] = []
    for season in keys["season"].unique().sort().to_list():
        part = keys.filter(pl.col("season") == season).select(["game_id", "play_id", "nfl_id"])
        path = settings.processed_dir / f"game_tracking_{int(season)}.parquet"
        event_frames.append(
            collect_lf(
                pl.scan_parquet(path)
                .filter(pl.col("event").is_in(["ball_snap", "pass_forward", "pass_arrived"]))
                .select(["game_id", "play_id", "nfl_id", "time", "event"])
                .join(part.lazy(), on=["game_id", "play_id", "nfl_id"], how="inner")
            )
        )
    events = pl.concat(event_frames)
    snap = events.filter(pl.col("event") == "ball_snap").group_by(
        ["game_id", "play_id", "nfl_id"]
    ).agg(pl.col("time").first().alias("t0"))
    stops = {
        "snap_to_pass_forward": events.filter(pl.col("event") == "pass_forward")
        .group_by(["game_id", "play_id", "nfl_id"])
        .agg(pl.col("time").first().alias("t_stop")),
        "snap_to_pass_arrived": events.filter(pl.col("event") == "pass_arrived")
        .group_by(["game_id", "play_id", "nfl_id"])
        .agg(pl.col("time").first().alias("t_stop")),
    }
    out: dict[str, Any] = {}
    faced = tracked.join(snap, on=["game_id", "play_id", "nfl_id"], how="inner").filter(
        pl.col("time") >= pl.col("t0")
    )
    for name, stop in stops.items():
        window = (
            faced.join(stop, on=["game_id", "play_id", "nfl_id"], how="inner")
            .filter(pl.col("time") <= pl.col("t_stop"))
            .sort(["game_id", "play_id", "nfl_id", "time"])
        )
        stats = window.group_by(
            ["game_id", "play_id", "nfl_id", "route_ran"], maintain_order=True
        ).agg(
            (pl.col("xf").last() - pl.col("xf").first()).alias("downfield"),
            (pl.col("yf") - pl.col("yf").first()).abs().max().alias("lateral_max"),
        )
        out[name] = {
            route: _route_summary(stats.filter(pl.col("route_ran") == route))
            for route in ("GO", "POST")
        }
    return out


def _route_summary(frame: pl.DataFrame) -> dict[str, float | int]:
    down = frame["downfield"].cast(pl.Float64).drop_nulls().to_numpy()
    lateral = frame["lateral_max"].cast(pl.Float64).drop_nulls().to_numpy()
    return {
        "n": int(frame.height),
        "downfield_median": float(np.median(down)) if down.size else None,
        "lateral_max_median": float(np.median(lateral)) if lateral.size else None,
        "lateral_max_p90": float(np.quantile(lateral, 0.9)) if lateral.size else None,
        "share_lateral_over_5yd": float(np.mean(lateral > 5.0)) if lateral.size else None,
    }


def _public(payload: dict[str, Any]) -> dict[str, Any]:
    return json.loads(json.dumps(payload, default=_json_default))


def _json_default(value: Any) -> Any:
    if isinstance(value, np.ndarray):
        return None
    if isinstance(value, (np.floating, np.integer)):
        return value.item()
    raise TypeError(type(value))


def _render(payload: dict[str, Any], primary: dict[str, Any], stable_only: dict[str, Any]) -> str:
    lines = [
        "# Matched route: Combine go and NFL go",
        "",
        f"Drill `{DRILL}` against regular-season `{ROUTE}`.",
        "The dagger-versus-POST baselines are a separate result and are not replaced here.",
        "",
        "A go is straight. The primary model keeps every segmented trace, including ones",
        "whose turn is under 20 degrees. The second model keeps only traces that clear",
        "that break rule. Both use the same forty, ten-yard split, and four movement traits.",
        "",
        "## Field geometry",
        "",
        "x is end zone to end zone. After a left-moving play is turned around, positive x",
        "is downfield and y is sideline to sideline. Lateral max is the largest sideways",
        "departure during the window.",
        "",
        "| Window | Route | Plays | Median downfield | Median max lateral | Share over 5 yd |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for window, routes in payload["geometry"].items():
        for route, row in routes.items():
            lines.append(
                f"| `{window}` | `{route}` | {row['n']} | {_num(row['downfield_median'])} | "
                f"{_num(row['lateral_max_median'])} | {_pct(row['share_lateral_over_5yd'])} |"
            )
    lines.extend(
        [
            "",
            "Through the throw, and through the catch, POST is not more sideways than GO.",
            "The snap-to-throw window stays. Waiting until the catch does not reveal a post break.",
            "",
            f"Combine `{DRILL}` attempts: {payload['combine_attempts']}. "
            f"Receivers: {payload['combine_receivers']}. "
            f"Receivers with a stable break: {payload['combine_stable_receivers']}.",
            "",
            "## Primary model: break not required",
            "",
            render_baselines(primary).split("\n", 1)[-1].strip(),
            "",
            "## Old break rule",
            "",
            "This sample keeps only traces with a heading change of at least 0.35 radians.",
            "On a go, that keeps the reps that bent.",
            "",
            render_baselines(stable_only).split("\n", 1)[-1].strip(),
            "",
        ]
    )
    return "\n".join(lines) + "\n"


def _num(value: object) -> str:
    if value is None:
        return "n/a"
    return f"{float(value):.2f}"


def _pct(value: object) -> str:
    if value is None:
        return "n/a"
    return f"{100.0 * float(value):.1f}%"


if __name__ == "__main__":
    main()
