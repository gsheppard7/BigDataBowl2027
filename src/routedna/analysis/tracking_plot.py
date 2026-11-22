"""One 2D Combine attempt, colored by speed derived from x/y.

A synthetic trace is used only when the caller asks for it or the Combine
file is absent. A missing drill inside a present file is an error, not a
silent synthetic plot.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np
import plotly.graph_objects as go
import polars as pl

from routedna.config import Settings
from routedna.data.load import collect_lf, scan_raw_csv
from routedna.features.kinematics import derive_kinematics

SYNTHETIC_TITLE = "SYNTHETIC - NOT COMPETITION DATA"


def synthetic_break() -> dict[str, Any]:
    """A straight approach, a quarter turn, and an exit. Not competition data."""
    dt = 0.1
    approach_t = np.arange(0.0, 1.5, dt)
    approach_x = 6.0 * approach_t
    approach_y = np.full_like(approach_t, 10.0)
    theta = np.linspace(0.0, np.pi / 2.0, 11)[1:]
    radius = 5.0
    turn_x = approach_x[-1] + radius * np.sin(theta)
    turn_y = approach_y[-1] + radius * (1.0 - np.cos(theta))
    turn_t = approach_t[-1] + dt * np.arange(1, len(theta) + 1)
    exit_steps = np.arange(1, 16)
    exit_t = turn_t[-1] + dt * exit_steps
    exit_x = np.full(exit_steps.shape, turn_x[-1])
    exit_y = turn_y[-1] + 6.0 * dt * exit_steps
    x = np.concatenate([approach_x, turn_x, exit_x])
    y = np.concatenate([approach_y, turn_y, exit_y])
    t = np.concatenate([approach_t, turn_t, exit_t])
    labels = [f"t={second:.1f}s" for second in t]
    return {
        "synthetic": True,
        "title": SYNTHETIC_TITLE,
        "x": x,
        "y": y,
        "t": t,
        "time_labels": labels,
        "recorded_speed": np.full(x.shape, np.nan),
        "recorded_accel": np.full(x.shape, np.nan),
        "recorded_dir": np.full(x.shape, np.nan),
    }


def load_attempt(
    settings: Settings,
    *,
    drill_name: str = "DAGGER_ROUTE_LEFT",
    nfl_id: int | None = None,
    attempt: int | None = None,
    event_id: str | None = None,
) -> dict[str, Any]:
    """Load one PLAYER attempt. The default is the lowest WR id on ``drill_name``."""
    path = settings.raw_dir / "combine_tracking.csv"
    if not path.is_file():
        raise FileNotFoundError(path)
    players = collect_lf(
        scan_raw_csv(settings.raw_dir / "players.csv").select(["nfl_id", "nfl_position"])
    )
    receivers = set(players.filter(pl.col("nfl_position") == "WR")["nfl_id"].to_list())
    frame = scan_raw_csv(path).filter(pl.col("entity_type") == "PLAYER")
    frame = frame.filter(pl.col("drill_name") == drill_name)
    if nfl_id is None:
        frame = frame.filter(pl.col("nfl_id").is_in(sorted(receivers)))
    else:
        frame = frame.filter(pl.col("nfl_id") == nfl_id)
    if attempt is not None:
        frame = frame.filter(pl.col("attempt") == attempt)
    if event_id is not None:
        frame = frame.filter(pl.col("event_id") == event_id)
    columns = [
        "nfl_id",
        "draft_year",
        "drill_name",
        "attempt",
        "event_id",
        "time",
        "x",
        "y",
        "s",
        "a",
        "dir",
    ]
    rows = collect_lf(frame.select(columns))
    if rows.height == 0:
        raise LookupError(
            f"No PLAYER frames for drill {drill_name!r}, nfl_id={nfl_id}, attempt={attempt}."
        )
    keys = (
        rows.select(["nfl_id", "attempt", "event_id"])
        .unique()
        .sort(["nfl_id", "attempt", "event_id"])
    )
    chosen = keys.row(0, named=True)
    attempt_rows = rows.filter(
        (pl.col("nfl_id") == chosen["nfl_id"])
        & (pl.col("attempt") == chosen["attempt"])
        & (pl.col("event_id") == chosen["event_id"])
    ).sort("time")
    times = attempt_rows["time"].to_list()
    parsed = [datetime.fromisoformat(str(value)) for value in times]
    t0 = parsed[0]
    t_seconds = np.array([(value - t0).total_seconds() for value in parsed], dtype=float)
    title = (
        f"Combine PLAYER attempt | nfl_id {chosen['nfl_id']} | {drill_name} | "
        f"attempt {chosen['attempt']} | event {chosen['event_id']}"
    )
    return {
        "synthetic": False,
        "title": title,
        "x": attempt_rows["x"].to_numpy().astype(float),
        "y": attempt_rows["y"].to_numpy().astype(float),
        "t": t_seconds,
        "time_labels": [str(value) for value in times],
        "recorded_speed": attempt_rows["s"].to_numpy().astype(float),
        "recorded_accel": attempt_rows["a"].to_numpy().astype(float),
        "recorded_dir": attempt_rows["dir"].to_numpy().astype(float),
        "nfl_id": int(chosen["nfl_id"]),
        "attempt": int(chosen["attempt"]),
        "event_id": str(chosen["event_id"]),
        "drill_name": drill_name,
    }


def build_attempt_figure(trace: dict[str, Any]) -> go.Figure:
    """Equal-aspect path. Marker color is derived speed, not published ``s``."""
    derived = derive_kinematics(trace["x"], trace["y"], trace["t"])
    speed = np.asarray(derived["speed"], dtype=float)
    accel = np.asarray(derived["tangential_acceleration"], dtype=float)
    turn = np.degrees(np.asarray(derived["turn"], dtype=float))
    custom = [
        [
            index,
            trace["time_labels"][index],
            _fmt(speed[index]),
            _fmt(_at(trace["recorded_speed"], index)),
            _fmt(accel[index]),
            _fmt(_at(trace["recorded_accel"], index)),
            _fmt(turn[index], 1),
            _fmt(_at(trace["recorded_dir"], index), 1),
        ]
        for index in range(len(trace["x"]))
    ]
    color = [float(value) if np.isfinite(value) else None for value in speed]
    figure = go.Figure()
    figure.add_trace(
        go.Scatter(
            x=trace["x"],
            y=trace["y"],
            mode="lines+markers",
            name="path",
            marker={
                "size": 7,
                "color": color,
                "colorscale": "Viridis",
                "colorbar": {"title": "Derived speed<br>(yards/s)"},
                "showscale": True,
            },
            line={"color": "rgba(70,70,70,0.35)", "width": 1},
            customdata=custom,
            hovertemplate=(
                "frame %{customdata[0]} (derived index)<br>"
                "time %{customdata[1]}<br>"
                "x %{x:.2f}<br>"
                "y %{y:.2f}<br>"
                "derived speed %{customdata[2]} yards/s<br>"
                "recorded s %{customdata[3]}<br>"
                "derived tangential accel %{customdata[4]} yards/s^2<br>"
                "recorded a %{customdata[5]}<br>"
                "derived turn %{customdata[6]} deg<br>"
                "recorded dir %{customdata[7]}<extra></extra>"
            ),
        )
    )
    figure.add_trace(
        go.Scatter(
            x=[trace["x"][0]],
            y=[trace["y"][0]],
            mode="markers",
            name="start",
            marker={"size": 14, "symbol": "circle", "color": "#1b9e77"},
        )
    )
    figure.add_trace(
        go.Scatter(
            x=[trace["x"][-1]],
            y=[trace["y"][-1]],
            mode="markers",
            name="end",
            marker={"size": 14, "symbol": "square", "color": "#d95f02"},
        )
    )
    shown = str(trace["title"])
    if " | event " in shown:
        head, event = shown.rsplit(" | event ", 1)
        shown = f"{head}<br>event {event}"
    note = "Marker color is derived speed from x/y. Published s, a, and dir are hover-only."
    figure.update_layout(
        title={"text": f"{shown}<br><sup>{note}</sup>", "x": 0.0, "xanchor": "left"},
        xaxis={"title": "x (yards, inferred)", "constrain": "domain"},
        yaxis={"title": "y (yards, inferred)", "scaleanchor": "x", "scaleratio": 1},
        template="plotly_white",
        width=920,
        height=780,
        legend={
            "orientation": "h",
            "x": 0.42,
            "y": 0.98,
            "xanchor": "left",
            "yanchor": "top",
            "bgcolor": "rgba(255,255,255,0.85)",
        },
        margin={"t": 100, "b": 50, "l": 60, "r": 20},
    )
    return figure


def write_attempt_html(figure: go.Figure, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    figure.write_html(path, include_plotlyjs=True)
    return path


def render_attempt(
    settings: Settings,
    *,
    drill_name: str = "DAGGER_ROUTE_LEFT",
    nfl_id: int | None = None,
    attempt: int | None = None,
    event_id: str | None = None,
    synthetic: bool = False,
    output: Path | None = None,
) -> dict[str, Any]:
    """Write the HTML figure. Synthetic output is used only without the CSV or when forced."""
    tracking = settings.raw_dir / "combine_tracking.csv"
    use_synthetic = synthetic or not tracking.is_file()
    if use_synthetic:
        trace = synthetic_break()
        reason = "forced" if synthetic else "combine_tracking.csv is missing"
    else:
        trace = load_attempt(
            settings,
            drill_name=drill_name,
            nfl_id=nfl_id,
            attempt=attempt,
            event_id=event_id,
        )
        reason = "competition file"
    figure = build_attempt_figure(trace)
    destination = output or (
        settings.figures_dir
        / ("synthetic_attempt.html" if trace["synthetic"] else "combine_attempt.html")
    )
    write_attempt_html(figure, destination)
    return {
        "path": destination,
        "synthetic": bool(trace["synthetic"]),
        "title": trace["title"],
        "reason": reason,
    }


def _at(values: Any, index: int) -> float:
    array = np.asarray(values, dtype=float)
    return float(array[index])


def _fmt(value: float, digits: int = 2) -> str:
    if value is None or not np.isfinite(value):
        return "n/a"
    return f"{value:.{digits}f}"
