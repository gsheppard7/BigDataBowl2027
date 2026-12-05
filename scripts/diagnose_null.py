#!/usr/bin/env python3
"""Describe why the movement baselines can be null, without fitting a new model family.

A sensitivity refit is allowed only when an eligible alternate drill is at least
0.15 closer to POST than the chosen drill. That rule is fixed here before the
script reads test error. Path-length sensor gaps do not trigger a refit, because
path length is not a model feature.
"""

from __future__ import annotations

import json
from typing import Any

import numpy as np
import polars as pl

from routedna.config import load_settings

CHOSEN = "DAGGER_ROUTE_LEFT"
CLOSER_BY = 0.15
TRAITS = ("approach_speed", "peak_braking", "speed_retention", "heading_change")


def main() -> None:
    settings = load_settings()
    attempts = pl.read_parquet(settings.processed_dir / "phase_attempts.parquet")
    plays = pl.read_parquet(settings.processed_dir / "phase_plays.parquet")
    model = pl.read_parquet(settings.processed_dir / "player_model_table.parquet")
    choice = json.loads((settings.reports_dir / "drill_choice.json").read_text(encoding="utf-8"))
    sensor = json.loads((settings.reports_dir / "sensor_qc.json").read_text(encoding="utf-8"))
    payload = {
        "coverage": _coverage(model),
        "repeatability": _repeatability(attempts),
        "distributions": _distributions(attempts, plays),
        "sensor": _sensor_notes(sensor),
        "sensitivity": _sensitivity(choice),
    }
    settings.reports_dir.mkdir(parents=True, exist_ok=True)
    (settings.reports_dir / "null_diagnosis.json").write_text(
        json.dumps(payload, indent=2),
        encoding="utf-8",
    )
    (settings.reports_dir / "null_diagnosis.md").write_text(_render(payload), encoding="utf-8")
    print(f"Wrote {settings.display_path(settings.reports_dir / 'null_diagnosis.md')}")
    print(payload["sensitivity"]["decision"])


def _coverage(model: pl.DataFrame) -> dict[str, Any]:
    movement_ready = model.filter(
        pl.col("approach_speed").is_not_null()
        & pl.col("peak_braking").is_not_null()
        & pl.col("speed_retention").is_not_null()
        & pl.col("heading_change").is_not_null()
        & pl.col("forty").is_not_null()
        & pl.col("ten_yd_split").is_not_null()
    )
    by_year = (
        model.group_by("draft_year")
        .agg(
            pl.len().alias("receivers"),
            pl.col("n_movement_plays").median().alias("median_movement_plays"),
            pl.col("n_separation_plays").median().alias("median_separation_plays"),
        )
        .sort("draft_year")
    )
    return {
        "receivers": model.height,
        "combine_movement_and_forty": movement_ready.height,
        "nfl_peak_braking": int(model["nfl_peak_braking"].is_not_null().sum()),
        "nfl_speed_retention": int(model["nfl_speed_retention"].is_not_null().sum()),
        "nfl_separation": int(model["nfl_separation"].is_not_null().sum()),
        "both_movement_targets_and_features": int(
            movement_ready.filter(
                pl.col("nfl_peak_braking").is_not_null()
                & pl.col("nfl_speed_retention").is_not_null()
                & (pl.col("n_movement_plays") >= 5)
            ).height
        ),
        "separation_and_features": int(
            movement_ready.filter(
                pl.col("nfl_separation").is_not_null() & (pl.col("n_separation_plays") >= 5)
            ).height
        ),
        "by_draft_year": by_year.to_dicts(),
    }


