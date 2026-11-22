"""Kinematics from one time-ordered x/y trace.

These functions operate on a single attempt or play. They do not look at the
published ``s``, ``a``, or ``dis`` columns. Call them on one continuous trace;
do not concatenate attempts and then smooth across the join.

Positions are treated as yards and ``t`` as seconds when the caller wants
yards/s and yards/s^2. The functions themselves only require a consistent
coordinate unit and a time unit.
"""

from __future__ import annotations

import numpy as np
from scipy import signal

# Heading and curvature are unstable when the athlete is nearly stopped.
DEFAULT_MIN_SPEED = 0.5


def _as_float_array(values: np.ndarray | list[float], name: str) -> np.ndarray:
    array = np.asarray(values, dtype=float)
    if array.ndim != 1:
        raise ValueError(f"{name} must be a one-dimensional sequence")
    return array


def _require_same_length(*arrays: np.ndarray) -> None:
    lengths = {len(array) for array in arrays}
    if len(lengths) != 1:
        raise ValueError("x, y, and t must have the same length")


def _derivative(values: np.ndarray, t: np.ndarray) -> np.ndarray:
    """Central difference in the interior, one-sided at the ends.

    A zero or non-finite time step becomes NaN rather than an infinite spike.
    """
    out = np.full(values.shape, np.nan, dtype=float)
    n = len(values)
    if n < 2:
        return out
    step = np.diff(t)
    if n >= 3:
        span = t[2:] - t[:-2]
        delta = values[2:] - values[:-2]
        with np.errstate(divide="ignore", invalid="ignore"):
            middle = delta / span
        middle[(span == 0) | ~np.isfinite(span)] = np.nan
        out[1:-1] = middle
    if np.isfinite(step[0]) and step[0] != 0:
        out[0] = (values[1] - values[0]) / step[0]
    if np.isfinite(step[-1]) and step[-1] != 0:
        out[-1] = (values[-1] - values[-2]) / step[-1]
    return out


def velocity(
    x: np.ndarray | list[float],
    y: np.ndarray | list[float],
    t: np.ndarray | list[float],
) -> tuple[np.ndarray, np.ndarray]:
    """Return ``(vx, vy)`` from central differences of position."""
    x_arr = _as_float_array(x, "x")
    y_arr = _as_float_array(y, "y")
    t_arr = _as_float_array(t, "t")
    _require_same_length(x_arr, y_arr, t_arr)
    return _derivative(x_arr, t_arr), _derivative(y_arr, t_arr)


def scalar_speed(vx: np.ndarray | list[float], vy: np.ndarray | list[float]) -> np.ndarray:
    """Euclidean speed from velocity components."""
    vx_arr = _as_float_array(vx, "vx")
    vy_arr = _as_float_array(vy, "vy")
    _require_same_length(vx_arr, vy_arr)
    return np.hypot(vx_arr, vy_arr)


def acceleration(
    vx: np.ndarray | list[float],
    vy: np.ndarray | list[float],
    t: np.ndarray | list[float],
) -> tuple[np.ndarray, np.ndarray]:
    """Return ``(ax, ay)`` from central differences of velocity."""
    vx_arr = _as_float_array(vx, "vx")
    vy_arr = _as_float_array(vy, "vy")
    t_arr = _as_float_array(t, "t")
    _require_same_length(vx_arr, vy_arr, t_arr)
    return _derivative(vx_arr, t_arr), _derivative(vy_arr, t_arr)


def tangential_acceleration(
    speed: np.ndarray | list[float],
    t: np.ndarray | list[float],
) -> np.ndarray:
    """Signed change in speed along the path.

    Negative values are deceleration. This is not the vector magnitude of
    ``(ax, ay)``, which is unsigned and also includes turning.
    """
    speed_arr = _as_float_array(speed, "speed")
    t_arr = _as_float_array(t, "t")
    _require_same_length(speed_arr, t_arr)
    return _derivative(speed_arr, t_arr)


def _unwrap_finite(angles: np.ndarray) -> np.ndarray:
    """Unwrap contiguous finite runs. NaN gaps stay NaN and are not crossed."""
    out = np.full(angles.shape, np.nan, dtype=float)
    finite = np.isfinite(angles)
    if not finite.any():
        return out
    indices = np.flatnonzero(finite)
    breaks = np.where(np.diff(indices) > 1)[0]
    starts = np.concatenate(([0], breaks + 1))
    ends = np.concatenate((breaks + 1, [len(indices)]))
    for start, end in zip(starts, ends, strict=True):
        run = indices[start:end]
        out[run] = np.unwrap(angles[run])
    return out


