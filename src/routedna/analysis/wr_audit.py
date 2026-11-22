"""Wide-receiver feasibility audit.

The cohort is ``players.nfl_position == WR``. A Combine label of WR on a
non-WR is reported and then left out. Route families are the breaking labels
and the GO control that actually occur. Other route names stay unmapped.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Any

import polars as pl

from routedna.config import Settings
from routedna.data.discover import suggest_drill_aliases
from routedna.data.load import collect_lf, scan_raw_csv, verified_scan

BREAKING_ROUTES: tuple[str, ...] = ("IN", "OUT", "CROSS", "POST", "CORNER", "SLANT")
CONTROL_ROUTES: tuple[str, ...] = ("GO",)
MIN_OVERLAP_WR = 40
MIN_WR_WITH_SEPARATION = 40
MIN_SEPARATION_RATE = 0.5
_MEASURES = (
    "forty",
    "ten_yd_split",
    "three_cone",
    "short_shuttle",
    "vertical",
    "broad_jump",
    "bench_reps",
)


def classify_pair(overlap_wr: int, wr_with_separation: int, separation_rate: float) -> str:
    """Gate a drill × route pair. Thresholds are pre-set, not tuned on a model."""
    if (
        overlap_wr >= MIN_OVERLAP_WR
        and wr_with_separation >= MIN_WR_WITH_SEPARATION
        and separation_rate >= MIN_SEPARATION_RATE
    ):
        return "go"
    if overlap_wr >= MIN_OVERLAP_WR:
        return "fallback_movement"
    return "no_go"


def choose_pair(pairs: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Pick the breaking pair with the most receivers, then the most separation."""
    breaking = [pair for pair in pairs if pair.get("family") == "breaking"]
    if not breaking:
        return None
    ranked = sorted(
        breaking,
        key=lambda pair: (
            -int(pair["overlap_wr"]),
            -int(pair["wr_with_separation"]),
            -int(pair["overlap_reg_plays_with_separation"]),
            str(pair["route"]),
            str(pair["drill_name"]),
        ),
    )
    return ranked[0]


def audit_wr(settings: Settings, *, log: Any = print) -> dict[str, Any]:
    """Build the feasibility memo from local files and write the reports."""
    for path in (settings.reports_dir, settings.docs_dir):
        path.mkdir(parents=True, exist_ok=True)
    required = (
        "players.csv",
        "combine_tracking.csv",
        "player_play.csv",
        "games.csv",
    )
    missing = [name for name in required if not (settings.raw_dir / name).is_file()]
    if missing:
        payload = _blocked(missing)
        _write(settings, payload)
        log("WR audit blocked. Missing: " + ", ".join(missing))
        return payload

    log("WR audit: loading players, games, tracking, and plays")
    players = collect_lf(
        verified_scan(settings.raw_dir / "players.csv").select(
            ["nfl_id", "nfl_position", "draft_year"]
        )
    )
    receivers = players.filter(pl.col("nfl_position") == "WR")
    games = collect_lf(
        verified_scan(settings.raw_dir / "games.csv").select(["game_id", "season", "season_type"])
    )
    tracking = collect_lf(
        verified_scan(settings.raw_dir / "combine_tracking.csv")
        .filter(pl.col("entity_type") == "PLAYER")
        .filter(pl.col("nfl_id").is_in(receivers["nfl_id"].to_list()))
        .select(["nfl_id", "draft_year", "drill_type", "drill_name", "attempt", "event_id", "time"])
    )
    plays = collect_lf(
        verified_scan(settings.raw_dir / "player_play.csv")
        .filter(pl.col("nfl_id").is_in(receivers["nfl_id"].to_list()))
        .select(
            [
                "game_id",
                "play_id",
                "nfl_id",
                "lined_up_position",
                "route_ran",
                "separation_at_pass_forward",
                "target",
                "play_nullified_by_penalty",
            ]
        )
    )
    plays = plays.join(games, on="game_id", how="left").join(
        receivers.select(["nfl_id", "draft_year"]),
        on="nfl_id",
        how="left",
    )
    payload = _assemble(settings, receivers, tracking, plays, players)
    _write(settings, payload)
    log(
        "WR audit: "
        f"{payload['recommendation']['status']} "
        f"{payload['recommendation'].get('drill_name')} x {payload['recommendation'].get('route')}"
    )
    return payload


