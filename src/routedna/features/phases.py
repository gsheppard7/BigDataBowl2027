"""Approach, break, and exit windows for one trace.

The break is the largest heading change while the athlete is still moving.
It is not the slowest frame in the rep. The rule's numbers come from
``config/experiment.yaml`` and are not retuned on test error.
"""

from __future__ import annotations

import numpy as np

from routedna.features.kinematics import (
    derive_kinematics,
    net_displacement,
    path_length,
    smooth_positions,
    speed_retention,
)


def face_offense(
    x: np.ndarray | list[float],
    y: np.ndarray | list[float],
    play_direction: str | None,
) -> tuple[np.ndarray, np.ndarray]:
    """Turn a left-moving play around so the offense faces the same way.

    Negating both axes is a half turn. It does not mirror an in-break into
    an out-break. Combine traces pass ``play_direction=None`` and stay put.
    """
    x_arr = np.asarray(x, dtype=float)
    y_arr = np.asarray(y, dtype=float)
    if play_direction is not None and str(play_direction).strip().lower() == "left":
        return -x_arr, -y_arr
    return x_arr.copy(), y_arr.copy()


def rotate_approach_to_x(
    x: np.ndarray,
    y: np.ndarray,
    approach_frames: int,
) -> tuple[np.ndarray, np.ndarray, bool]:
    """Rotate so the first approach vector points along +x.

    A tiny early vector is left unrotated and reported as not aligned.
    """
    end = min(max(approach_frames, 1), len(x) - 1)
    dx = float(x[end] - x[0])
    dy = float(y[end] - y[0])
    if dx * dx + dy * dy < 1e-6:
        return x.copy(), y.copy(), False
    angle = float(np.arctan2(dy, dx))
    cosine = float(np.cos(-angle))
    sine = float(np.sin(-angle))
    rotated_x = cosine * x - sine * y
    rotated_y = sine * x + cosine * y
    return rotated_x, rotated_y, True


def _empty_result(n: int, reason: str) -> dict[str, object]:
    return {
        "stable": False,
        "reason": reason,
        "aligned": False,
        "censored_exit": True,
        "break_index": None,
        "approach": (0, 0),
        "break_window": (0, 0),
        "exit": (0, 0),
        "approach_speed": None,
        "peak_braking": None,
        "speed_retention": None,
        "heading_change": None,
        "heading_change_signed": None,
        "path_length": None,
        "net_displacement": None,
        "path_ratio": None,
        "n_frames": n,
    }


def segment_trace(
    x: np.ndarray | list[float],
    y: np.ndarray | list[float],
    t: np.ndarray | list[float],
    *,
    smooth_window: int,
    smooth_polyorder: int,
    min_speed: float,
    break_half_window: int,
    min_break_radians: float,
    approach_heading_frames: int,
    min_frames: int,
    min_approach_frames: int,
    min_exit_frames: int,
) -> dict[str, object]:
    """Return phase bounds and summaries for one already direction-faced trace."""
    x_arr = np.asarray(x, dtype=float)
    y_arr = np.asarray(y, dtype=float)
    t_arr = np.asarray(t, dtype=float)
    n = len(x_arr)
    if n < min_frames or n < smooth_window:
        return _empty_result(n, "too_short")
    if not (np.isfinite(x_arr).all() and np.isfinite(y_arr).all() and np.isfinite(t_arr).all()):
        return _empty_result(n, "non_finite")

    smooth_x, smooth_y = smooth_positions(x_arr, y_arr, smooth_window, smooth_polyorder)
    aligned_x, aligned_y, aligned = rotate_approach_to_x(
        smooth_x, smooth_y, approach_heading_frames
    )
    derived = derive_kinematics(aligned_x, aligned_y, t_arr, min_speed=min_speed)
    turn = np.asarray(derived["turn"], dtype=float)
    speed = np.asarray(derived["speed"], dtype=float)
    head = np.asarray(derived["heading"], dtype=float)
    tangential = np.asarray(derived["tangential_acceleration"], dtype=float)
    eligible = np.isfinite(turn) & (speed >= min_speed)
    candidates = np.flatnonzero(eligible)
    candidates = candidates[candidates - break_half_window >= min_approach_frames]
    if candidates.size == 0:
        result = _empty_result(n, "no_moving_turn" if not eligible.any() else "approach_too_short")
        result["aligned"] = aligned
        return result

    break_index = int(candidates[np.argmax(np.abs(turn[candidates]))])
    start = max(0, break_index - break_half_window)
    stop = min(n, break_index + break_half_window + 1)

    heading_signed = _signed_change(head, start, stop)
    heading_abs = None if heading_signed is None else abs(heading_signed)
    stable = heading_abs is not None and heading_abs >= min_break_radians
    exit_start = stop
    censored = (n - exit_start) < min_exit_frames
    approach_speed = _finite_median(speed[0:start])
    peak_braking = _finite_min(tangential[start:stop])
    retention = speed_retention(speed, (0, start), (exit_start, n))
    if censored:
        retention = float("nan")
    xy_path = path_length(aligned_x, aligned_y)
    displacement = net_displacement(aligned_x, aligned_y)
    path_ratio = (xy_path / displacement) if displacement > 1e-6 else None
    return {
        "stable": stable,
        "reason": "ok" if stable else "turn_too_small",
        "aligned": aligned,
        "censored_exit": censored,
        "break_index": break_index,
        "approach": (0, start),
        "break_window": (start, stop),
        "exit": (exit_start, n),
        "approach_speed": approach_speed,
        "peak_braking": peak_braking,
        "speed_retention": None if not np.isfinite(retention) else float(retention),
        "heading_change": heading_abs,
        "heading_change_signed": heading_signed,
        "path_length": xy_path,
        "net_displacement": displacement,
        "path_ratio": path_ratio,
        "n_frames": n,
        "x_aligned": aligned_x,
        "y_aligned": aligned_y,
        "speed": speed,
    }


def _signed_change(heading: np.ndarray, start: int, stop: int) -> float | None:
    window = heading[start:stop]
    finite = window[np.isfinite(window)]
    if finite.size < 2:
        return None
    return float(finite[-1] - finite[0])


def _finite_median(values: np.ndarray) -> float | None:
    finite = values[np.isfinite(values)]
    if finite.size == 0:
        return None
    return float(np.median(finite))


def _finite_min(values: np.ndarray) -> float | None:
    finite = values[np.isfinite(values)]
    if finite.size == 0:
        return None
    return float(np.min(finite))


def clip_to_events(
    events: list[object],
    start_event: str,
    end_event: str,
) -> tuple[int, int] | None:
    """Return a half-open slice from the start event through the end event."""
    start = next((index for index, value in enumerate(events) if value == start_event), None)
    end = next((index for index, value in enumerate(events) if value == end_event), None)
    if start is None or end is None or end <= start:
        return None
    return start, end + 1


def is_nullified(value: object) -> bool:
    if value is None:
        return False
    return str(value).strip().upper() in {"Y", "TRUE", "T", "1"}
