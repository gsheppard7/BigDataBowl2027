"""Grouped splits and a synthetic drill choice."""

from __future__ import annotations

import numpy as np
import polars as pl

from routedna.analysis.baselines import build_player_table, iter_group_folds
from routedna.analysis.drill_choice import choose_drill


def test_group_folds_keep_a_receiver_on_one_side() -> None:
    groups = np.array([1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6])
    seen = 0
    for train, test in iter_group_folds(groups, n_splits=3):
        assert set(groups[train]).isdisjoint(groups[test])
        seen += 1
    assert seen == 3


def test_choice_prefers_the_drill_closer_to_post() -> None:
    attempts = pl.DataFrame(
        {
            "nfl_id": [1, 2, 3, 1, 2, 3],
            "drill_name": ["CLOSE", "CLOSE", "CLOSE", "FAR", "FAR", "FAR"],
            "stable": [True, True, True, True, True, True],
            "heading_change": [1.0, 1.1, 0.9, 3.0, 3.2, 2.8],
            "path_ratio": [1.4, 1.5, 1.3, 2.5, 2.6, 2.4],
            "speed_retention": [0.7, 0.72, 0.68, 0.3, 0.28, 0.32],
        }
    )
    plays = pl.DataFrame(
        {
            "nfl_id": [1, 2, 3, 1, 2, 3],
            "route_ran": ["POST", "POST", "POST", "GO", "GO", "GO"],
            "stable": [True] * 6,
            "nullified": [False] * 6,
            "heading_change": [1.0, 1.0, 1.0, 0.1, 0.1, 0.1],
            "path_ratio": [1.4, 1.4, 1.4, 1.05, 1.05, 1.05],
            "speed_retention": [0.7, 0.7, 0.7, 0.95, 0.95, 0.95],
        }
    )
    experiment = {
        "candidate_drills": ["FAR", "CLOSE"],
        "routes": {"breaking": "POST", "control": "GO"},
        "drill_choice": {
            "min_stable_receiver_rate": 0.5,
            "shape_metrics": ["heading_change", "path_ratio", "speed_retention"],
        },
    }
    choice = choose_drill(attempts, plays, experiment)
    assert choice["status"] == "chosen"
    assert choice["drill_name"] == "CLOSE"


def test_straight_route_keeps_a_trace_under_the_break_rule() -> None:
    attempts = pl.DataFrame(
        {
            "nfl_id": [1],
            "drill_name": ["GO_ROUTE_RIGHT"],
            "stable": [False],
            "approach_speed": [8.0],
            "peak_braking": [-0.2],
            "speed_retention": [1.1],
            "heading_change": [0.1],
            "censored_exit": [False],
        }
    )
    plays = pl.DataFrame(
        {
            "nfl_id": [1],
            "route_ran": ["GO"],
            "stable": [False],
            "nullified": [False],
            "heading_change": [0.1],
            "peak_braking": [-0.1],
            "speed_retention": [1.2],
            "separation_at_pass_forward": [2.0],
        }
    )
    receivers = pl.DataFrame({"nfl_id": [1], "draft_year": [2024], "draft_round": [1]})
    measurements = pl.DataFrame({"nfl_id": [1], "forty": [4.4], "ten_yd_split": [1.5]})
    kept = build_player_table(
        attempts, plays, measurements, receivers, "GO_ROUTE_RIGHT", "GO", require_stable=False
    )
    dropped = build_player_table(
        attempts, plays, measurements, receivers, "GO_ROUTE_RIGHT", "GO", require_stable=True
    )
    assert kept["approach_speed"][0] == 8.0
    assert kept["n_movement_plays"][0] == 1
    assert dropped["approach_speed"][0] is None
    assert dropped["n_movement_plays"][0] is None