def _assemble(
    settings: Settings,
    receivers: pl.DataFrame,
    tracking: pl.DataFrame,
    plays: pl.DataFrame,
    players: pl.DataFrame,
) -> dict[str, Any]:
    tracking = tracking.with_columns(pl.col("time").str.to_datetime(strict=False))
    attempts = tracking.group_by(["nfl_id", "drill_name", "drill_type", "event_id", "attempt"]).agg(
        pl.len().alias("frames"),
        (pl.col("time").max() - pl.col("time").min()).dt.total_seconds().alias("duration_s"),
    )
    drills = _drill_table(attempts)
    routes = _route_table(plays)
    observed = set(routes["route"])
    families = [route for route in (*BREAKING_ROUTES, *CONTROL_ROUTES) if route in observed]
    unmapped = sorted(observed - set(families))
    pairs = _matrix(attempts, plays, drills, families)
    best = choose_pair(pairs)
    control = _control_pair(pairs, best)
    for pair in pairs:
        pair["status"] = classify_pair(
            int(pair["overlap_wr"]),
            int(pair["wr_with_separation"]),
            float(pair["separation_rate"]),
        )
    if best is not None:
        best = next(
            pair
            for pair in pairs
            if pair["drill_name"] == best["drill_name"] and pair["route"] == best["route"]
        )
    if control is not None:
        control = next(
            pair
            for pair in pairs
            if pair["drill_name"] == control["drill_name"] and pair["route"] == control["route"]
        )
    exposure = _exposure(plays)
    measurements = _measurements(settings, receivers)
    mismatches = _position_mismatches(settings, players)
    career = _career(settings, receivers)
    aliases = suggest_drill_aliases(drills["drill_name"].to_list() if drills.height else [])
    recommendation = _recommendation(best, control, exposure, measurements, drills, pairs)
    return {
        "generated_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "status": "complete",
        "cohort_rule": "players.nfl_position == WR",
        "thresholds": {
            "min_overlap_wr": MIN_OVERLAP_WR,
            "min_wr_with_separation": MIN_WR_WITH_SEPARATION,
            "min_separation_rate": MIN_SEPARATION_RATE,
        },
        "wr_count": receivers.height,
        "wr_by_draft_year": _pairs(receivers, "draft_year"),
        "wr_with_any_play": int(plays["nfl_id"].n_unique()) if plays.height else 0,
        "wr_with_tracking": int(tracking["nfl_id"].n_unique()) if tracking.height else 0,
        "position_mismatches": mismatches,
        "lined_up_position": _pairs(plays, "lined_up_position"),
        "penalty_values": _pairs(plays, "play_nullified_by_penalty"),
        "target_values": _pairs(plays, "target"),
        "plays_missing_game": int(plays["season_type"].null_count()) if plays.height else 0,
        "drills": drills.to_dicts(),
        "routes": routes.to_dicts(),
        "breaking_routes_observed": [route for route in BREAKING_ROUTES if route in observed],
        "control_routes_observed": [route for route in CONTROL_ROUTES if route in observed],
        "unmapped_routes": unmapped,
        "pairs": pairs,
        "usable_pairs": [pair for pair in pairs if pair["status"] == "go"],
        "exposure": exposure,
        "measurements": measurements,
        "career_exposure": career,
        "drill_alias_suggestions": aliases,
        "recommendation": recommendation,
    }


