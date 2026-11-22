"""Schema profiling on synthetic CSVs, plus a header check when local data exists."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from routedna.analysis.tracking_plot import (
    SYNTHETIC_TITLE,
    build_attempt_figure,
    render_attempt,
    synthetic_break,
)
from routedna.config import Settings, load_mappings, load_settings
from routedna.data.discover import compare_headers, read_header
from routedna.data.profile import run_profile


def _isolated(tmp_path: Path) -> Settings:
    real = load_settings()
    data = tmp_path / "data"
    raw = data / "raw"
    for name in ("raw", "interim", "processed", "metadata"):
        (data / name).mkdir(parents=True)
    docs = tmp_path / "docs"
    reports = tmp_path / "reports"
    figures = tmp_path / "figures"
    for path in (docs, reports, figures):
        path.mkdir()
    return Settings(
        repo_root=real.repo_root,
        data_dir=data,
        raw_dir=raw,
        interim_dir=data / "interim",
        processed_dir=data / "processed",
        metadata_dir=data / "metadata",
        outputs_dir=tmp_path / "outputs",
        figures_dir=figures,
        reports_dir=reports,
        docs_dir=docs,
        mappings_path=real.mappings_path,
        aliases_path=real.aliases_path,
    )


def test_profile_keeps_extra_columns_and_hides_names(tmp_path: Path) -> None:
    settings = _isolated(tmp_path)
    players = settings.raw_dir / "players.csv"
    players.write_text(
        "\n".join(
            [
                "nfl_id,display_name,draft_year,nfl_position,birth_date,college_name,college_conference,draft_round,draft_pick_within_round,draft_overall_pick,unexpected_note",
                "1,Secret Person,2023,WR,2000-01-01,Secret College,Test Conf,1,1,1,KEEP_COLUMN",
                "2,Other Person,2024,TE,2000-02-02,Secret College,Test Conf,NA,NA,NA,KEEP_COLUMN",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    play = settings.raw_dir / "player_play.csv"
    play.write_bytes(
        b"game_id,play_id,nfl_id,route_ran,play_description\n"
        b'1,10,1,GO,"first line\r\r\nsecond line"\n'
        b"2,11,1,SLANT,plain\n"
    )
    payload = run_profile(settings, mode="full", log=lambda *_args, **_kwargs: None)
    by_name = {item["name"]: item for item in payload["files"]}
    assert by_name["combine_tracking.csv"]["present"] is False
    player_profile = by_name["players.csv"]
    names = [column["name"] for column in player_profile["columns"]]
    assert "unexpected_note" in names
    assert "unexpected_note" in player_profile["unexpected_columns"]
    assert "display_name" in names
    draft_round = next(
        column for column in player_profile["columns"] if column["name"] == "draft_round"
    )
    assert draft_round["null_count"] == 1
    play_profile = by_name["player_play.csv"]
    assert play_profile["rows"] == 2
    assert play_profile["embedded_breaks"] is True
    text = json.dumps(payload)
    assert "Secret Person" not in text
    assert "Secret College" not in text
    assert "KEEP_COLUMN" not in text
    assert "first line" not in text
    dictionary = (settings.docs_dir / "data_dictionary.md").read_text(encoding="utf-8")
    assert "unexpected_note" in dictionary
    assert "Secret Person" not in dictionary
    join = next(
        item for item in payload["joins"] if item["name"] == "player_play_to_game_tracking_2025"
    )
    assert join["status"] == "UNVERIFIED"


def test_local_headers_match_the_mapping_when_files_exist() -> None:
    settings = load_settings()
    mappings = load_mappings(settings)["files"]
    present = [name for name in mappings if (settings.raw_dir / name).is_file()]
    if not present:
        pytest.skip("local competition CSVs are not downloaded")
    for name in present:
        observed = read_header(settings.raw_dir / name)
        expected = list(mappings[name]["columns"])
        missing, unexpected = compare_headers(observed, expected)
        assert missing == [], name
        assert unexpected == [], name


def test_synthetic_figure_is_labeled_and_equal_aspect(tmp_path: Path) -> None:
    figure = build_attempt_figure(synthetic_break())
    assert SYNTHETIC_TITLE in figure.layout.title.text
    assert figure.layout.yaxis.scaleanchor == "x"
    settings = _isolated(tmp_path)
    result = render_attempt(settings, output=tmp_path / "synthetic_attempt.html")
    assert result["synthetic"] is True
    html = result["path"].read_text(encoding="utf-8")
    assert SYNTHETIC_TITLE in html