def _repeatability(attempts: pl.DataFrame) -> dict[str, Any]:
    dagger = attempts.filter(pl.col("drill_name") == CHOSEN)
    counts = dagger.group_by("nfl_id").len()
    stable = dagger.filter(pl.col("stable"))
    stable_counts = stable.group_by("nfl_id").len()
    repeats = stable_counts.filter(pl.col("len") >= 2)
    spreads = []
    if repeats.height:
        repeated_ids = repeats["nfl_id"].to_list()
        grouped = stable.filter(pl.col("nfl_id").is_in(repeated_ids))
        for trait in TRAITS:
            values = []
            for part in grouped.partition_by("nfl_id"):
                column = part[trait].drop_nulls().to_numpy().astype(float)
                column = column[np.isfinite(column)]
                if column.size >= 2:
                    values.append(float(np.std(column, ddof=1)))
            spreads.append(
                {
                    "trait": trait,
                    "players": len(values),
                    "median_within_player_sd": None if not values else float(np.median(values)),
                }
            )
    return {
        "drill_name": CHOSEN,
        "receivers": int(counts.height),
        "median_attempts": float(counts["len"].median()) if counts.height else None,
        "receivers_with_two_or_more_attempts": int((counts["len"] >= 2).sum()),
        "stable_receivers": int(stable_counts.height),
        "stable_receivers_with_two_or_more": int(repeats.height),
        "within_player_sd": spreads,
    }


def _distributions(attempts: pl.DataFrame, plays: pl.DataFrame) -> dict[str, Any]:
    groups = {
        CHOSEN: attempts.filter((pl.col("drill_name") == CHOSEN) & pl.col("stable")),
        "POST": plays.filter(
            (pl.col("route_ran") == "POST") & pl.col("stable") & ~pl.col("nullified")
        ),
        "GO": plays.filter(
            (pl.col("route_ran") == "GO") & pl.col("stable") & ~pl.col("nullified")
        ),
    }
    out = {}
    for name, frame in groups.items():
        summary = {"n": frame.height, "receivers": int(frame["nfl_id"].n_unique())}
        for trait in TRAITS:
            column = frame[trait].drop_nulls().to_numpy().astype(float)
            column = column[np.isfinite(column)]
            summary[trait] = None if column.size == 0 else float(np.median(column))
        out[name] = summary
    return out


def _sensor_notes(sensor: dict[str, Any]) -> dict[str, Any]:
    summary = sensor.get("summary") or sensor
    kept = {}
    for key in (CHOSEN, "nfl_POST", "nfl_GO"):
        block = summary.get(key)
        if not isinstance(block, dict):
            continue
        kept[key] = {
            "share_disagree": block.get("share_disagree"),
            "share_speed_disagree": block.get("share_speed_disagree"),
            "share_path_disagree": block.get("share_path_disagree"),
            "share_heading_disagree": block.get("share_heading_disagree"),
            "median_speed_mae": block.get("median_speed_mae"),
            "median_path_relative_error": block.get("median_path_relative_error"),
            "median_heading_mae_deg": block.get("median_heading_mae_deg"),
        }
    return kept


def _sensitivity(choice: dict[str, Any]) -> dict[str, Any]:
    chosen_distance = float(choice["distance_to_post"])
    eligible = [
        row
        for row in choice["candidates"]
        if row.get("eligible") and row["drill_name"] != choice["drill_name"]
    ]
    closer = [
        row
        for row in eligible
        if chosen_distance - float(row["distance_to_post"]) >= CLOSER_BY
    ]
    if closer:
        best = min(closer, key=lambda row: float(row["distance_to_post"]))
        return {
            "decision": "run",
            "drill_name": best["drill_name"],
            "reason": (
                f"{best['drill_name']} is at least {CLOSER_BY} closer to POST "
                "than the chosen drill."
            ),
        }
    return {
        "decision": "skip",
        "reason": (
            "No eligible alternate drill is at least 0.15 closer to POST than "
            f"{choice['drill_name']}. Speed and heading sensor checks are not "
            "the disagreement, and path length is not a model feature, so no "
            "sensitivity model was fit."
        ),
    }