def _drill_table(attempts: pl.DataFrame) -> pl.DataFrame:
    if attempts.height == 0:
        return pl.DataFrame(
            schema={
                "drill_name": pl.Utf8,
                "players": pl.Int64,
                "attempts": pl.Int64,
                "frames": pl.Int64,
                "median_frames": pl.Float64,
                "median_duration_s": pl.Float64,
                "median_attempts_per_player": pl.Float64,
                "players_with_one_attempt": pl.Int64,
            }
        )
    per_player = attempts.group_by(["drill_name", "nfl_id"]).agg(pl.len().alias("n_attempts"))
    player_stats = per_player.group_by("drill_name").agg(
        pl.col("n_attempts").median().alias("median_attempts_per_player"),
        (pl.col("n_attempts") == 1).sum().alias("players_with_one_attempt"),
    )
    totals = attempts.group_by("drill_name").agg(
        pl.col("nfl_id").n_unique().alias("players"),
        pl.len().alias("attempts"),
        pl.col("frames").sum().alias("frames"),
        pl.col("frames").median().alias("median_frames"),
        pl.col("duration_s").median().alias("median_duration_s"),
    )
    return totals.join(player_stats, on="drill_name", how="left").sort(
        ["players", "drill_name"], descending=[True, False]
    )


def _route_table(plays: pl.DataFrame) -> pl.DataFrame:
    if plays.height == 0 or "route_ran" not in plays.columns:
        return pl.DataFrame({"route": []})
    regular = plays.filter(pl.col("season_type") == "REG")
    all_counts = plays.group_by("route_ran").agg(
        pl.len().alias("plays"), pl.col("nfl_id").n_unique().alias("players")
    )
    reg_counts = regular.group_by("route_ran").agg(
        pl.len().alias("reg_plays"),
        pl.col("nfl_id").n_unique().alias("reg_players"),
    )
    separated = regular.filter(pl.col("separation_at_pass_forward").is_not_null())
    sep_counts = separated.group_by("route_ran").agg(
        pl.len().alias("reg_plays_with_separation"),
        pl.col("nfl_id").n_unique().alias("reg_players_with_separation"),
    )
    reg_counts = reg_counts.join(sep_counts, on="route_ran", how="left")
    table = (
        all_counts.join(reg_counts, on="route_ran", how="left")
        .with_columns(
            pl.col("reg_plays").fill_null(0),
            pl.col("reg_players").fill_null(0),
            pl.col("reg_plays_with_separation").fill_null(0),
            pl.col("reg_players_with_separation").fill_null(0),
        )
        .rename({"route_ran": "route"})
        .sort("plays", descending=True)
    )
    labels = []
    for route in table["route"].to_list():
        if route in BREAKING_ROUTES:
            labels.append("breaking")
        elif route in CONTROL_ROUTES:
            labels.append("control")
        else:
            labels.append("unmapped")
    return table.with_columns(pl.Series("family", labels))


def _matrix(
    attempts: pl.DataFrame,
    plays: pl.DataFrame,
    drills: pl.DataFrame,
    families: list[str],
) -> list[dict[str, Any]]:
    regular = plays.filter(pl.col("season_type") == "REG")
    drill_names = drills["drill_name"].to_list() if drills.height else []
    pairs: list[dict[str, Any]] = []
    for drill in drill_names:
        drill_attempts = attempts.filter(pl.col("drill_name") == drill)
        drill_players = set(drill_attempts["nfl_id"].unique().to_list())
        for route in families:
            route_plays = regular.filter(pl.col("route_ran") == route)
            route_players = set(route_plays["nfl_id"].unique().to_list())
            both = drill_players & route_players
            overlap_attempts = drill_attempts.filter(pl.col("nfl_id").is_in(list(both)))
            overlap_plays = route_plays.filter(pl.col("nfl_id").is_in(list(both)))
            with_sep = overlap_plays.filter(pl.col("separation_at_pass_forward").is_not_null())
            reg_plays = overlap_plays.height
            sep_plays = with_sep.height
            pairs.append(
                {
                    "drill_name": drill,
                    "route": route,
                    "family": "control" if route in CONTROL_ROUTES else "breaking",
                    "drill_players": len(drill_players),
                    "route_players": len(route_players),
                    "overlap_wr": len(both),
                    "overlap_attempts": overlap_attempts.height,
                    "overlap_frames": int(overlap_attempts["frames"].sum())
                    if overlap_attempts.height
                    else 0,
                    "overlap_reg_plays": reg_plays,
                    "overlap_reg_plays_with_separation": sep_plays,
                    "wr_with_separation": int(with_sep["nfl_id"].n_unique())
                    if with_sep.height
                    else 0,
                    "separation_rate": (sep_plays / reg_plays) if reg_plays else 0.0,
                }
            )
    return pairs


