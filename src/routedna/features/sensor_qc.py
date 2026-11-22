"""Compare x/y derivatives with the published tracking columns.

Heading uses an inferred NFL direction convention: 0 degrees points along +y
and angles increase clockwise. That conversion is labeled inferred in the
report. The raw degree gap is stored as well.
"""

from __future__ import annotations

import numpy as np

from routedna.features.kinematics import derive_kinematics

_TWO_PI = 2.0 * np.pi


def published_dir_to_math_radians(dir_degrees: np.ndarray | list[float]) -> np.ndarray:
    """Convert a published ``dir`` into the same angle as ``atan2(vy, vx)``.

    The convention is inferred from prior NFL tracking releases, not from a
    field manual shipped with this download.
    """
    degrees = np.asarray(dir_degrees, dtype=float)
    math_degrees = np.mod(90.0 - degrees, 360.0)
    radians = np.deg2rad(math_degrees)
    return (radians + np.pi) % _TWO_PI - np.pi


def _circular_abs_degrees(left: np.ndarray, right: np.ndarray) -> np.ndarray:
    delta = (left - right + np.pi) % _TWO_PI - np.pi
    return np.abs(np.rad2deg(delta))


def compare_trace(
    x: np.ndarray | list[float],
    y: np.ndarray | list[float],
    t: np.ndarray | list[float],
    published_speed: np.ndarray | list[float],
    published_step: np.ndarray | list[float],
    published_dir: np.ndarray | list[float],
    *,
    min_speed: float,
    min_compared_frames: int,
    max_speed_mae: float,
    max_path_relative_error: float,
    max_heading_mae_deg: float,
) -> dict[str, float | bool | int | None]:
    """Score one trace. Insufficient overlap is not counted as a disagreement."""
    derived = derive_kinematics(x, y, t, min_speed=min_speed)
    speed = np.asarray(derived["speed"], dtype=float)
    published_speed_arr = np.asarray(published_speed, dtype=float)
    speed_ok = np.isfinite(speed) & np.isfinite(published_speed_arr)
    speed_mae = (
        float(np.median(np.abs(speed[speed_ok] - published_speed_arr[speed_ok])))
        if int(speed_ok.sum()) >= min_compared_frames
        else None
    )

    steps = np.asarray(published_step, dtype=float)
    finite_steps = steps[np.isfinite(steps)]
    xy_path = float(derived["path_length"])
    step_path = float(np.sum(finite_steps)) if finite_steps.size else float("nan")
    if xy_path > 1.0 and np.isfinite(step_path):
        path_relative_error = abs(xy_path - step_path) / xy_path
    else:
        path_relative_error = None

    raw_heading = np.arctan2(
        np.asarray(derived["vy"], dtype=float), np.asarray(derived["vx"], dtype=float)
    )
    converted = published_dir_to_math_radians(published_dir)
    heading_ok = (speed >= min_speed) & np.isfinite(raw_heading) & np.isfinite(converted)
    if int(heading_ok.sum()) >= min_compared_frames:
        heading_mae = float(
            np.median(_circular_abs_degrees(raw_heading[heading_ok], converted[heading_ok]))
        )
        raw_dir = np.deg2rad(np.mod(np.asarray(published_dir, dtype=float), 360.0))
        raw_dir = (raw_dir + np.pi) % _TWO_PI - np.pi
        raw_heading_mae = float(
            np.median(_circular_abs_degrees(raw_heading[heading_ok], raw_dir[heading_ok]))
        )
    else:
        heading_mae = None
        raw_heading_mae = None

    comparable = (
        speed_mae is not None and path_relative_error is not None and heading_mae is not None
    )
    disagrees = bool(
        comparable
        and (
            speed_mae > max_speed_mae
            or path_relative_error > max_path_relative_error
            or heading_mae > max_heading_mae_deg
        )
    )
    return {
        "comparable": comparable,
        "disagrees": disagrees,
        "speed_disagrees": bool(speed_mae is not None and speed_mae > max_speed_mae),
        "path_disagrees": bool(
            path_relative_error is not None and path_relative_error > max_path_relative_error
        ),
        "heading_disagrees": bool(heading_mae is not None and heading_mae > max_heading_mae_deg),
        "speed_mae": speed_mae,
        "path_length": xy_path,
        "published_step_sum": step_path if np.isfinite(step_path) else None,
        "path_relative_error": path_relative_error,
        "heading_mae_deg": heading_mae,
        "heading_mae_deg_without_conversion": raw_heading_mae,
        "n_speed_frames": int(speed_ok.sum()),
        "n_heading_frames": int(heading_ok.sum()),
    }


def summarize_comparisons(
    rows: list[dict[str, float | bool | int | None]],
) -> dict[str, float | int | None]:
    """Aggregate trace scores. Medians ignore traces that were not comparable."""
    comparable = [row for row in rows if row.get("comparable")]
    disagree = [row for row in comparable if row.get("disagrees")]

    def _median(key: str) -> float | None:
        values = [float(row[key]) for row in comparable if row.get(key) is not None]
        if not values:
            return None
        return float(np.median(values))

    def _share(key: str) -> float | None:
        if not comparable:
            return None
        return sum(bool(row.get(key)) for row in comparable) / len(comparable)

    return {
        "n_traces": len(rows),
        "n_comparable": len(comparable),
        "n_disagree": len(disagree),
        "share_disagree": (len(disagree) / len(comparable)) if comparable else None,
        "share_speed_disagree": _share("speed_disagrees"),
        "share_path_disagree": _share("path_disagrees"),
        "share_heading_disagree": _share("heading_disagrees"),
        "median_speed_mae": _median("speed_mae"),
        "median_path_relative_error": _median("path_relative_error"),
        "median_heading_mae_deg": _median("heading_mae_deg"),
        "median_heading_mae_deg_without_conversion": _median("heading_mae_deg_without_conversion"),
    }
