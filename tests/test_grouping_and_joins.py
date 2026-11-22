"""Join math, drill-name suggestions, and the feasibility gate. Synthetic only."""

from __future__ import annotations

from pathlib import Path

import polars as pl
import pytest

from routedna.analysis.wr_audit import choose_pair, classify_pair
from routedna.data.convert import convert_file
from routedna.data.discover import suggest_drill_aliases
from routedna.data.load import assert_outside_raw
from routedna.data.safety import tracked_data_violations
from routedna.data.validate import coverage, key_uniqueness, select_grain


def test_ball_rows_are_duplicates_until_entity_type_is_in_the_key() -> None:
    frame = pl.DataFrame(
        {
            "entity_type": ["PLAYER", "BALL"],
            "nfl_id": [1, 1],
            "drill_name": ["DAGGER_ROUTE_LEFT", "DAGGER_ROUTE_LEFT"],
            "attempt": [1, 1],
            "time": ["2025-03-02T00:00:00.000", "2025-03-02T00:00:00.000"],
        }
    )
    without_entity = key_uniqueness(frame, ["nfl_id", "drill_name", "attempt", "time"])
    with_entity = key_uniqueness(frame, ["entity_type", "nfl_id", "drill_name", "attempt", "time"])
    assert without_entity["unique"] is False
    assert without_entity["extra_rows"] == 1
    assert with_entity["unique"] is True


def test_coverage_reports_unmatched_keys() -> None:
    left = pl.DataFrame({"nfl_id": [1, 2, 3]})
    right = pl.DataFrame({"nfl_id": [1, 1, 4]})
    stats = coverage(left, right, ["nfl_id"])
    assert stats["left_keys"] == 3
    assert stats["right_keys"] == 2
    assert stats["matched_keys"] == 1
    assert stats["unmatched_left"] == 2
    assert stats["unmatched_right"] == 1
    assert stats["left_match_rate"] == pytest.approx(1 / 3)


def test_grain_selection_prefers_entity_type() -> None:
    chosen = select_grain(
        [
            {
                "name": "without_entity",
                "keys": ["nfl_id", "time"],
                "status": "verified_not_unique",
                "unique": False,
            },
            {
                "name": "with_entity",
                "keys": ["entity_type", "nfl_id", "time"],
                "status": "verified_unique",
                "unique": True,
            },
        ]
    )
    assert chosen is not None
    assert chosen["name"] == "with_entity"


def test_speed_out_names_are_suggestions_and_directions_are_not() -> None:
    suggestions = suggest_drill_aliases(
        [
            "SPEED_OUT_LEFT",
            "SPEED_OUT_ROUTE_LEFT",
            "POST_CORNER_ROUTE_LEFT",
            "POST_CORNER_ROUTE_RIGHT",
            "OVER_THE_SHOULDER_ADJUST",
            "OVER_SHOULDER_ADJUST",
        ]
    )
    groups = [set(item["observed_names"]) for item in suggestions]
    assert {"SPEED_OUT_LEFT", "SPEED_OUT_ROUTE_LEFT"} in groups
    assert {"OVER_THE_SHOULDER_ADJUST", "OVER_SHOULDER_ADJUST"} in groups
    assert not any("LEFT" in name and "RIGHT" in name for group in groups for name in group)
    assert all(item["action"] == "not_applied" for item in suggestions)


def test_pair_gate_boundaries() -> None:
    assert classify_pair(40, 40, 0.5) == "go"
    assert classify_pair(40, 39, 1.0) == "fallback_movement"
    assert classify_pair(40, 40, 0.49) == "fallback_movement"
    assert classify_pair(39, 39, 1.0) == "no_go"
    chosen = choose_pair(
        [
            {
                "family": "breaking",
                "drill_name": "B",
                "route": "OUT",
                "overlap_wr": 10,
                "wr_with_separation": 10,
                "overlap_reg_plays_with_separation": 10,
            },
            {
                "family": "breaking",
                "drill_name": "A",
                "route": "IN",
                "overlap_wr": 50,
                "wr_with_separation": 45,
                "overlap_reg_plays_with_separation": 80,
            },
            {
                "family": "control",
                "drill_name": "A",
                "route": "GO",
                "overlap_wr": 90,
                "wr_with_separation": 90,
                "overlap_reg_plays_with_separation": 100,
            },
        ]
    )
    assert chosen is not None
    assert chosen["route"] == "IN"
    assert chosen["drill_name"] == "A"


def test_tracked_path_rules() -> None:
    violations = tracked_data_violations(
        [
            "data/raw/.gitkeep",
            "data/raw/players.csv",
            "data/processed/players.parquet",
            "docs/data_dictionary.md",
            "outputs/figures/.gitkeep",
            "outputs/figures/combine_attempt.html",
            "outputs/reports/wr_feasibility.md",
            ".env",
            "secrets/kaggle.json",
        ]
    )
    assert "data/raw/players.csv" in violations
    assert "data/processed/players.parquet" in violations
    assert "outputs/figures/combine_attempt.html" in violations
    assert ".env" in violations
    assert "secrets/kaggle.json" in violations
    assert "docs/data_dictionary.md" not in violations
    assert "outputs/reports/wr_feasibility.md" not in violations
    assert "data/raw/.gitkeep" not in violations


def test_convert_refuses_to_write_into_raw(tmp_path: Path) -> None:
    raw = tmp_path / "raw"
    raw.mkdir()
    with pytest.raises(RuntimeError):
        assert_outside_raw(raw / "players.parquet", raw)


def test_convert_round_trip_and_tracking_season(tmp_path: Path) -> None:
    raw = tmp_path / "raw"
    processed = tmp_path / "processed"
    raw.mkdir()
    source = raw / "game_tracking_2024.csv"
    source.write_text("game_id,nfl_id,x\n10,3,1.5\n11,4,2.5\n", encoding="utf-8")
    dest = processed / "game_tracking_2024.parquet"
    result = convert_file(source, dest, raw_dir=raw)
    assert result["rows"] == 2
    assert result["tracking_season"] == 2024
    frame = pl.read_parquet(dest)
    assert frame["tracking_season"].to_list() == [2024, 2024]
    assert not (raw / "game_tracking_2024.parquet").exists()