def _control_pair(
    pairs: list[dict[str, Any]], best: dict[str, Any] | None
) -> dict[str, Any] | None:
    controls = [pair for pair in pairs if pair["family"] == "control"]
    if not controls:
        return None
    if best is not None:
        same_drill = [pair for pair in controls if pair["drill_name"] == best["drill_name"]]
        if same_drill:
            return same_drill[0]
    return max(controls, key=lambda pair: (int(pair["overlap_wr"]), str(pair["drill_name"])))


def _exposure(plays: pl.DataFrame) -> dict[str, Any]:
    regular = plays.filter(pl.col("season_type") == "REG")
    if regular.height == 0:
        return {
            "by_draft_year": [],
            "by_draft_year_and_season": [],
            "holdout_note": "No regular-season rows.",
        }
    per_player = regular.group_by(["draft_year", "nfl_id"]).agg(pl.len().alias("plays"))
    by_year = (
        per_player.group_by("draft_year")
        .agg(
            pl.col("nfl_id").n_unique().alias("players"),
            pl.col("plays").sum().alias("reg_plays"),
            pl.col("plays").median().alias("median_reg_plays_per_player"),
            pl.col("plays").min().alias("min_reg_plays"),
            pl.col("plays").max().alias("max_reg_plays"),
        )
        .sort("draft_year")
        .to_dicts()
    )
    by_season = (
        regular.group_by(["draft_year", "season"])
        .agg(pl.len().alias("reg_plays"), pl.col("nfl_id").n_unique().alias("players"))
        .sort(["draft_year", "season"])
        .to_dicts()
    )
    medians = [float(row["median_reg_plays_per_player"]) for row in by_year]
    note = "Draft-year regular-season exposure is in the same range."
    if medians and min(medians) < 0.5 * max(medians):
        note = (
            "Median regular-season plays differ by more than 2x across draft years. "
            "A 2023+2024 train / 2025 test split needs an exposure check "
            "before it is treated as fair."
        )
    return {
        "by_draft_year": [_clean(row) for row in by_year],
        "by_draft_year_and_season": [_clean(row) for row in by_season],
        "holdout_note": note,
    }


def _measurements(settings: Settings, receivers: pl.DataFrame) -> dict[str, Any]:
    path = settings.raw_dir / "combine_results.csv"
    if not path.is_file():
        return {"status": "missing"}
    schema = set(scan_raw_csv(path).collect_schema().names())
    columns = ["nfl_id", *[column for column in _MEASURES if column in schema]]
    results = collect_lf(verified_scan(path).select(columns))
    wr = results.filter(pl.col("nfl_id").is_in(receivers["nfl_id"].to_list()))
    coverage = {}
    for column in _MEASURES:
        if column not in wr.columns:
            continue
        coverage[column] = {
            "non_null": int(wr[column].is_not_null().sum()),
            "rows": wr.height,
        }
    return {"status": "present", "wr_rows": wr.height, "coverage": coverage}


def _position_mismatches(settings: Settings, players: pl.DataFrame) -> list[dict[str, Any]]:
    path = settings.raw_dir / "combine_results.csv"
    if not path.is_file() or "combine_position" not in set(
        scan_raw_csv(path).collect_schema().names()
    ):
        return []
    results = collect_lf(verified_scan(path).select(["nfl_id", "combine_position"]))
    joined = results.join(
        players.select(["nfl_id", "nfl_position", "draft_year"]),
        on="nfl_id",
        how="full",
    )
    if "nfl_id_right" in joined.columns:
        joined = joined.with_columns(
            pl.coalesce([pl.col("nfl_id"), pl.col("nfl_id_right")]).alias("nfl_id")
        ).drop("nfl_id_right")
    mismatches = joined.filter(
        (pl.col("combine_position") == "WR") & (pl.col("nfl_position").fill_null("") != "WR")
    )
    return [
        _clean(row)
        for row in mismatches.select(
            ["nfl_id", "nfl_position", "combine_position", "draft_year"]
        ).iter_rows(named=True)
    ]


