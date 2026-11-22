"""Choose the Combine drill whose break shape is closest to regular-season POST."""

from __future__ import annotations

import json
from typing import Any

import numpy as np
import polars as pl

from routedna.config import Settings


def _median(values: list[float]) -> float | None:
    finite = [value for value in values if value is not None and np.isfinite(value)]
    if not finite:
        return None
    return float(np.median(finite))


def receiver_summaries(attempts: pl.DataFrame, drill: str) -> pl.DataFrame:
    """One row per receiver: the median of that receiver's stable attempts."""
    subset = attempts.filter((pl.col("drill_name") == drill) & pl.col("stable"))
    if subset.height == 0:
        return pl.DataFrame(
            {"nfl_id": [], "heading_change": [], "path_ratio": [], "speed_retention": []}
        )
    return subset.group_by("nfl_id").agg(
        pl.col("heading_change").median().alias("heading_change"),
        pl.col("path_ratio").median().alias("path_ratio"),
        pl.col("speed_retention").median().alias("speed_retention"),
    )


def play_summaries(plays: pl.DataFrame, route: str) -> pl.DataFrame:
    subset = plays.filter((pl.col("route_ran") == route) & pl.col("stable") & ~pl.col("nullified"))
    if subset.height == 0:
        return pl.DataFrame(
            {"nfl_id": [], "heading_change": [], "path_ratio": [], "speed_retention": []}
        )
    return subset.group_by("nfl_id").agg(
        pl.col("heading_change").median().alias("heading_change"),
        pl.col("path_ratio").median().alias("path_ratio"),
        pl.col("speed_retention").median().alias("speed_retention"),
    )


def _column_median(frame: pl.DataFrame, column: str) -> float | None:
    if frame.height == 0 or column not in frame.columns:
        return None
    values = [None if value is None else float(value) for value in frame[column].to_list()]
    return _median(values)


def shape_distance(
    drill_rows: pl.DataFrame, route_rows: pl.DataFrame, metrics: list[str]
) -> float | None:
    """Sum of absolute relative gaps. None when a metric has no route reference."""
    total = 0.0
    used = 0
    for metric in metrics:
        drill_value = _column_median(drill_rows, metric)
        route_value = _column_median(route_rows, metric)
        if drill_value is None or route_value is None:
            continue
        scale = max(abs(route_value), 1e-3)
        total += abs(drill_value - route_value) / scale
        used += 1
    if used != len(metrics):
        return None
    return total


def stable_rate(attempts: pl.DataFrame, drill: str) -> tuple[int, int, float]:
    subset = attempts.filter(pl.col("drill_name") == drill)
    receivers = subset.select("nfl_id").unique().height if subset.height else 0
    stable = (
        subset.filter(pl.col("stable")).select("nfl_id").unique().height if subset.height else 0
    )
    rate = (stable / receivers) if receivers else 0.0
    return receivers, stable, rate


def choose_drill(
    attempts: pl.DataFrame,
    plays: pl.DataFrame,
    experiment: dict[str, Any],
) -> dict[str, Any]:
    metrics = list(experiment["drill_choice"]["shape_metrics"])
    minimum_rate = float(experiment["drill_choice"]["min_stable_receiver_rate"])
    breaking = experiment["routes"]["breaking"]
    control = experiment["routes"]["control"]
    post_rows = play_summaries(plays, breaking)
    scored: list[dict[str, Any]] = []
    for drill in experiment["candidate_drills"]:
        receivers, stable, rate = stable_rate(attempts, drill)
        summaries = receiver_summaries(attempts, drill)
        distance = shape_distance(summaries, post_rows, metrics)
        scored.append(
            {
                "drill_name": drill,
                "receivers": receivers,
                "stable_receivers": stable,
                "stable_rate": rate,
                "eligible": rate >= minimum_rate and distance is not None,
                "distance_to_post": distance,
                "medians": {metric: _column_median(summaries, metric) for metric in metrics},
            }
        )
    eligible = [row for row in scored if row["eligible"]]
    post_medians = {metric: _column_median(post_rows, metric) for metric in metrics}
    if not eligible:
        return {
            "status": "stopped",
            "drill_name": None,
            "reason": (
                "No candidate drill had a stable break for enough receivers and a "
                "complete shape comparison with regular-season POST."
            ),
            "candidates": scored,
            "post_medians": post_medians,
            "post_receivers": post_rows.height,
            "control_route": control,
            "control_medians": None,
        }
    eligible.sort(key=lambda row: (float(row["distance_to_post"]), str(row["drill_name"])))
    chosen = eligible[0]
    control_rows = play_summaries(plays, control)
    drill_rows = receiver_summaries(attempts, str(chosen["drill_name"]))
    return {
        "status": "chosen",
        "drill_name": chosen["drill_name"],
        "reason": (
            f"{chosen['drill_name']} is closest to regular-season {breaking} "
            "on absolute heading change, path ratio, and speed retention."
        ),
        "distance_to_post": chosen["distance_to_post"],
        "candidates": scored,
        "post_medians": post_medians,
        "post_receivers": post_rows.height,
        "control_route": control,
        "control_on_drill": {metric: _column_median(drill_rows, metric) for metric in metrics},
        "control_route_medians": {
            metric: _column_median(control_rows, metric) for metric in metrics
        },
        "control_receivers": control_rows.height,
    }


def write_choice(settings: Settings, payload: dict[str, Any]) -> None:
    settings.reports_dir.mkdir(parents=True, exist_ok=True)
    path = settings.reports_dir / "drill_choice.json"
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    (settings.reports_dir / "drill_choice.md").write_text(render_choice(payload), encoding="utf-8")


def render_choice(payload: dict[str, Any]) -> str:
    lines = [
        "# Drill choice",
        "",
        "The three candidate drills tied on regular-season POST coverage.",
        "This note picks one by break shape. The drill name was not the rule.",
        "",
        f"- Status: `{payload['status']}`",
        f"- {payload['reason']}",
        "",
        "## Candidates",
        "",
        "| Drill | Receivers | Stable receivers | Stable rate | Distance to POST |",
        "| --- | --- | --- | --- | --- |",
    ]
    for row in payload["candidates"]:
        distance = "n/a" if row["distance_to_post"] is None else f"{row['distance_to_post']:.3f}"
        lines.append(
            f"| `{row['drill_name']}` | {row['receivers']} | {row['stable_receivers']} | "
            f"{row['stable_rate']:.1%} | {distance} |"
        )
    lines.extend(["", "## POST reference", ""])
    lines.append(f"Receivers with a stable POST break: {payload['post_receivers']}.")
    lines.append("")
    for metric, value in payload["post_medians"].items():
        lines.append(f"- POST median `{metric}`: {_num(value)}")
    if payload["status"] == "chosen":
        lines.extend(
            [
                "",
                "## Straight-route control",
                "",
                f"Same summaries for `{payload.get('drill_name')}` and regular-season "
                f"`{payload['control_route']}`.",
                "",
            ]
        )
        for metric, value in (payload.get("control_on_drill") or {}).items():
            route_value = (payload.get("control_route_medians") or {}).get(metric)
            lines.append(
                f"- `{metric}`: drill {_num(value)}, {payload['control_route']} {_num(route_value)}"
            )
    lines.extend(
        [
            "",
            "Heading change is the absolute turn. Field side flips the signed turn,",
            "so the match uses magnitude.",
            "",
        ]
    )
    return "\n".join(lines)


def _num(value: object) -> str:
    if value is None:
        return "n/a"
    return f"{float(value):.3f}"