def heading(
    vx: np.ndarray | list[float],
    vy: np.ndarray | list[float],
    speed: np.ndarray | list[float] | None = None,
    *,
    min_speed: float = DEFAULT_MIN_SPEED,
) -> np.ndarray:
    """Unwrapped heading in radians, from ``atan2(vy, vx)``.

    Samples slower than ``min_speed`` are NaN. A stopped frame does not get a
    trustworthy direction from a noisy velocity vector.
    """
    vx_arr = _as_float_array(vx, "vx")
    vy_arr = _as_float_array(vy, "vy")
    _require_same_length(vx_arr, vy_arr)
    if speed is None:
        speed_arr = np.hypot(vx_arr, vy_arr)
    else:
        speed_arr = _as_float_array(speed, "speed")
        _require_same_length(vx_arr, speed_arr)
    raw = np.arctan2(vy_arr, vx_arr)
    raw = np.where(speed_arr >= min_speed, raw, np.nan)
    return _unwrap_finite(raw)


def turn_angle(unwrapped_heading: np.ndarray | list[float]) -> np.ndarray:
    """Frame-to-frame change in unwrapped heading, in radians.

    The first sample is NaN. A step that touches a NaN heading is NaN, so a
    gap below the speed threshold does not look like a huge turn.
    """
    heading_arr = _as_float_array(unwrapped_heading, "unwrapped_heading")
    delta = np.full(heading_arr.shape, np.nan, dtype=float)
    if len(heading_arr) < 2:
        return delta
    step = np.diff(heading_arr)
    delta[1:] = step
    return delta


def path_length(x: np.ndarray | list[float], y: np.ndarray | list[float]) -> float:
    """Sum of successive straight-line steps between samples."""
    x_arr = _as_float_array(x, "x")
    y_arr = _as_float_array(y, "y")
    _require_same_length(x_arr, y_arr)
    if len(x_arr) < 2:
        return 0.0
    return float(np.sum(np.hypot(np.diff(x_arr), np.diff(y_arr))))


def net_displacement(x: np.ndarray | list[float], y: np.ndarray | list[float]) -> float:
    """Straight-line distance from the first sample to the last."""
    x_arr = _as_float_array(x, "x")
    y_arr = _as_float_array(y, "y")
    _require_same_length(x_arr, y_arr)
    if len(x_arr) == 0:
        return 0.0
    return float(np.hypot(x_arr[-1] - x_arr[0], y_arr[-1] - y_arr[0]))


def curvature(
    x: np.ndarray | list[float],
    y: np.ndarray | list[float],
    t: np.ndarray | list[float],
    *,
    min_speed: float = DEFAULT_MIN_SPEED,
) -> np.ndarray:
    """Signed curvature ``d(heading) / ds`` in radians per distance unit.

    Samples below ``min_speed``, and steps with no path length, are NaN.
    """
    x_arr = _as_float_array(x, "x")
    y_arr = _as_float_array(y, "y")
    t_arr = _as_float_array(t, "t")
    _require_same_length(x_arr, y_arr, t_arr)
    vx, vy = velocity(x_arr, y_arr, t_arr)
    speed = scalar_speed(vx, vy)
    head = heading(vx, vy, speed, min_speed=min_speed)
    out = np.full(x_arr.shape, np.nan, dtype=float)
    n = len(x_arr)
    if n < 2:
        return out

    def _step_path(i: int, j: int) -> float:
        return float(np.hypot(x_arr[j] - x_arr[i], y_arr[j] - y_arr[i]))

    for i in range(n):
        if not np.isfinite(speed[i]) or speed[i] < min_speed or not np.isfinite(head[i]):
            continue
        if 0 < i < n - 1 and np.isfinite(head[i - 1]) and np.isfinite(head[i + 1]):
            ds = _step_path(i - 1, i) + _step_path(i, i + 1)
            if ds > 0:
                out[i] = (head[i + 1] - head[i - 1]) / ds
        elif i == 0 and np.isfinite(head[1]):
            ds = _step_path(0, 1)
            if ds > 0:
                out[i] = (head[1] - head[0]) / ds
        elif i == n - 1 and np.isfinite(head[i - 1]):
            ds = _step_path(i - 1, i)
            if ds > 0:
                out[i] = (head[i] - head[i - 1]) / ds
    return out