def _career(settings: Settings, receivers: pl.DataFrame) -> dict[str, Any]:
    path = settings.raw_dir / "player_career_successes.csv"
    if not path.is_file():
        return {"status": "missing"}
    career = collect_lf(
        verified_scan(path).select(
            ["nfl_id", "career_offensive_snaps", "career_games_active", "career_games_started"]
        )
    )
    joined = career.join(receivers.select(["nfl_id", "draft_year"]), on="nfl_id", how="inner")
    table = (
        joined.group_by("draft_year")
        .agg(
            pl.len().alias("players"),
            pl.col("career_offensive_snaps").median().alias("median_offensive_snaps"),
            pl.col("career_games_active").median().alias("median_games_active"),
        )
        .sort("draft_year")
    )
    return {
        "status": "present",
        "by_draft_year": [_clean(row) for row in table.iter_rows(named=True)],
    }


def _recommendation(
    best: dict[str, Any] | None,
    control: dict[str, Any] | None,
    exposure: dict[str, Any],
    measurements: dict[str, Any],
    drills: pl.DataFrame,
    pairs: list[dict[str, Any]],
) -> dict[str, Any]:
    if best is None:
        text = (
            "No observed breaking route from IN, OUT, CROSS, POST, CORNER, and SLANT "
            "could be crossed with a Combine drill. Do not invent a mapping."
        )
        status = "no_go"
    else:
        status = str(best["status"])
        text = _decision_text(best) + _tie_note(pairs, best)
    median_attempts = None
    if drills.height and "median_attempts_per_player" in drills.columns:
        median_attempts = float(drills["median_attempts_per_player"].median())
    three_cone = (measurements.get("coverage") or {}).get("three_cone")
    shuttle = (measurements.get("coverage") or {}).get("short_shuttle")
    return {
        "status": status,
        "drill_name": None if best is None else best["drill_name"],
        "route": None if best is None else best["route"],
        "overlap_wr": None if best is None else best["overlap_wr"],
        "control_drill_name": None if control is None else control["drill_name"],
        "control_route": None if control is None else control["route"],
        "control_overlap_wr": None if control is None else control["overlap_wr"],
        "text": text,
        "median_attempts_across_drills": median_attempts,
        "holdout_note": exposure.get("holdout_note"),
        "three_cone_non_null": None if three_cone is None else three_cone["non_null"],
        "short_shuttle_non_null": None if shuttle is None else shuttle["non_null"],
    }


def _decision_text(pair: dict[str, Any]) -> str:
    rate = 100.0 * float(pair["separation_rate"])
    lead = (
        f"The highest-coverage breaking pair is {pair['drill_name']} × {pair['route']}: "
        f"{pair['overlap_wr']} distinct receivers have both the Combine drill and at least one "
        f"regular-season {pair['route']} route, covering {pair['overlap_reg_plays']} plays. "
        f"{pair['wr_with_separation']} of those receivers have a non-null "
        f"separation_at_pass_forward ({rate:.1f}% of the overlapping regular-season plays)."
    )
    if pair["status"] == "go":
        tail = (
            " This meets the pre-set gate of 40 overlapping receivers, 40 receivers with "
            "separation, and a 50% non-null rate, so a later player-held-out baseline is feasible. "
            "Sharing a route word does not prove the Combine drill has the same geometry. "
            "Movement transfer and separation are separate questions; movement is the lower-risk "
            "companion outcome even when separation is populated."
        )
    elif pair["status"] == "fallback_movement":
        tail = (
            " Receiver overlap clears 40, but separation coverage misses the gate. "
            "Do not start with a separation model. The next hypothesis is whether Combine "
            "braking and speed recovery on this drill predict NFL movement on this route."
        )
    else:
        tail = (
            " Overlap is below 40 receivers. That is too small for the pre-set prospect-level "
            "gate, so do not train a route-family model on this pair yet."
        )
    return lead + tail


