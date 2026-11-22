"""Summarize x/y derivatives against published tracking columns."""

from __future__ import annotations

import json
from typing import Any

import polars as pl

from routedna.analysis.cohort import score_trace_frame
from routedna.config import Settings
from routedna.features.sensor_qc import summarize_comparisons


def score_groups(
    frame: pl.DataFrame,
    keys: list[str],
    experiment: dict[str, Any],
    source: str,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    if frame.height == 0:
        return rows
    for part in frame.partition_by(keys, maintain_order=False):
        scored = score_trace_frame(part, experiment)
        if scored is None:
            continue
        scored["source"] = source
        for key in keys:
            scored[key] = part[key][0]
        rows.append(scored)
    return rows


def write_sensor_report(settings: Settings, groups: dict[str, list[dict[str, Any]]]) -> None:
    settings.reports_dir.mkdir(parents=True, exist_ok=True)
    summary = {name: summarize_comparisons(rows) for name, rows in groups.items()}
    payload = {
        "summary": summary,
        "convention": (
            "Published dir is converted as if 0 degrees points along +y and "
            "angles increase clockwise. That convention is inferred."
        ),
        "decision": (
            "Model features still come from x/y. A poor match is reported, "
            "not used as a reason to skip the comparison."
        ),
    }
    (settings.reports_dir / "sensor_qc.json").write_text(
        json.dumps(payload, indent=2), encoding="utf-8"
    )
    (settings.reports_dir / "sensor_qc.md").write_text(
        render_sensor_report(payload), encoding="utf-8"
    )


def render_sensor_report(payload: dict[str, Any]) -> str:
    lines = [
        "# Sensor check",
        "",
        payload["convention"],
        "",
        payload["decision"],
        "",
        "A comparable trace disagrees when the median speed error, the path-length",
        "gap, or the converted heading error crosses the threshold in `config/experiment.yaml`.",
        "",
    ]
    for name, summary in payload["summary"].items():
        lines.append(f"## {name}")
        lines.append("")
        lines.append(f"- Traces: {summary['n_traces']}. Comparable: {summary['n_comparable']}.")
        share = summary["share_disagree"]
        share_text = "n/a" if share is None else f"{share:.1%}"
        lines.append(
            f"- Share that disagree on any check: {share_text} "
            f"({summary['n_disagree']} traces)."
        )
        lines.append(f"- Speed disagreements: {_share(summary.get('share_speed_disagree'))}.")
        lines.append(f"- Path-length disagreements: {_share(summary.get('share_path_disagree'))}.")
        lines.append(f"- Heading disagreements: {_share(summary.get('share_heading_disagree'))}.")
        lines.append(f"- Median speed MAE: {_num(summary['median_speed_mae'])} yards/s.")
        lines.append(
            f"- Median path relative error: {_num(summary['median_path_relative_error'])}."
        )
        lines.append(
            "- Median heading MAE after conversion: "
            f"{_num(summary['median_heading_mae_deg'])} degrees."
        )
        lines.append(
            "- Median heading MAE without the inferred conversion: "
            f"{_num(summary['median_heading_mae_deg_without_conversion'])} degrees."
        )
        lines.append("")
    return "\n".join(lines)


def _share(value: object) -> str:
    if value is None:
        return "n/a"
    return f"{float(value):.1%}"


def _num(value: object) -> str:
    if value is None:
        return "n/a"
    return f"{float(value):.3f}"