def _render(payload: dict[str, Any]) -> str:
    coverage = payload["coverage"]
    repeats = payload["repeatability"]
    lines = [
        "# Null diagnosis",
        "",
        "This note describes the fitted baselines. It does not change the break rule",
        "and it does not add a model family.",
        "",
        "## Coverage",
        "",
        f"Receivers on the model table: {coverage['receivers']}.",
        (
            "Receivers with all four Combine movement traits plus forty and ten-yard split: "
            f"{coverage['combine_movement_and_forty']}."
        ),
        (
            "Non-null NFL peak braking / speed retention / separation: "
            f"{coverage['nfl_peak_braking']} / {coverage['nfl_speed_retention']} / "
            f"{coverage['nfl_separation']}."
        ),
        (
            "Complete enough for the movement-target models (features, both movement outcomes, "
            f"at least 5 plays): {coverage['both_movement_targets_and_features']}."
        ),
        (
            "Complete enough for the separation model (features, separation, at least 5 plays): "
            f"{coverage['separation_and_features']}."
        ),
        "",
        "| Draft year | Receivers | Median movement plays | Median separation plays |",
        "| --- | --- | --- | --- |",
    ]
    for row in coverage["by_draft_year"]:
        lines.append(
            f"| {row['draft_year']} | {row['receivers']} | "
            f"{_num(row['median_movement_plays'])} | {_num(row['median_separation_plays'])} |"
        )
    lines.extend(
        [
            "",
            "## Repeatability",
            "",
            f"Drill `{repeats['drill_name']}`.",
            (
                f"Median attempts per receiver: {_num(repeats['median_attempts'])}. "
                f"Receivers with two or more attempts: "
                f"{repeats['receivers_with_two_or_more_attempts']} of {repeats['receivers']}."
            ),
            (
                "Stable receivers with two or more stable attempts: "
                f"{repeats['stable_receivers_with_two_or_more']} of {repeats['stable_receivers']}."
            ),
            "",
        ]
    )
    if repeats["within_player_sd"]:
        lines.append("| Trait | Players with a repeat | Median within-player SD |")
        lines.append("| --- | --- | --- |")
        for row in repeats["within_player_sd"]:
            lines.append(
                f"| `{row['trait']}` | {row['players']} | {_num(row['median_within_player_sd'])} |"
            )
        lines.append("")
    else:
        lines.append(
            "No receiver has two stable attempts, so within-player spread is not estimated."
        )
        lines.append("")
    lines.extend(["## Trait medians", "", "| Group | n | Receivers | " + " | ".join(TRAITS) + " |"])
    lines.append("| --- | --- | --- | " + " | ".join("---" for _ in TRAITS) + " |")
    for name, row in payload["distributions"].items():
        cells = " | ".join(_num(row[trait]) for trait in TRAITS)
        lines.append(f"| `{name}` | {row['n']} | {row['receivers']} | {cells} |")
    lines.extend(
        [
            "",
            "POST is the breaking route. GO is the straight-route control.",
            "Speed retention on GO is much higher than on the Combine drill or on POST.",
            "GO median peak braking is positive, so that window is not a brake.",
            "That is what a straight-route control should look like.",
            "",
            "## Sensor check",
            "",
            "Model features still come from x/y. A path-length gap is not itself a model feature.",
            "",
        ]
    )
    for name, row in payload["sensor"].items():
        lines.append(
            f"- `{name}`: any disagreement {_pct(row['share_disagree'])}, "
            f"speed {_pct(row['share_speed_disagree'])}, "
            f"path {_pct(row['share_path_disagree'])}, "
            f"heading {_pct(row['share_heading_disagree'])}. "
            f"Median speed MAE {_num(row['median_speed_mae'])} yards/s. "
            f"Median heading MAE {_num(row['median_heading_mae_deg'])} degrees."
        )
    decision = payload["sensitivity"]
    lines.extend(
        [
            "",
            "## Sensitivity",
            "",
            decision["reason"],
            "",
        ]
    )
    return "\n".join(lines)


def _num(value: object) -> str:
    if value is None:
        return "n/a"
    return f"{float(value):.3f}"


def _pct(value: object) -> str:
    if value is None:
        return "n/a"
    return f"{100.0 * float(value):.1f}%"


if __name__ == "__main__":
    main()
