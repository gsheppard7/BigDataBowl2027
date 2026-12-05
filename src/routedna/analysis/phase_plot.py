"""Plotly path with approach, break, and exit colored separately."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import plotly.graph_objects as go


def build_phase_figure(
    x: np.ndarray,
    y: np.ndarray,
    approach: tuple[int, int],
    break_window: tuple[int, int],
    exit_window: tuple[int, int],
    title: str,
) -> go.Figure:
    """Equal-aspect path colored by approach, break, and exit."""
    figure = go.Figure()
    spans = (
        ("approach", approach, "#4c78a8"),
        ("break", break_window, "#f58518"),
        ("exit", exit_window, "#54a24b"),
    )
    for name, (start, stop), color in spans:
        if stop <= start:
            continue
        figure.add_trace(
            go.Scatter(
                x=x[start:stop],
                y=y[start:stop],
                mode="lines+markers",
                name=name,
                marker={"size": 6, "color": color},
                line={"color": color, "width": 2},
            )
        )
    figure.update_layout(
        title={"text": title},
        xaxis={"title": "x after alignment (yards, inferred)", "constrain": "domain"},
        yaxis={"title": "y after alignment (yards, inferred)", "scaleanchor": "x", "scaleratio": 1},
        template="plotly_white",
        height=700,
        legend={"orientation": "h"},
    )
    return figure


def write_phase_overlay(
    x: np.ndarray,
    y: np.ndarray,
    approach: tuple[int, int],
    break_window: tuple[int, int],
    exit_window: tuple[int, int],
    title: str,
    path: Path,
) -> None:
    figure = build_phase_figure(x, y, approach, break_window, exit_window, title)
    path.parent.mkdir(parents=True, exist_ok=True)
    figure.write_html(path, include_plotlyjs=True)