def smooth_series(
    values: np.ndarray | list[float],
    window: int,
    polyorder: int,
) -> np.ndarray:
    """Savitzky-Golay smooth of one finite series.

    The window has to be odd, at least 3, no longer than the series, and
    strictly longer than ``polyorder``. This function sees only the array it
    is given, so it cannot smooth across an attempt boundary unless the caller
    concatenates attempts first. Do not do that.
    """
    series = _as_float_array(values, "values")
    if not isinstance(window, (int, np.integer)) or isinstance(window, bool):
        raise TypeError("window must be an integer")
    if not isinstance(polyorder, (int, np.integer)) or isinstance(polyorder, bool):
        raise TypeError("polyorder must be an integer")
    window = int(window)
    polyorder = int(polyorder)
    if window % 2 == 0:
        raise ValueError("Savitzky-Golay window must be odd")
    if window < 3:
        raise ValueError("Savitzky-Golay window must be at least 3")
    if window > len(series):
        raise ValueError("Savitzky-Golay window is longer than the series")
    if polyorder < 0 or polyorder >= window:
        raise ValueError("polyorder must be >= 0 and smaller than the window")
    if len(series) == 0 or not np.isfinite(series).all():
        raise ValueError("Savitzky-Golay input must be finite and non-empty")
    smoothed = signal.savgol_filter(
        series, window_length=window, polyorder=polyorder, mode="interp"
    )
    return np.asarray(smoothed, dtype=float)


def smooth_positions(
    x: np.ndarray | list[float],
    y: np.ndarray | list[float],
    window: int,
    polyorder: int,
) -> tuple[np.ndarray, np.ndarray]:
    """Smooth x and y separately. Each call is one attempt."""
    return smooth_series(x, window, polyorder), smooth_series(y, window, polyorder)


def _window(speed: np.ndarray, bounds: tuple[int, int], name: str) -> np.ndarray:
    start, end = bounds
    if not isinstance(start, (int, np.integer)) or isinstance(start, bool):
        raise TypeError(f"{name} start must be an integer")
    if not isinstance(end, (int, np.integer)) or isinstance(end, bool):
        raise TypeError(f"{name} end must be an integer")
    start = int(start)
    end = int(end)
    if start < 0 or end > len(speed) or start > end:
        raise ValueError(f"{name} window {(start, end)} is outside 0..{len(speed)}")
    return speed[start:end]


def speed_retention(
    speed: np.ndarray | list[float],
    entry: tuple[int, int],
    exit: tuple[int, int],
    *,
    min_entry_speed: float = 1e-3,
) -> float:
    """Median exit speed divided by median entry speed.

    ``entry`` and ``exit`` are half-open index windows chosen by the caller.
    An empty finite window, or an entry median below ``min_entry_speed``,
    returns NaN instead of dividing by zero. This does not decide where a
    route break is.
    """
    speed_arr = _as_float_array(speed, "speed")
    entry_vals = _window(speed_arr, entry, "entry")
    exit_vals = _window(speed_arr, exit, "exit")
    entry_vals = entry_vals[np.isfinite(entry_vals)]
    exit_vals = exit_vals[np.isfinite(exit_vals)]
    if entry_vals.size == 0 or exit_vals.size == 0:
        return float("nan")
    base = float(np.median(entry_vals))
    if abs(base) < min_entry_speed:
        return float("nan")
    return float(np.median(exit_vals) / base)


def derive_kinematics(
    x: np.ndarray | list[float],
    y: np.ndarray | list[float],
    t: np.ndarray | list[float],
    *,
    min_speed: float = DEFAULT_MIN_SPEED,
) -> dict[str, np.ndarray | float]:
    """Velocity, speed, acceleration, heading, turn, and curvature for one trace."""
    x_arr = _as_float_array(x, "x")
    y_arr = _as_float_array(y, "y")
    t_arr = _as_float_array(t, "t")
    _require_same_length(x_arr, y_arr, t_arr)
    vx, vy = velocity(x_arr, y_arr, t_arr)
    speed = scalar_speed(vx, vy)
    ax, ay = acceleration(vx, vy, t_arr)
    tangential = tangential_acceleration(speed, t_arr)
    head = heading(vx, vy, speed, min_speed=min_speed)
    return {
        "vx": vx,
        "vy": vy,
        "speed": speed,
        "ax": ax,
        "ay": ay,
        "tangential_acceleration": tangential,
        "heading": head,
        "turn": turn_angle(head),
        "curvature": curvature(x_arr, y_arr, t_arr, min_speed=min_speed),
        "path_length": path_length(x_arr, y_arr),
        "net_displacement": net_displacement(x_arr, y_arr),
    }