def _tie_note(pairs: list[dict[str, Any]], best: dict[str, Any]) -> str:
    """Say when several drills share the winning counts.

    Alphabetical order is only a stable label. It is not evidence that one
    drill matches the route better than another.
    """
    tied = sorted(
        pair["drill_name"]
        for pair in pairs
        if pair.get("family") == "breaking"
        and pair.get("route") == best["route"]
        and pair.get("overlap_wr") == best["overlap_wr"]
        and pair.get("wr_with_separation") == best["wr_with_separation"]
        and pair.get("overlap_reg_plays_with_separation")
        == best["overlap_reg_plays_with_separation"]
    )
    if len(tied) <= 1:
        return ""
    names = ", ".join(tied)
    return (
        f" The same receiver and play counts also fit {names}. "
        f"{best['drill_name']} is named first because the drill name sorts first, "
        "not because its path has been matched to the route."
    )


def _blocked(missing: list[str]) -> dict[str, Any]:
    return {
        "generated_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "status": "blocked",
        "missing_files": missing,
        "recommendation": {
            "status": "blocked",
            "text": "The audit did not run because required CSVs are missing: "
            + ", ".join(missing)
            + ".",
            "drill_name": None,
            "route": None,
        },
        "pairs": [],
        "drills": [],
        "routes": [],
    }


def _write(settings: Settings, payload: dict[str, Any]) -> None:
    (settings.reports_dir / "wr_feasibility.json").write_text(
        json.dumps(payload, indent=2, default=_json_default),
        encoding="utf-8",
    )
    (settings.reports_dir / "wr_feasibility.md").write_text(
        render_feasibility(payload), encoding="utf-8"
    )
    (settings.docs_dir / "next_steps.md").write_text(render_next_steps(payload), encoding="utf-8")


