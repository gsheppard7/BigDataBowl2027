"""Synthetic-data checks for position derivatives. Not competition tracking."""

from __future__ import annotations

import numpy as np
import pytest

from routedna.features.kinematics import (
    acceleration,
    curvature,
    derive_kinematics,
    net_displacement,
    path_length,
    scalar_speed,
    smooth_positions,
    speed_retention,
    tangential_acceleration,
    velocity,
)


def test_constant_velocity_straight_line() -> None:
    t = np.arange(0.0, 1.0 + 1e-9, 0.1)
    x = 10.0 * t
    y = np.zeros_like(t)
    vx, vy = velocity(x, y, t)
    speed = scalar_speed(vx, vy)
    ax, ay = acceleration(vx, vy, t)
    np.testing.assert_allclose(speed, 10.0, atol=1e-8)
    np.testing.assert_allclose(ax, 0.0, atol=1e-8)
    np.testing.assert_allclose(ay, 0.0, atol=1e-8)
    assert path_length(x, y) == pytest.approx(10.0)
    assert net_displacement(x, y) == pytest.approx(10.0)
    derived = derive_kinematics(x, y, t)
    assert derived["path_length"] == pytest.approx(derived["net_displacement"])


def test_constant_acceleration() -> None:
    t = np.linspace(0.0, 2.0, 21)
    x = t**2
    y = np.zeros_like(t)
    vx, _vy = velocity(x, y, t)
    np.testing.assert_allclose(vx[1:-1], 2.0 * t[1:-1], atol=1e-8)
    ax, _ay = acceleration(vx, vy := np.zeros_like(vx), t)
    np.testing.assert_allclose(ax[2:-2], 2.0, atol=1e-6)
    assert vy.shape == vx.shape


def test_braking_is_negative_tangential_acceleration() -> None:
    t = np.linspace(0.0, 2.0, 21)
    x = 8.0 * t - t**2
    y = np.zeros_like(t)
    speed = scalar_speed(*velocity(x, y, t))
    np.testing.assert_allclose(speed[1:-1], 8.0 - 2.0 * t[1:-1], atol=1e-6)
    tangential = tangential_acceleration(speed, t)
    np.testing.assert_allclose(tangential[2:-2], -2.0, atol=1e-5)
    assert np.all(tangential[2:-2] < 0)


def test_circle_curvature_and_longer_path() -> None:
    omega = 0.4
    radius = 10.0
    theta = np.arange(0.0, np.pi, 0.02)
    t = theta / omega
    x = radius * np.cos(theta)
    y = radius * np.sin(theta)
    curve = curvature(x, y, t, min_speed=0.5)
    interior = curve[8:-8]
    interior = interior[np.isfinite(interior)]
    assert interior.size > 0
    assert abs(float(np.median(np.abs(interior))) - 1.0 / radius) < 0.02
    assert path_length(x, y) > net_displacement(x, y)


def test_repeated_timestamp_does_not_explode() -> None:
    # An interior duplicate whose outer span is nonzero stays finite.
    t = np.array([0.0, 0.1, 0.1, 0.2, 0.3])
    x = np.array([0.0, 1.0, 1.0, 2.0, 3.0])
    y = np.zeros_like(x)
    speed = scalar_speed(*velocity(x, y, t))
    assert np.all(np.isfinite(speed))

    # A zero step at the edge has no one-sided derivative.
    t_edge = np.array([0.0, 0.0, 0.1, 0.2])
    x_edge = np.array([0.0, 0.0, 1.0, 2.0])
    edge = scalar_speed(*velocity(x_edge, np.zeros_like(x_edge), t_edge))
    assert np.isnan(edge[0])
    assert not np.any(np.isinf(edge))


def test_speed_retention_guards() -> None:
    speed = np.array([4.0, 4.0, 1.0, 3.0, 3.0])
    assert speed_retention(speed, (0, 2), (3, 5)) == pytest.approx(0.75)
    assert np.isnan(speed_retention(speed, (0, 0), (3, 5)))
    assert np.isnan(speed_retention(np.array([0.0, 0.0, 3.0]), (0, 2), (2, 3)))
    with pytest.raises(ValueError):
        speed_retention(speed, (0, 8), (0, 1))


def test_savgol_preserves_a_line_and_reduces_noise() -> None:
    x = np.linspace(0.0, 10.0, 31)
    y = np.zeros_like(x)
    smoothed_x, smoothed_y = smooth_positions(x, y, window=7, polyorder=2)
    np.testing.assert_allclose(smoothed_x, x, atol=1e-8)
    np.testing.assert_allclose(smoothed_y, y, atol=1e-8)

    rng = np.random.default_rng(0)
    t = np.arange(0.0, 5.0, 0.1)
    noisy_y = rng.normal(0.0, 0.25, size=t.shape)
    raw = scalar_speed(*velocity(4.0 * t, noisy_y, t))
    smooth_x, smooth_y = smooth_positions(4.0 * t, noisy_y, window=11, polyorder=2)
    smoothed = scalar_speed(*velocity(smooth_x, smooth_y, t))
    assert np.nanstd(smoothed) < np.nanstd(raw)

    with pytest.raises(ValueError):
        smooth_positions(x, y, window=6, polyorder=2)
    with pytest.raises(ValueError):
        smooth_positions(x[:4], y[:4], window=7, polyorder=2)
