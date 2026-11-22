"""Published tracking columns versus x/y derivatives."""

from __future__ import annotations

import numpy as np

from routedna.features.sensor_qc import compare_trace, published_dir_to_math_radians


def test_plus_x_motion_matches_a_dir_of_90_degrees() -> None:
    converted = published_dir_to_math_radians([90.0])
    assert abs(float(converted[0])) < 1e-8


def test_constant_speed_line_agrees_with_published_columns() -> None:
    t = np.arange(0.0, 2.0 + 1e-9, 0.1)
    x = 5.0 * t
    y = np.zeros_like(t)
    steps = np.full_like(t, 0.5)
    steps[0] = 0.0
    scored = compare_trace(
        x,
        y,
        t,
        np.full_like(t, 5.0),
        steps,
        np.full_like(t, 90.0),
        min_speed=0.5,
        min_compared_frames=5,
        max_speed_mae=1.5,
        max_path_relative_error=0.25,
        max_heading_mae_deg=45.0,
    )
    assert scored["comparable"] is True
    assert scored["disagrees"] is False
    assert scored["speed_mae"] < 0.05
    assert scored["path_relative_error"] < 0.05
    assert scored["heading_mae_deg"] < 5.0