def render_feasibility(payload: dict[str, Any]) -> str:
    """Markdown memo. Numbers come only from ``payload``."""
    lines = [
        "# Wide-receiver feasibility",
        "",
        "Generated by `python scripts/wr_audit.py`. Counts are recomputed from the local CSVs.",
        "",
        f"- Generated: {payload['generated_at']}",
        f"- Status: `{payload['status']}`",
        "",
    ]
    if payload["status"] == "blocked":
        lines.append(payload["recommendation"]["text"])
        lines.append("")
        return "\n".join(lines)
    lines.extend(
        [
            "## Cohort",
            "",
            f"Rule: `{payload['cohort_rule']}`.",
            "",
            f"- WR prospects: {payload['wr_count']}",
            f"- With at least one PLAYER Combine frame: {payload['wr_with_tracking']}",
            f"- With at least one player-play row: {payload['wr_with_any_play']}",
            f"- Draft years: {_inline_counts(payload['wr_by_draft_year'])}",
            "",
            "A player whose Combine group is WR and whose NFL position is not WR is excluded.",
            "",
        ]
    )
    if payload["position_mismatches"]:
        for row in payload["position_mismatches"]:
            lines.append(
                f"- nfl_id {row['nfl_id']}: combine_position {row['combine_position']}, "
                f"nfl_position {row['nfl_position']}, draft_year {row['draft_year']}"
            )
    else:
        lines.append("No Combine-WR / non-NFL-WR mismatches.")
    lines.extend(["", "## Conventional Combine tests", ""])
    measurements = payload["measurements"]
    if measurements.get("status") != "present":
        lines.append("`combine_results.csv` was not available.")
    else:
        lines.append(f"WR rows in combine results: {measurements['wr_rows']}.")
        lines.append("")
        for name, info in measurements["coverage"].items():
            lines.append(f"- `{name}`: {info['non_null']} / {info['rows']} non-null")
    lines.extend(["", "## Combine drills", ""])
    lines.append(
        "PLAYER frames only. Attempts are distinct `(nfl_id, drill_name, event_id, attempt)` rows."
    )
    lines.append("")
    lines.append(
        "| Drill | Players | Attempts | Frames | Median frames | "
        "Median seconds | Median attempts/player |"
    )
    lines.append("| --- | --- | --- | --- | --- | --- | --- |")
    for drill in payload["drills"]:
        lines.append(
            "| "
            + " | ".join(
                [
                    f"`{_cell(drill['drill_name'])}`",
                    str(drill["players"]),
                    str(drill["attempts"]),
                    str(drill["frames"]),
                    _num(drill.get("median_frames")),
                    _num(drill.get("median_duration_s")),
                    _num(drill.get("median_attempts_per_player")),
                ]
            )
            + " |"
        )
    lines.extend(["", "## NFL routes", ""])
    lines.append(
        "Families are assigned only when the label is one of "
        "`IN`, `OUT`, `CROSS`, `POST`, `CORNER`, `SLANT`, or the control `GO`. "
        "Nothing else is renamed."
    )
    lines.append("")
    lines.append(
        "| Route | Family | Plays | Players | REG plays | REG players | REG plays with separation |"
    )
    lines.append("| --- | --- | --- | --- | --- | --- | --- |")
    for route in payload["routes"]:
        lines.append(
            "| "
            + " | ".join(
                [
                    f"`{_cell(route['route'])}`",
                    str(route["family"]),
                    str(route["plays"]),
                    str(route["players"]),
                    str(route["reg_plays"]),
                    str(route["reg_players"]),
                    str(route["reg_plays_with_separation"]),
                ]
            )
            + " |"
        )
    lines.extend(
        [
            "",
            "Unmapped route labels: "
            + (", ".join(f"`{route}`" for route in payload["unmapped_routes"]) or "none")
            + ".",
            "",
            "## Exposure",
            "",
            payload["exposure"]["holdout_note"],
            "",
        ]
    )
    for row in payload["exposure"]["by_draft_year"]:
        lines.append(
            f"- Draft {row['draft_year']}: {row['players']} WR, "
            f"{row['reg_plays']} regular-season plays, "
            f"median {row['median_reg_plays_per_player']} per player "
            f"(min {row['min_reg_plays']}, max {row['max_reg_plays']})."
        )
    career = payload["career_exposure"]
    lines.extend(["", "Career snaps are exposure, not the outcome.", ""])
    if career.get("status") != "present":
        lines.append("Career file missing.")
    else:
        for row in career["by_draft_year"]:
            lines.append(
                f"- Draft {row['draft_year']}: median offensive snaps "
                f"{row['median_offensive_snaps']}, "
                f"median games active {row['median_games_active']}."
            )
    lines.extend(
        [
            "",
            "## Feasibility matrix",
            "",
            "Each row is a Combine drill crossed with a route family. "
            f"A pair is `go` only at ≥{MIN_OVERLAP_WR} overlapping receivers, "
            f"≥{MIN_WR_WITH_SEPARATION} receivers with non-null separation, "
            f"and a non-null rate ≥{MIN_SEPARATION_RATE:.0%} on regular-season plays.",
            "",
            "| Drill | Route | Family | Overlap WR | REG plays | "
            "Plays with separation | WR with separation | Rate | Status |",
            "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
        ]
    )
    for pair in payload["pairs"]:
        lines.append(
            "| "
            + " | ".join(
                [
                    f"`{_cell(pair['drill_name'])}`",
                    f"`{pair['route']}`",
                    pair["family"],
                    str(pair["overlap_wr"]),
                    str(pair["overlap_reg_plays"]),
                    str(pair["overlap_reg_plays_with_separation"]),
                    str(pair["wr_with_separation"]),
                    f"{100 * pair['separation_rate']:.1f}%",
                    pair["status"],
                ]
            )
            + " |"
        )
    lines.extend(["", "## Decision", "", payload["recommendation"]["text"], ""])
    if payload["drill_alias_suggestions"]:
        lines.append("Similar drill names were not merged:")
        lines.append("")
        for suggestion in payload["drill_alias_suggestions"]:
            names = ", ".join(f"`{name}`" for name in suggestion["observed_names"])
            lines.append(f"- {names}")
        lines.append("")
    lines.extend(
        [
            "## Limits",
            "",
            "- Most drills have one recorded attempt per receiver, "
            "so within-player reliability is thin.",
            "- Penalty rows were counted, not removed. See the penalty value counts in the JSON.",
            "- Separation was not recomputed from tracking, and defender presence was not assumed.",
            "- Coordinates were not flipped to a common direction.",
            "- No model was fit.",
            "",
        ]
    )
    return "\n".join(lines).rstrip() + "\n"


