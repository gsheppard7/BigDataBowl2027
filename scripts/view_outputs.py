#!/usr/bin/env python3
"""Local Streamlit viewer for RouteDNA reports, figures, and attempt plots.

From the repository root:

    uv sync --extra ui
    uv run streamlit run scripts/view_outputs.py
"""

from __future__ import annotations

import webbrowser
from pathlib import Path
from typing import Any

import numpy as np
import polars as pl
import streamlit as st
import streamlit.components.v1 as components

from routedna.analysis.player_view import (
    cohort_for,
    load_player_bundle,
    segment_combine_attempt,
    segment_nfl_play,
    trait_rows,
)
from routedna.analysis.tracking_plot import (
    build_attempt_figure,
    load_attempt,
    synthetic_break,
)
from routedna.config import Settings, load_settings
from routedna.data.load import collect_lf, scan_raw_csv

REPORT_ORDER = (
    "wr_feasibility.md",
    "drill_choice.md",
    "sensor_qc.md",
    "baseline_results.md",
    "null_diagnosis.md",
    "matched_go.md",
)
DOC_ORDER = (
    "next_steps.md",
    "data_quality.md",
    "research_plan.md",
    "assumptions_and_decisions.md",
    "data_dictionary.md",
)


def main() -> None:
    st.set_page_config(
        page_title="RouteDNA viewer",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    settings = load_settings()
    st.sidebar.title("RouteDNA")
    st.sidebar.caption("Local output viewer")
    page = st.sidebar.radio(
        "Section",
        ("Player", "Overview", "Reports", "Figures", "Attempt plot", "Docs"),
        label_visibility="collapsed",
    )
    if page == "Player":
        render_player(settings)
    elif page == "Overview":
        render_overview(settings)
    elif page == "Reports":
        render_markdown_browser(settings.reports_dir, REPORT_ORDER, "Report")
    elif page == "Figures":
        render_figures(settings)
    elif page == "Attempt plot":
        render_attempt_plot(settings)
    else:
        render_markdown_browser(settings.docs_dir, DOC_ORDER, "Doc")


def render_player(settings: Settings) -> None:
    st.title("Player")
    st.info(
        "These are the movement traits used in the baseline study: approach speed, "
        "peak braking, speed retention, and heading change. They are not a single "
        "route-running grade. On the chosen drill, those Combine traits did not beat "
        "a forty-yard model for NFL braking, speed retention, or separation."
    )
    needed = (
        settings.processed_dir / "phase_attempts.parquet",
        settings.processed_dir / "phase_plays.parquet",
        settings.processed_dir / "player_model_table.parquet",
        settings.processed_dir / "players.parquet",
    )
    missing = [path.name for path in needed if not path.is_file()]
    if missing:
        st.warning("Missing processed tables: " + ", ".join(missing))
        return
    bundle = cached_player_bundle(str(settings.processed_dir))
    roster = bundle["roster"]
    if roster.height == 0:
        st.warning("No wide receivers in the phase tables.")
        return
    labels = [
        f"{row['display_name']} ({row['draft_year']})"
        for row in roster.iter_rows(named=True)
    ]
    picked = st.selectbox("Receiver", labels)
    player = roster.row(labels.index(picked), named=True)
    _render_player_summary(bundle["model"], int(player["nfl_id"]))
    source = st.radio("Source", ("Combine drill", "NFL route"), horizontal=True)
    if source == "Combine drill":
        _render_combine_player(settings, bundle, int(player["nfl_id"]), str(player["display_name"]))
    else:
        _render_nfl_player(settings, bundle, int(player["nfl_id"]), str(player["display_name"]))


def _render_player_summary(model: pl.DataFrame, nfl_id: int) -> None:
    rows = model.filter(pl.col("nfl_id") == nfl_id)
    st.subheader("Player summary")
    if rows.height == 0:
        st.caption("This receiver is not on the model table.")
        return
    row = rows.row(0, named=True)
    columns = st.columns(4)
    fields = (
        ("Forty", "forty"),
        ("Ten-yard split", "ten_yd_split"),
        ("NFL peak braking", "nfl_peak_braking"),
        ("NFL speed retention", "nfl_speed_retention"),
        ("NFL separation", "nfl_separation"),
        ("Movement plays", "n_movement_plays"),
        ("Separation plays", "n_separation_plays"),
        ("Combine approach speed", "approach_speed"),
    )
    for index, (label, key) in enumerate(fields):
        columns[index % 4].metric(label, _fmt_metric(row.get(key)))
    st.caption(
        "Combine columns are medians on the chosen drill. NFL columns are medians "
        "on regular-season POST. Counts are plays, not a score."
    )


def _render_combine_player(
    settings: Settings, bundle: dict[str, pl.DataFrame], nfl_id: int, name: str
) -> None:
    attempts = bundle["attempts"].filter(pl.col("nfl_id") == nfl_id).sort(
        ["drill_name", "attempt", "event_id"]
    )
    if attempts.height == 0:
        st.warning(f"{name} has no segmented Combine attempts.")
        return
    drills = attempts["drill_name"].unique().sort().to_list()
    drill = st.selectbox("Drill", drills)
    subset = attempts.filter(pl.col("drill_name") == drill)
    options = [
        f"attempt {row['attempt']} · {'stable' if row['stable'] else row['reason']}"
        for row in subset.iter_rows(named=True)
    ]
    choice = st.selectbox("Attempt", options)
    row = subset.row(options.index(choice), named=True)
    cohort = cohort_for(bundle["attempts"], drill_name=str(drill))
    _render_traits(row, cohort, f"stable {drill} attempts")
    try:
        traced = segment_combine_attempt(
            settings,
            nfl_id=nfl_id,
            drill_name=str(drill),
            attempt=int(row["attempt"]),
            event_id=str(row["event_id"]),
        )
    except (LookupError, FileNotFoundError) as exc:
        st.error(str(exc))
        return
    st.plotly_chart(traced["figure"], use_container_width=True)
    st.caption(traced["title"])


def _render_nfl_player(
    settings: Settings, bundle: dict[str, pl.DataFrame], nfl_id: int, name: str
) -> None:
    plays = bundle["plays"].filter(pl.col("nfl_id") == nfl_id)
    if "nullified" in plays.columns:
        plays = plays.filter(~pl.col("nullified"))
    if plays.height == 0:
        st.warning(f"{name} has no segmented POST or GO plays.")
        return
    routes = plays["route_ran"].unique().sort().to_list()
    route = st.selectbox("Route", routes)
    subset = plays.filter(pl.col("route_ran") == route).sort(["game_id", "play_id"])
    options = [
        (
            f"game {row['game_id']} play {row['play_id']} · "
            f"{'stable' if row['stable'] else row['reason']}"
        )
        for row in subset.iter_rows(named=True)
    ]
    choice = st.selectbox("Play", options)
    row = subset.row(options.index(choice), named=True)
    cohort = cohort_for(bundle["plays"], route_ran=str(route))
    _render_traits(row, cohort, f"stable {route} plays")
    separation = row.get("separation_at_pass_forward")
    st.caption(f"Separation at pass forward: {_fmt_metric(separation)} yards.")
    try:
        traced = segment_nfl_play(
            settings,
            game_id=int(row["game_id"]),
            play_id=int(row["play_id"]),
            nfl_id=nfl_id,
            route_ran=str(route),
        )
    except (LookupError, FileNotFoundError) as exc:
        st.error(str(exc))
        return
    st.plotly_chart(traced["figure"], use_container_width=True)
    st.caption(traced["title"])


def _render_traits(row: dict[str, Any], cohort: pl.DataFrame, cohort_label: str) -> None:
    st.subheader("Movement traits")
    status = "stable break" if row.get("stable") else f"not stable ({row.get('reason')})"
    censored = "exit censored" if row.get("censored_exit") else "exit observed"
    st.caption(f"{status}; {censored}. Percentiles use {cohort_label}.")
    traits = trait_rows(row, cohort)
    columns = st.columns(4)
    for column, trait in zip(columns, traits, strict=True):
        pct = trait["percentile"]
        pct_text = "percentile n/a" if pct is None else f"{pct:.0f}th percentile of cohort"
        column.metric(trait["trait"], _fmt_metric(trait["value"]))
        column.caption(pct_text)
    for trait in traits:
        st.markdown(f"**{trait['trait']}.** {trait['note']} Cohort n = {trait['cohort_n']}.")


def _fmt_metric(value: object) -> str:
    if value is None:
        return "n/a"
    if isinstance(value, bool):
        return str(value)
    try:
        number = float(value)
    except (TypeError, ValueError):
        return str(value)
    if not np.isfinite(number):
        return "n/a"
    if number.is_integer() and abs(number) >= 1:
        return str(int(number))
    return f"{number:.3f}"


@st.cache_resource(show_spinner="Loading player tables…")
def cached_player_bundle(processed_dir: str) -> dict[str, pl.DataFrame]:
    del processed_dir
    return load_player_bundle(load_settings())


def render_overview(settings: Settings) -> None:
    st.title("RouteDNA viewer")
    st.write(
        "Start with Player to pick a receiver, a drill or route, and the movement "
        "traits on that path. Reports, saved figures, and docs are in the other sections."
    )
    reports = _list_markdown(settings.reports_dir)
    figures = _list_html(settings.figures_dir)
    docs = _list_markdown(settings.docs_dir)
    tracking = settings.raw_dir / "combine_tracking.csv"
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Reports", len(reports))
    c2.metric("Figures", len(figures))
    c3.metric("Docs", len(docs))
    c4.metric("Combine tracking", "yes" if tracking.is_file() else "missing")

    st.subheader("Reports")
    if reports:
        for path in reports:
            st.markdown(f"- `{settings.display_path(path)}`")
    else:
        st.info("No reports yet. Run the scripts in the README to generate them.")

    st.subheader("Figures")
    if figures:
        for path in figures:
            st.markdown(f"- `{settings.display_path(path)}`")
    else:
        st.info(
            "No HTML figures yet. Run `visualize_attempt.py` or `segment_routes.py`."
        )


def render_markdown_browser(directory: Path, preferred: tuple[str, ...], label: str) -> None:
    st.title(label + "s")
    paths = _list_markdown(directory)
    if not paths:
        st.warning(f"No markdown files in `{directory}`.")
        return
    by_name = {path.name: path for path in paths}
    ordered = [by_name[name] for name in preferred if name in by_name]
    ordered.extend(path for path in paths if path.name not in preferred)
    names = [path.name for path in ordered]
    choice = st.selectbox(label, names)
    path = by_name[choice]
    st.caption(str(path))
    text = path.read_text(encoding="utf-8")
    st.markdown(text)
    json_sibling = path.with_suffix(".json")
    if json_sibling.is_file():
        with st.expander(f"Raw JSON (`{json_sibling.name}`)"):
            st.code(json_sibling.read_text(encoding="utf-8"), language="json")


def render_figures(settings: Settings) -> None:
    st.title("Figures")
    paths = _list_html(settings.figures_dir)
    if not paths:
        st.warning(
            "No HTML figures in `outputs/figures/`. "
            "Run `uv run python scripts/visualize_attempt.py` or "
            "`uv run python scripts/segment_routes.py`."
        )
        return
    names = [path.name for path in paths]
    choice = st.selectbox("Figure", names)
    path = next(item for item in paths if item.name == choice)
    st.caption(settings.display_path(path))
    if st.button("Open in system browser"):
        webbrowser.open(path.resolve().as_uri())
    html = path.read_text(encoding="utf-8")
    components.html(html, height=820, scrolling=True)


def render_attempt_plot(settings: Settings) -> None:
    st.title("Attempt plot")
    tracking = settings.raw_dir / "combine_tracking.csv"
    if not tracking.is_file():
        st.warning("`combine_tracking.csv` is missing. Showing the labeled synthetic path.")
        figure = build_attempt_figure(synthetic_break())
        st.plotly_chart(figure, use_container_width=True)
        return

    drills = cached_wr_drill_names(str(settings.repo_root), str(settings.raw_dir))
    if not drills:
        st.error("No WR Combine PLAYER drills found.")
        return
    default_drill = "DAGGER_ROUTE_LEFT" if "DAGGER_ROUTE_LEFT" in drills else drills[0]
    drill = st.selectbox("Drill", drills, index=drills.index(default_drill))
    keys = cached_attempt_keys(str(settings.repo_root), str(settings.raw_dir), drill)
    if not keys:
        st.error(f"No WR attempts for `{drill}`.")
        return

    labels = [
        f"nfl_id {row['nfl_id']} · attempt {row['attempt']} · event {row['event_id']}"
        for row in keys
    ]
    pick = st.selectbox("Attempt", labels, index=0)
    chosen = keys[labels.index(pick)]
    with st.spinner("Loading path…"):
        try:
            trace = load_attempt(
                settings,
                drill_name=drill,
                nfl_id=int(chosen["nfl_id"]),
                attempt=int(chosen["attempt"]),
                event_id=str(chosen["event_id"]),
            )
        except (FileNotFoundError, LookupError) as exc:
            st.error(str(exc))
            return
    figure = build_attempt_figure(trace)
    st.plotly_chart(figure, use_container_width=True)
    st.caption(trace["title"])


@st.cache_data(show_spinner=False)
def cached_wr_drill_names(repo_root: str, raw_dir: str) -> list[str]:
    del repo_root  # cache key only
    raw = Path(raw_dir)
    players = collect_lf(scan_raw_csv(raw / "players.csv").select(["nfl_id", "nfl_position"]))
    receivers = players.filter(pl.col("nfl_position") == "WR")["nfl_id"].to_list()
    frame = (
        scan_raw_csv(raw / "combine_tracking.csv")
        .filter(pl.col("entity_type") == "PLAYER")
        .filter(pl.col("nfl_id").is_in(receivers))
        .select("drill_name")
        .unique()
    )
    names = sorted(collect_lf(frame)["drill_name"].to_list())
    return [str(name) for name in names]


@st.cache_data(show_spinner="Indexing WR attempts…")
def cached_attempt_keys(
    repo_root: str, raw_dir: str, drill_name: str
) -> list[dict[str, Any]]:
    del repo_root  # cache key only
    raw = Path(raw_dir)
    players = collect_lf(scan_raw_csv(raw / "players.csv").select(["nfl_id", "nfl_position"]))
    receivers = players.filter(pl.col("nfl_position") == "WR")["nfl_id"].to_list()
    frame = (
        scan_raw_csv(raw / "combine_tracking.csv")
        .filter(pl.col("entity_type") == "PLAYER")
        .filter(pl.col("drill_name") == drill_name)
        .filter(pl.col("nfl_id").is_in(receivers))
        .select(["nfl_id", "attempt", "event_id"])
        .unique()
        .sort(["nfl_id", "attempt", "event_id"])
    )
    return collect_lf(frame).to_dicts()


def _list_markdown(directory: Path) -> list[Path]:
    if not directory.is_dir():
        return []
    return sorted(path for path in directory.glob("*.md") if path.is_file())


def _list_html(directory: Path) -> list[Path]:
    if not directory.is_dir():
        return []
    return sorted(path for path in directory.glob("*.html") if path.is_file())


if __name__ == "__main__":
    main()
