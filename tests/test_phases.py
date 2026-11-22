"""Phase windows on synthetic traces."""

from __future__ import annotations

import numpy as np

from routedna.features.phases import (
    clip_to_events,
    face_offense,
    is_nullified,
    rotate_approach_to_x,
    segment_trace,
)

_RULES = {
    "smooth_window": 7,
    "smooth_polyorder": 2,
    "min_speed": 0.5,
    "break_half_window": 2,
    "min_break_radians": 0.35,
    "approach_heading_frames": 5,
    "min_frames": 12,
    "min_approach_frames": 4,
    "min_exit_frames": 3,
}


def test_straight_line_is_not_a_break() -> None:
    t = np.arange(0.0, 3.0, 0.1)
    result = segment_trace(4.0 * t, np.zeros_like(t), t, **_RULES)
    assert result["stable"] is False
    assert result["reason"] == "turn_too_small"


def test_break_is_the_turn_not_the_stop() -> None:
    n = 45
    t = np.arange(n) * 0.1
    x = np.zeros(n)
    y = np.zeros(n)
    x[:16] = np.arange(16) * 0.5
    x[16:22] = x[15]
    x[22:32] = x[15] + np.arange(1, 11) * 0.5
    x[32:] = x[31]
    y[32:] = np.arange(1, n - 31) * 0.5
    result = segment_trace(x, y, t, **_RULES)
    assert result["stable"] is True
    assert result["break_index"] is not None
    assert int(result["break_index"]) >= 28


def test_left_play_is_turned_to_face_the_same_way() -> None:
    x = -np.arange(6, dtype=float)
    y = np.zeros(6)
    faced_x, faced_y = face_offense(x, y, "left")
    assert faced_x[-1] > faced_x[0]
    assert np.allclose(faced_y, 0.0)


def test_early_approach_rotates_to_plus_x() -> None:
    t = np.arange(8, dtype=float)
    rotated_x, rotated_y, aligned = rotate_approach_to_x(np.zeros(8), t, approach_frames=4)
    assert aligned is True
    assert rotated_x[-1] > rotated_x[0]
    assert abs(rotated_y[-1]) < 1e-6


def test_event_clip_includes_the_throw_and_rejects_a_missing_snap() -> None:
    events = [None, "ball_snap", None, "pass_forward", None]
    assert clip_to_events(events, "ball_snap", "pass_forward") == (1, 4)
    assert clip_to_events([None, "pass_forward"], "ball_snap", "pass_forward") is None
    assert is_nullified("Y") is True
    assert is_nullified("N") is False
    assert is_nullified(None) is False