def render_next_steps(payload: dict[str, Any]) -> str:
    """One next hypothesis, taken from the audit payload."""
    lines = [
        "# Next steps",
        "",
        "This note follows the feasibility audit. "
        "It does not add a result the audit did not compute.",
        "",
    ]
    if payload["status"] == "blocked":
        lines.extend(
            [
                payload["recommendation"]["text"],
                "",
                "Place the missing CSVs in `data/raw/` and run `python scripts/wr_audit.py` again.",
                "",
            ]
        )
        return "\n".join(lines)
    rec = payload["recommendation"]
    lines.extend(["## First hypothesis to pre-register", "", rec["text"], ""])
    if rec.get("control_route"):
        lines.append(
            f"Vertical control to report beside it: `{rec['control_drill_name']}` × "
            f"`{rec['control_route']}` ({rec['control_overlap_wr']} overlapping receivers)."
        )
        lines.append("")
    if rec.get("median_attempts_across_drills") is not None:
        lines.append(
            "The median across drills of each drill's median attempts per player is "
            f"{rec['median_attempts_across_drills']}. "
            "Repeatability has to be estimated with that in mind, "
            "not assumed from a multi-rep test."
        )
        lines.append("")
    if rec.get("three_cone_non_null") is not None:
        lines.append(
            f"Three-cone is non-null for {rec['three_cone_non_null']} WR prospects "
            f"and short shuttle for {rec['short_shuttle_non_null']}. "
            "A conventional baseline that requires both agility "
            "tests will shrink the sample. The forty and ten-yard split cover more of the cohort."
        )
        lines.append("")
    if rec.get("holdout_note"):
        lines.append(rec["holdout_note"])
        lines.append("")
    lines.extend(
        [
            "## What the next phase should do",
            "",
            "1. Keep the player as the split unit. Do not split frames or plays at random.",
            "2. On the pair above, segment approach, brake, and exit "
            "on the Combine attempt and on the matched NFL plays.",
            "3. Compare derived x/y speed with published `s`, and path length "
            "with published `dis`, before trusting either.",
            "4. Fit only the simple baselines from `docs/research_plan.md`: "
            "cohort mean, conventional Combine tests, then a small movement model.",
            "5. Leave trajectory embeddings and neural nets until those baselines "
            "have a held-out result, including a null.",
            "",
            "## Open questions",
            "",
            "- Are x and y in yards, and do Combine drills share an origin a model can align?",
            "- Does published `dir` match the heading derived from x/y?",
            "- Which NFL frames mark the throw, and is separation defined "
            "the same way on targets and non-targets?",
            "- Should penalty-nullified plays leave the outcome sample?",
            "- Can a 2025 holdout be exposure-matched to 2023 and 2024, "
            "or should grouped cross-validation be the primary split?",
            "- Which drill-name pairs are true aliases rather than different drills?",
            "",
        ]
    )
    return "\n".join(lines).rstrip() + "\n"


def _pairs(frame: pl.DataFrame, column: str) -> dict[str, int]:
    if frame.height == 0 or column not in frame.columns:
        return {}
    table = frame.group_by(column).len().sort(column)
    return {str(_json_default(value)): int(count) for value, count in table.iter_rows()}


def _clean(row: dict[str, Any]) -> dict[str, Any]:
    return {key: _json_default(value) for key, value in row.items()}


def _json_default(value: Any) -> Any:
    if value is None:
        return None
    if hasattr(value, "item"):
        try:
            return _json_default(value.item())
        except (ValueError, AttributeError):
            return str(value)
    if isinstance(value, float):
        return round(value, 4)
    if isinstance(value, (str, int, bool)):
        return value
    return str(value)


def _inline_counts(counts: dict[str, int]) -> str:
    if not counts:
        return "none"
    return ", ".join(f"{key}: {value}" for key, value in counts.items())


def _num(value: Any) -> str:
    if value is None:
        return "n/a"
    return str(_json_default(value))


def _cell(value: object) -> str:
    return str(value).replace("|", "/").replace("\n", " ")
