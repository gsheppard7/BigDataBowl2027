"""Percentile helper for the local player viewer."""

import numpy as np

from routedna.analysis.player_view import percentile_rank


def test_percentile_rank_is_share_strictly_below() -> None:
    cohort = np.array([1.0, 2.0, 3.0, 4.0])
    assert percentile_rank(1.0, cohort) == 0.0
    assert percentile_rank(3.0, cohort) == 50.0
    assert percentile_rank(None, cohort) is None
    assert percentile_rank(float("nan"), cohort) is None
