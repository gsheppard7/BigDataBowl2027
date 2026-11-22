"""Observed schema profile, data dictionary, and join audit.

Generated docs describe columns that were read from local files. They do not
copy names, birth dates, play text, or coordinates.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Any

import polars as pl

from routedna import __version__
from routedna.config import (
    LARGE_FILE_BYTES,
    QUICK_TRACKING_ROWS,
    Settings,
    column_defaults,
    load_mappings,
)
from routedna.data.discover import (
    compare_headers,
    inventory_files,
    read_header,
    suggest_drill_aliases,
)
from routedna.data.load import (
    cast_keys,
    collect_lf,
    frame_from_pyarrow,
    open_csv,
    reconcile_embedded_breaks,
    scan_raw_csv,
    tracking_season,
)
from routedna.data.validate import coverage, key_uniqueness, select_grain

MAX_VOCAB = 80
_CADENCE_ATTEMPTS = 25


def run_profile(settings: Settings, *, mode: str = "full", log: Any = print) -> dict[str, Any]:
    """Profile every expected CSV and write the dictionary, quality notes, and JSON."""
    if mode not in {"quick", "full"}:
        raise ValueError("mode must be 'quick' or 'full'")
    mappings = load_mappings(settings)
    for path in (settings.metadata_dir, settings.reports_dir, settings.docs_dir):
        path.mkdir(parents=True, exist_ok=True)

    log(f"RouteDNA profile ({mode})")
    files_spec = mappings.get("files") or {}
    inventory = inventory_files(settings.raw_dir)
    warnings: list[dict[str, Any]] = []
    file_profiles: list[dict[str, Any]] = []
    parsers: dict[str, str] = {}

    for item in inventory:
        if not item.present:
            warnings.append(
                {
                    "level": "warning",
                    "code": "missing_file",
                    "file": item.name,
                    "message": f"{item.name} is not in the raw directory.",
                }
            )
            file_profiles.append(
                {
                    "name": item.name,
                    "present": False,
                    "size_bytes": None,
                    "path": settings.display_path(item.path),
                }
            )
            log(f"  missing {item.name}")
            continue
        log(f"  profiling {item.name}")
        try:
            profile = _profile_file(
                item.path,
                item.name,
                files_spec.get(item.name) or {},
                mode=mode,
                size_bytes=item.size_bytes or 0,
            )
        except Exception as exc:
            profile = {
                "name": item.name,
                "present": True,
                "size_bytes": item.size_bytes,
                "error": f"{type(exc).__name__}: {exc}",
                "stat_scope": "failed",
            }
            warnings.append(
                {
                    "level": "warning",
                    "code": "profile_failed",
                    "file": item.name,
                    "message": profile["error"],
                }
            )
            log(f"    failed: {profile['error']}")
        parsers[item.name] = str(profile.get("parser") or "polars")
        file_profiles.append(profile)
        _collect_file_warnings(profile, warnings)

    log("  checking joins")
    joins = _evaluate_joins(
        settings,
        mappings.get("joins") or [],
        inventory={item.name: item for item in inventory},
        parsers=parsers,
        mode=mode,
        log=log,
    )
    for join in joins:
        if join["status"] != "VERIFIED":
            warnings.append(
                {
                    "level": "warning",
                    "code": "join_unverified",
                    "join": join["name"],
                    "message": join.get("reason") or "Join did not run.",
                }
            )
        elif join.get("one_to_one_ok") is False:
            warnings.append(
                {
                    "level": "warning",
                    "code": "join_not_one_to_one",
                    "join": join["name"],
                    "message": (
                        f"{join['name']} was expected to be one-to-one and is not. "
                        f"Unmatched left={join['unmatched_left']}, right={join['unmatched_right']}."
                    ),
                }
            )

    drill_names = _drill_names(file_profiles)
    alias_suggestions = suggest_drill_aliases(drill_names)
    for suggestion in alias_suggestions:
        names = ", ".join(suggestion["observed_names"])  # type: ignore[arg-type]
        warnings.append(
            {
                "level": "warning",
                "code": "drill_alias_unverified",
                "message": f"Possible drill-name alias, not applied: {names}.",
            }
        )

    log("  summarizing wide receivers")
    try:
        wr_summary = _wr_summary(
            settings, inventory={item.name: item for item in inventory}, log=log
        )
    except Exception as exc:
        wr_summary = {"status": "failed", "reason": f"{type(exc).__name__}: {exc}"}
        warnings.append(
            {
                "level": "warning",
                "code": "wr_summary_failed",
                "message": wr_summary["reason"],
            }
        )
    for mismatch in wr_summary.get("position_mismatches") or []:
        warnings.append(
            {
                "level": "warning",
                "code": "position_label_mismatch",
                "message": (
                    f"nfl_id {mismatch['nfl_id']} is combine_position "
                    f"{mismatch['combine_position']} and nfl_position {mismatch['nfl_position']}."
                ),
            }
        )

    payload: dict[str, Any] = {
        "generated_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "routedna_version": __version__,
        "mode": mode,
        "data_dir": settings.display_path(settings.data_dir),
        "files": file_profiles,
        "joins": joins,
        "warnings": warnings,
        "drill_alias_suggestions": alias_suggestions,
        "wr_summary": wr_summary,
        "notes": [
            "Column names and statistics were read from local files.",
            "Units marked inferred were not confirmed against an official data page in this run.",
            "No player names, birth dates, play descriptions, or coordinates are included.",
            "Drill-name suggestions were not written to config/drill_aliases.yaml.",
        ],
    }
    _write_outputs(settings, payload)
    log(f"  wrote {settings.display_path(settings.docs_dir / 'data_dictionary.md')}")
    return payload


def _profile_file(
    path: Any,
    name: str,
    spec: dict[str, Any],
    *,
    mode: str,
    size_bytes: int,
) -> dict[str, Any]:
    from pathlib import Path

    path = Path(path)
    truncated_rows = (
        QUICK_TRACKING_ROWS if mode == "quick" and name.startswith("game_tracking_") else None
    )
    header = read_header(path)
    mapped = spec.get("columns") or {}
    expected = list(mapped)
    missing, unexpected = compare_headers(header, expected)
    specs = {column: column_defaults(mapped.get(column)) for column in header}
    for column in unexpected:
        specs[column] = column_defaults(None)
        specs[column]["description"] = (
            "Present in the file and not listed in config/column_mappings.yaml."
        )
        specs[column]["provenance"] = "unverified"

    frame, parse_report = open_csv(path, n_rows=truncated_rows)
    large = size_bytes >= LARGE_FILE_BYTES
    truncated = truncated_rows is not None
    columns, rows = _column_statistics(
        frame,
        header,
        specs,
        large=large,
        truncated=truncated,
    )
    frame, parse_report = reconcile_embedded_breaks(path, frame, parse_report, rows)
    if parse_report.get("parser") == "pyarrow":
        columns, rows = _column_statistics(
            frame,
            header,
            specs,
            large=large,
            truncated=truncated,
        )
    _fill_sampled_uniques(
        path, columns, specs, truncated=truncated, parser=str(parse_report["parser"])
    )
    scope = "sampled" if truncated else "exact"
    for column in columns:
        if column["n_unique_scope"] == "pending":
            column["n_unique_scope"] = "skipped"
        column["stat_scope"] = scope if column["n_unique_scope"] != "sampled" else scope
        _add_quality_flags(column, unexpected=column["name"] in unexpected)

    vocabulary_error = None
    try:
        vocabulary = _vocabularies(frame, columns, specs, scope=scope)
    except Exception as exc:
        vocabulary = {}
        vocabulary_error = f"{type(exc).__name__}: {exc}"
    try:
        grains = _grains(frame, spec.get("grain_candidates") or [], truncated=truncated)
        selected = select_grain(grains)
    except Exception as exc:
        grains = [
            {
                "name": "failed",
                "keys": [],
                "status": "UNVERIFIED",
                "reason": f"{type(exc).__name__}: {exc}",
                "unique": None,
            }
        ]
        selected = grains[0]
    try:
        cadence = _cadence(path, frame, header, name=name)
    except Exception as exc:
        cadence = {"status": "not_measured", "reason": f"{type(exc).__name__}: {exc}"}
    players_per_play = None
    if mode == "full" and not truncated and {"game_id", "play_id", "nfl_id"} <= set(header):
        if name.startswith("game_tracking_"):
            try:
                players_per_play = _players_per_play(frame)
            except Exception as exc:
                players_per_play = {"error": f"{type(exc).__name__}: {exc}"}

    return {
        "name": name,
        "present": True,
        "size_bytes": size_bytes,
        "rows": rows,
        "stat_scope": scope,
        "sample_rows": truncated_rows,
        "parser": parse_report.get("parser"),
        "newline_count": parse_report.get("newline_count"),
        "embedded_breaks": bool(parse_report.get("embedded_breaks")),
        "csv_module_rows": parse_report.get("csv_module_rows"),
        "tracking_season": tracking_season(name),
        "missing_mapped_columns": missing,
        "unexpected_columns": unexpected,
        "columns": columns,
        "vocabulary": vocabulary,
        "vocabulary_error": vocabulary_error,
        "grains": grains,
        "selected_grain": selected,
        "cadence": cadence,
        "players_per_play": players_per_play,
        "error": None,
    }


def _unique_plan(spec: dict[str, Any], *, large: bool, truncated: bool) -> str:
    if spec["cardinality"] == "skip":
        return "skip"
    if truncated:
        return "sample"
    if spec["cardinality"] == "exact" or not large:
        return "exact"
    return "sample"


def _column_statistics(
    frame: pl.LazyFrame,
    header: list[str],
    specs: dict[str, dict[str, Any]],
    *,
    large: bool,
    truncated: bool,
) -> tuple[list[dict[str, Any]], int]:
    schema = frame.collect_schema()
    expressions: list[pl.Expr] = [pl.len().alias("n_rows")]
    plan: list[tuple[str, str, str]] = []
    for index, name in enumerate(header):
        if name not in schema:
            continue
        alias = f"c{index}"
        unique_plan = _unique_plan(specs[name], large=large, truncated=truncated)
        plan.append((name, alias, unique_plan))
        expressions.append(pl.col(name).null_count().alias(f"null_{alias}"))
        if unique_plan == "exact" or (truncated and unique_plan == "sample"):
            expressions.append(pl.col(name).n_unique().alias(f"nu_{alias}"))
        if specs[name]["range"] and schema[name].is_numeric():
            expressions.append(pl.col(name).min().alias(f"min_{alias}"))
            expressions.append(pl.col(name).max().alias(f"max_{alias}"))
    stats = collect_lf(frame.select(expressions)).row(0, named=True)
    rows = int(stats["n_rows"])
    columns: list[dict[str, Any]] = []
    seen = {name for name, _, _ in plan}
    for name, alias, unique_plan in plan:
        null_count = int(stats[f"null_{alias}"])
        n_unique = stats.get(f"nu_{alias}")
        if unique_plan == "skip":
            unique_scope = "skipped"
            n_unique_value = None
        elif n_unique is None:
            unique_scope = "pending"
            n_unique_value = None
        else:
            unique_scope = "sampled" if truncated else "exact"
            n_unique_value = int(n_unique)
        record = _blank_column(name, specs[name], rows, null_count)
        record["dtype"] = str(schema[name])
        record["n_unique"] = n_unique_value
        record["n_unique_scope"] = unique_scope
        record["min"] = _number(stats.get(f"min_{alias}"))
        record["max"] = _number(stats.get(f"max_{alias}"))
        columns.append(record)
    for name in header:
        if name not in seen:
            record = _blank_column(name, specs[name], rows, None)
            record["dtype"] = "unavailable"
            record["n_unique_scope"] = "skipped"
            record["quality_flags"] = ["column_missing_from_parsed_schema"]
            columns.append(record)
    return columns, rows


def _fill_sampled_uniques(
    path: Any,
    columns: list[dict[str, Any]],
    specs: dict[str, dict[str, Any]],
    *,
    truncated: bool,
    parser: str,
) -> None:
    pending = [column for column in columns if column["n_unique_scope"] == "pending"]
    if not pending or truncated:
        return
    if parser == "pyarrow":
        frame = frame_from_pyarrow(path)
    else:
        frame = scan_raw_csv(path, n_rows=QUICK_TRACKING_ROWS)
    expressions = [pl.len().alias("n_rows")]
    for index, column in enumerate(pending):
        expressions.append(pl.col(column["name"]).n_unique().alias(f"nu_{index}"))
    stats = collect_lf(frame.select(expressions)).row(0, named=True)
    for index, column in enumerate(pending):
        column["n_unique"] = int(stats[f"nu_{index}"])
        column["n_unique_scope"] = "sampled"
        column["n_unique_sample_rows"] = int(stats["n_rows"])
        specs.setdefault(column["name"], column_defaults(None))


def _blank_column(
    name: str,
    spec: dict[str, Any],
    rows: int,
    null_count: int | None,
) -> dict[str, Any]:
    null_pct = None if null_count is None or rows == 0 else round(100.0 * null_count / rows, 4)
    return {
        "name": name,
        "dtype": None,
        "rows": rows,
        "null_count": null_count,
        "null_pct": null_pct,
        "n_unique": None,
        "n_unique_scope": "skipped",
        "min": None,
        "max": None,
        "role": spec["role"],
        "units": spec["units"],
        "unit_confidence": spec["unit_confidence"],
        "description": spec["description"],
        "provenance": spec["provenance"],
        "format": spec["format"],
        "quality_note": spec["quality_note"],
        "quality_flags": [],
        "vocabulary": spec["vocabulary"],
        "suppress_values": spec["suppress_values"],
    }


def _add_quality_flags(column: dict[str, Any], *, unexpected: bool) -> None:
    flags: list[str] = list(column["quality_flags"])
    null_pct = column["null_pct"]
    if isinstance(null_pct, float) and null_pct > 50:
        flags.append("majority_null")
    elif isinstance(null_pct, float) and null_pct > 20:
        flags.append("elevated_nulls")
    if unexpected:
        flags.append("unexpected_header")
    if column["quality_note"]:
        flags.append(str(column["quality_note"]))
    if column["n_unique_scope"] == "sampled":
        flags.append("n_unique_sampled")
    column["quality_flags"] = flags


def _vocabularies(
    frame: pl.LazyFrame,
    columns: list[dict[str, Any]],
    specs: dict[str, dict[str, Any]],
    *,
    scope: str,
) -> dict[str, Any]:
    output: dict[str, Any] = {}
    wanted: list[str] = []
    for column in columns:
        spec = specs[column["name"]]
        if not spec["vocabulary"] or spec["suppress_values"]:
            continue
        n_unique = column["n_unique"]
        value_scope = "sampled" if scope == "sampled" else column["n_unique_scope"]
        if n_unique is None:
            output[column["name"]] = {
                "scope": column["n_unique_scope"],
                "values": [],
                "note": "not counted",
            }
            continue
        if n_unique > MAX_VOCAB:
            output[column["name"]] = {
                "scope": value_scope,
                "values": [],
                "note": f"cardinality {n_unique} exceeds {MAX_VOCAB}; values not listed",
            }
            continue
        wanted.append(column["name"])
        output[column["name"]] = {"scope": value_scope, "values": [], "note": ""}
    if not wanted:
        return output
    # One projection for every safe vocabulary, instead of one scan per column.
    slim = collect_lf(frame.select(wanted))
    for name in wanted:
        table = (
            slim.group_by(name)
            .agg(pl.len().alias("count"))
            .sort(["count", name], descending=[True, False], nulls_last=True)
        )
        output[name]["values"] = [
            {"value": _plain(value), "count": int(count)} for value, count in table.iter_rows()
        ]
    return output


def _grains(
    frame: pl.LazyFrame, candidates: list[dict[str, Any]], *, truncated: bool
) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    if not candidates:
        return [
            {
                "name": "unspecified",
                "keys": [],
                "status": "UNVERIFIED",
                "reason": "No grain candidate is listed for this file.",
                "unique": None,
            }
        ]
    for candidate in candidates:
        keys = list(candidate.get("keys") or [])
        name = str(candidate.get("name") or "+".join(keys))
        if truncated:
            results.append(
                {
                    "name": name,
                    "keys": keys,
                    "status": "UNVERIFIED",
                    "reason": "Quick mode samples game tracking, so uniqueness was not tested.",
                    "unique": None,
                    "rows": None,
                    "unique_keys": None,
                    "extra_rows": None,
                }
            )
            continue
        checked = key_uniqueness(frame, keys)
        checked["name"] = name
        results.append(checked)
    return results


def _cadence(path: Any, frame: pl.LazyFrame, header: list[str], *, name: str) -> dict[str, Any]:
    if "time" not in header or "x" not in header:
        return {"status": "not_applicable", "reason": "No tracking time and x columns."}
    from pathlib import Path

    if name.startswith("game_tracking_"):
        source = scan_raw_csv(Path(path), n_rows=QUICK_TRACKING_ROWS)
        note = f"Spot check on the first {QUICK_TRACKING_ROWS:,} records, not the whole file."
        group = ["game_id", "play_id", "nfl_id"]
    else:
        source = frame
        note = (
            f"Spot check on up to {_CADENCE_ATTEMPTS} attempts. This is not a census of every gap."
        )
        group = ["nfl_id", "drill_name", "attempt", "event_id"]
    schema = set(source.collect_schema().names())
    group = [column for column in group if column in schema]
    if "time" not in schema or len(group) < 2:
        return {"status": "not_measured", "reason": "Grouping columns are missing."}
    work = source
    if "entity_type" in schema:
        work = work.filter(pl.col("entity_type") == "PLAYER")
    grouped = (
        work.group_by(group)
        .agg(pl.col("time").sort().alias("times"), pl.len().alias("n"))
        .filter(pl.col("n") >= 5)
        .head(_CADENCE_ATTEMPTS)
    )
    sample = collect_lf(grouped)
    intervals: list[float] = []
    failures = 0
    for times in sample["times"].to_list():
        parsed = [_parse_time(value) for value in times]
        for earlier, later in zip(parsed, parsed[1:], strict=False):
            if earlier is None or later is None:
                failures += 1
                continue
            intervals.append((later - earlier).total_seconds())
    if not intervals:
        return {"status": "not_measured", "reason": "No parseable time steps.", "note": note}
    nearest = sum(abs(step - 0.1) <= 0.02 for step in intervals)
    zeros = sum(step == 0 for step in intervals)
    ordered = sorted(intervals)
    mid = ordered[len(ordered) // 2]
    return {
        "status": "sampled",
        "note": note,
        "n_attempts": sample.height,
        "n_intervals": len(intervals),
        "parse_failures": failures,
        "median_dt_s": mid,
        "min_dt_s": ordered[0],
        "max_dt_s": ordered[-1],
        "share_near_0_1s": nearest / len(intervals),
        "share_zero_dt": zeros / len(intervals),
    }


def _players_per_play(frame: pl.LazyFrame) -> dict[str, Any]:
    summary = collect_lf(
        frame.group_by(["game_id", "play_id"])
        .agg(pl.col("nfl_id").n_unique().alias("n_players"))
        .select(
            pl.len().alias("n_plays"),
            pl.col("n_players").median().alias("median_players"),
            pl.col("n_players").mean().alias("mean_players"),
            pl.col("n_players").min().alias("min_players"),
            pl.col("n_players").max().alias("max_players"),
            (pl.col("n_players") == 1).mean().alias("share_single_player"),
        )
    ).row(0, named=True)
    cleaned: dict[str, Any] = {}
    for key, value in summary.items():
        plain = _plain(value)
        cleaned[key] = round(plain, 4) if isinstance(plain, float) else plain
    return cleaned


def _evaluate_joins(
    settings: Settings,
    joins: list[dict[str, Any]],
    *,
    inventory: dict[str, Any],
    parsers: dict[str, str],
    mode: str,
    log: Any,
) -> list[dict[str, Any]]:
    results = []
    for spec in joins:
        name = str(spec["name"])
        left_name = str(spec["left"])
        right_name = str(spec["right"])
        keys = list(spec["keys"])
        if mode == "quick" and right_name.startswith("game_tracking_"):
            results.append(_unverified_join(spec, "Quick mode does not join game tracking."))
            continue
        left_item = inventory.get(left_name)
        right_item = inventory.get(right_name)
        if (
            left_item is None
            or not left_item.present
            or right_item is None
            or not right_item.present
        ):
            results.append(_unverified_join(spec, "One or both files are missing."))
            continue
        log(f"    {name}")
        try:
            left = _key_table(
                left_item.path, keys, parsers.get(left_name, "polars"), spec.get("left_filter")
            )
            right = _key_table(
                right_item.path,
                keys,
                parsers.get(right_name, "polars"),
                spec.get("right_filter"),
            )
        except Exception as exc:
            results.append(_unverified_join(spec, f"{type(exc).__name__}: {exc}"))
            continue
        if left.get("missing") or right.get("missing"):
            missing = list(left.get("missing") or []) + list(right.get("missing") or [])
            results.append(_unverified_join(spec, "Missing columns: " + ", ".join(missing)))
            continue
        matched = coverage(left["keys"], right["keys"], keys)
        one_to_one_ok = None
        if spec.get("relationship") == "one_to_one":
            one_to_one_ok = (
                left["null_key_rows"] == 0
                and right["null_key_rows"] == 0
                and left["rows"] == matched["left_keys"]
                and right["rows"] == matched["right_keys"]
                and matched["unmatched_left"] == 0
                and matched["unmatched_right"] == 0
            )
        season_coverage = _same_season_coverage(
            settings, right_name, left["keys"], right["keys"], keys
        )
        results.append(
            {
                "name": name,
                "left": left_name,
                "right": right_name,
                "keys": keys,
                "relationship": spec.get("relationship"),
                "note": spec.get("note") or "",
                "status": "VERIFIED",
                "reason": "",
                "left_rows": left["rows"],
                "right_rows": right["rows"],
                "left_null_key_rows": left["null_key_rows"],
                "right_null_key_rows": right["null_key_rows"],
                "rows_per_right_key": _rate(right["rows"], matched["right_keys"]),
                "one_to_one_ok": one_to_one_ok,
                **matched,
                **season_coverage,
            }
        )
    return results


def _same_season_coverage(
    settings: Settings,
    right_name: str,
    left_keys: pl.DataFrame,
    right_keys: pl.DataFrame,
    keys: list[str],
) -> dict[str, Any]:
    """Match rate inside one tracking season.

    Comparing every player-play row with one season file counts other seasons
    as misses. This restricts the left side to games from that season.
    """
    season = tracking_season(right_name)
    games_path = settings.raw_dir / "games.csv"
    if season is None or "game_id" not in keys or not games_path.is_file():
        return {}
    games = cast_keys(
        collect_lf(scan_raw_csv(games_path).filter(pl.col("season") == season).select("game_id")),
        ["game_id"],
    )
    if isinstance(games, pl.LazyFrame):
        games = collect_lf(games)
    season_left = left_keys.join(games, on="game_id", how="inner")
    stats = coverage(season_left, right_keys, keys)
    return {
        "season": season,
        "season_left_keys": stats["left_keys"],
        "season_matched_keys": stats["matched_keys"],
        "season_unmatched_left": stats["unmatched_left"],
        "season_unmatched_right": stats["unmatched_right"],
        "season_left_match_rate": stats["left_match_rate"],
    }


def _key_table(
    path: Any, keys: list[str], parser: str, filt: dict[str, Any] | None
) -> dict[str, Any]:
    frame = frame_from_pyarrow(path) if parser == "pyarrow" else scan_raw_csv(path)
    schema = set(frame.collect_schema().names())
    needed = list(keys)
    if filt is not None:
        needed.append(str(filt["column"]))
    missing = [column for column in needed if column not in schema]
    if missing:
        return {"missing": missing}
    selected = frame.select(needed)
    if filt is not None:
        selected = selected.filter(pl.col(str(filt["column"])) == filt["equals"])
    selected = cast_keys(selected, keys)
    null_key = pl.any_horizontal([pl.col(key).is_null() for key in keys])
    counts = collect_lf(
        selected.select(pl.len().alias("rows"), null_key.sum().alias("null_key_rows"))
    ).row(0, named=True)
    keys_frame = collect_lf(selected.filter(~null_key).select(keys).unique())
    return {
        "missing": [],
        "rows": int(counts["rows"]),
        "null_key_rows": int(counts["null_key_rows"] or 0),
        "keys": keys_frame,
    }


def _unverified_join(spec: dict[str, Any], reason: str) -> dict[str, Any]:
    return {
        "name": spec["name"],
        "left": spec["left"],
        "right": spec["right"],
        "keys": list(spec["keys"]),
        "relationship": spec.get("relationship"),
        "note": spec.get("note") or "",
        "status": "UNVERIFIED",
        "reason": reason,
        "one_to_one_ok": None,
    }


def _wr_summary(settings: Settings, *, inventory: dict[str, Any], log: Any) -> dict[str, Any]:
    """Compact receiver counts for the audit JSON. The feasibility memo is separate."""
    summary: dict[str, Any] = {"status": "partial"}
    players_item = inventory.get("players.csv")
    if players_item is None or not players_item.present:
        summary["status"] = "unavailable"
        summary["reason"] = "players.csv is missing, so the WR cohort is unknown."
        return summary
    players = collect_lf(
        scan_raw_csv(players_item.path).select(["nfl_id", "nfl_position", "draft_year"])
    )
    receivers = players.filter(pl.col("nfl_position") == "WR")
    summary["wr_count"] = receivers.height
    summary["wr_by_draft_year"] = _count_pairs(receivers, "draft_year")
    wr_ids = receivers["nfl_id"].to_list()

    results_item = inventory.get("combine_results.csv")
    if results_item is not None and results_item.present:
        results = collect_lf(
            scan_raw_csv(results_item.path).select(
                "nfl_id",
                "combine_position",
                "forty",
                "ten_yd_split",
                "three_cone",
                "short_shuttle",
                "vertical",
                "broad_jump",
                "bench_reps",
            )
        )
        player_keys = players.select(
            "nfl_id", "nfl_position", pl.col("draft_year").alias("player_draft_year")
        )
        joined = _coalesce_key(results.join(player_keys, on="nfl_id", how="full"), "nfl_id")
        mismatches = joined.filter(
            (pl.col("combine_position") == "WR") & (pl.col("nfl_position").fill_null("") != "WR")
        )
        summary["position_mismatches"] = [
            {
                "nfl_id": _plain(row["nfl_id"]),
                "combine_position": _plain(row["combine_position"]),
                "nfl_position": _plain(row["nfl_position"]),
                "draft_year": _plain(row["player_draft_year"]),
            }
            for row in mismatches.iter_rows(named=True)
        ]
        wr_results = results.filter(pl.col("nfl_id").is_in(wr_ids))
        summary["wr_in_combine_results"] = wr_results.height
        measures = {}
        for column in (
            "forty",
            "ten_yd_split",
            "three_cone",
            "short_shuttle",
            "vertical",
            "broad_jump",
            "bench_reps",
        ):
            if column in wr_results.columns:
                measures[column] = {
                    "non_null": int(wr_results[column].is_not_null().sum()),
                    "rows": wr_results.height,
                }
        summary["wr_measurement_coverage"] = measures
    else:
        summary["position_mismatches"] = []
        summary["wr_in_combine_results"] = None

    tracking_item = inventory.get("combine_tracking.csv")
    if tracking_item is not None and tracking_item.present:
        tracked = collect_lf(
            scan_raw_csv(tracking_item.path)
            .filter(pl.col("entity_type") == "PLAYER")
            .filter(pl.col("nfl_id").is_in(wr_ids))
            .select(pl.col("nfl_id").n_unique().alias("players"), pl.len().alias("frames"))
        ).row(0, named=True)
        summary["wr_with_player_tracking"] = int(tracked["players"])
        summary["wr_player_tracking_frames"] = int(tracked["frames"])
    else:
        summary["wr_with_player_tracking"] = None

    plays_item = inventory.get("player_play.csv")
    if plays_item is not None and plays_item.present:
        play_counts = collect_lf(
            scan_raw_csv(plays_item.path)
            .filter(pl.col("nfl_id").is_in(wr_ids))
            .select(
                pl.col("nfl_id").n_unique().alias("players"),
                pl.len().alias("rows"),
                pl.col("route_ran").is_not_null().sum().alias("routes"),
            )
        ).row(0, named=True)
        summary["wr_with_player_play"] = int(play_counts["players"])
        summary["wr_player_play_rows"] = int(play_counts["rows"])
        summary["wr_rows_with_route"] = int(play_counts["routes"])
    else:
        summary["wr_with_player_play"] = None
    log(
        "    WR players="
        f"{summary['wr_count']} tracked={summary.get('wr_with_player_tracking')} "
        f"with plays={summary.get('wr_with_player_play')}"
    )
    return summary


def _coalesce_key(frame: pl.DataFrame, key: str) -> pl.DataFrame:
    """Keep one id column when a full join retains both sides."""
    right = f"{key}_right"
    if right not in frame.columns:
        return frame
    return frame.with_columns(pl.coalesce([pl.col(key), pl.col(right)]).alias(key)).drop(right)


def _count_pairs(frame: pl.DataFrame, column: str) -> dict[str, int]:
    table = frame.group_by(column).len().sort(column)
    return {str(_plain(value)): int(count) for value, count in table.iter_rows()}


def _collect_file_warnings(profile: dict[str, Any], warnings: list[dict[str, Any]]) -> None:
    if not profile.get("present") or profile.get("error"):
        return
    name = profile["name"]
    for column in profile.get("missing_mapped_columns") or []:
        warnings.append(
            {
                "level": "warning",
                "code": "missing_mapped_column",
                "file": name,
                "column": column,
                "message": f"{name} is missing mapped column {column}.",
            }
        )
    for column in profile.get("unexpected_columns") or []:
        warnings.append(
            {
                "level": "warning",
                "code": "unexpected_column",
                "file": name,
                "column": column,
                "message": f"{name} has unexpected column {column}. It was kept.",
            }
        )
    if profile.get("vocabulary_error"):
        warnings.append(
            {
                "level": "warning",
                "code": "vocabulary_failed",
                "file": name,
                "message": f"{name} vocabulary failed: {profile['vocabulary_error']}",
            }
        )
    if profile.get("embedded_breaks"):
        warnings.append(
            {
                "level": "warning",
                "code": "embedded_line_breaks",
                "file": name,
                "message": (
                    f"{name} has more newline bytes than parsed records. "
                    f"Parsed rows={profile.get('rows')}, "
                    f"newline bytes={profile.get('newline_count')}."
                ),
            }
        )
    for grain in profile.get("grains") or []:
        if grain.get("status") == "verified_not_unique":
            keys = ", ".join(grain.get("keys") or [])
            warnings.append(
                {
                    "level": "warning",
                    "code": "grain_not_unique",
                    "file": name,
                    "message": (
                        f"{name} grain {grain.get('name')} [{keys}] is not unique "
                        f"({grain.get('extra_rows')} extra rows)."
                    ),
                }
            )
    cadence = profile.get("cadence") or {}
    share = cadence.get("share_near_0_1s")
    if isinstance(share, float) and share < 0.8:
        warnings.append(
            {
                "level": "warning",
                "code": "frame_interval",
                "file": name,
                "message": (
                    f"{name} spot check: only {share:.1%} of sampled steps are near 0.1 seconds."
                ),
            }
        )


def _drill_names(file_profiles: list[dict[str, Any]]) -> list[str]:
    for profile in file_profiles:
        vocab = (profile.get("vocabulary") or {}).get("drill_name") or {}
        values = [row["value"] for row in vocab.get("values") or [] if row.get("value")]
        if values:
            return [str(value) for value in values]
    return []


def _write_outputs(settings: Settings, payload: dict[str, Any]) -> None:
    schema_path = settings.metadata_dir / "schema_profile.json"
    audit_path = settings.reports_dir / "data_audit.json"
    schema_path.write_text(json.dumps(payload, indent=2, default=_plain), encoding="utf-8")
    audit = {
        "generated_at": payload["generated_at"],
        "mode": payload["mode"],
        "data_dir": payload["data_dir"],
        "files": [_file_summary(profile) for profile in payload["files"]],
        "joins": [_join_summary(join) for join in payload["joins"]],
        "wr_summary": payload["wr_summary"],
        "drill_alias_suggestions": payload["drill_alias_suggestions"],
        "warnings": payload["warnings"],
    }
    audit_path.write_text(json.dumps(audit, indent=2, default=_plain), encoding="utf-8")
    (settings.docs_dir / "data_dictionary.md").write_text(
        _render_dictionary(payload), encoding="utf-8"
    )
    (settings.docs_dir / "data_quality.md").write_text(_render_quality(payload), encoding="utf-8")


def _file_summary(profile: dict[str, Any]) -> dict[str, Any]:
    grain = profile.get("selected_grain") or {}
    return {
        "name": profile.get("name"),
        "present": profile.get("present"),
        "size_bytes": profile.get("size_bytes"),
        "rows": profile.get("rows"),
        "stat_scope": profile.get("stat_scope"),
        "n_columns": len(profile.get("columns") or []),
        "parser": profile.get("parser"),
        "embedded_breaks": profile.get("embedded_breaks"),
        "selected_grain": grain.get("name"),
        "grain_status": grain.get("status"),
        "error": profile.get("error"),
    }


def _join_summary(join: dict[str, Any]) -> dict[str, Any]:
    keep = (
        "name",
        "status",
        "relationship",
        "keys",
        "left_keys",
        "right_keys",
        "matched_keys",
        "unmatched_left",
        "unmatched_right",
        "left_match_rate",
        "season",
        "season_left_keys",
        "season_matched_keys",
        "season_unmatched_left",
        "season_left_match_rate",
        "one_to_one_ok",
        "reason",
    )
    return {key: join.get(key) for key in keep}


def _render_dictionary(payload: dict[str, Any]) -> str:
    lines = [
        "# RouteDNA observed data dictionary",
        "",
        "Generated from the local competition CSVs. Do not hand-edit this file;",
        "run `python scripts/profile_data.py --full` again.",
        "",
        f"- Generated: {payload['generated_at']}",
        f"- Mode: {payload['mode']}",
        f"- Data directory: `{payload['data_dir']}`",
        f"- Package: routedna {payload['routedna_version']}",
        "",
        "Provenance labels: `observed` means the name or dtype was read from a file;",
        "`inferred` means the description or unit is a research judgment;",
        "`unverified` means the column was unexpected or the unit is not established.",
        "A sampled statistic is labeled. It is not a full-file result.",
        "",
    ]
    for profile in payload["files"]:
        lines.extend(_render_file(profile))
    lines.extend(["## Joins", ""])
    lines.append(
        "Status `VERIFIED` means the check ran on the files below. "
        "It does not mean every key matched. `UNVERIFIED` means the check did not run."
    )
    lines.append("")
    for join in payload["joins"]:
        lines.extend(_render_join(join))
    lines.extend(["## Safe vocabularies", ""])
    lines.append("Low-cardinality labels only. Names, birth dates, and play text are omitted.")
    lines.append("")
    for profile in payload["files"]:
        vocabulary = profile.get("vocabulary") or {}
        if not vocabulary:
            continue
        lines.append(f"### {profile['name']}")
        lines.append("")
        for column, info in vocabulary.items():
            lines.append(f"- `{column}` ({info.get('scope')}): {_format_vocab(info)}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def _render_file(profile: dict[str, Any]) -> list[str]:
    name = profile["name"]
    if not profile.get("present"):
        return [f"## {name}", "", "Missing from the raw directory.", ""]
    if profile.get("error"):
        return [f"## {name}", "", f"Profile failed: {profile['error']}", ""]
    grain = profile.get("selected_grain") or {}
    grain_keys = ", ".join(grain.get("keys") or []) or "unknown"
    lines = [
        f"## {name}",
        "",
        f"- Size: {profile['size_bytes']:,} bytes",
        f"- Parsed rows: {profile['rows']:,} ({profile['stat_scope']})",
        f"- Parser: {profile.get('parser')}",
        f"- Newline bytes: {profile.get('newline_count')}",
        f"- Embedded line breaks: {profile.get('embedded_breaks')}",
        f"- Selected grain: {grain.get('name')} [{grain_keys}] status `{grain.get('status')}`",
    ]
    if grain.get("reason"):
        lines.append(f"- Grain note: {grain['reason']}")
    if grain.get("extra_rows"):
        lines.append(f"- Extra rows beyond the grain: {grain['extra_rows']:,}")
    if profile.get("tracking_season"):
        lines.append(
            f"- Parquet copies add derived `tracking_season` = {profile['tracking_season']}. "
            "That column is not in the CSV."
        )
    if profile.get("missing_mapped_columns"):
        lines.append("- Mapped columns absent: " + ", ".join(profile["missing_mapped_columns"]))
    if profile.get("unexpected_columns"):
        lines.append("- Unexpected columns kept: " + ", ".join(profile["unexpected_columns"]))
    lines.extend(["", _column_table(profile["columns"]), ""])
    other_grains = [
        item for item in profile.get("grains") or [] if item.get("name") != grain.get("name")
    ]
    if other_grains:
        lines.append("Other grain candidates:")
        lines.append("")
        for item in other_grains:
            keys = ", ".join(item.get("keys") or [])
            extra = item.get("extra_rows")
            lines.append(
                f"- `{item.get('name')}` [{keys}] `{item.get('status')}` extra_rows={extra}"
            )
        lines.append("")
    return lines


def _column_table(columns: list[dict[str, Any]]) -> str:
    header = "| Column | Dtype | Null % | n unique | Units | Role | Provenance | Notes |"
    rule = "| --- | --- | --- | --- | --- | --- | --- | --- |"
    rows = [header, rule]
    for column in columns:
        null_pct = "n/a" if column["null_pct"] is None else f"{column['null_pct']:.2f}"
        if column["n_unique"] is None:
            unique = column["n_unique_scope"]
        else:
            unique = f"{column['n_unique']:,} ({column['n_unique_scope']})"
        units = f"{column['units']} ({column['unit_confidence']})"
        notes = _column_notes(column)
        rows.append(
            "| "
            + " | ".join(
                [
                    f"`{_cell(column['name'])}`",
                    _cell(column["dtype"]),
                    null_pct,
                    _cell(unique),
                    _cell(units),
                    _cell(column["role"]),
                    _cell(column["provenance"]),
                    _cell(notes),
                ]
            )
            + " |"
        )
    return "\n".join(rows)


def _column_notes(column: dict[str, Any]) -> str:
    parts = []
    if column.get("description"):
        parts.append(str(column["description"]))
    if column.get("quality_note"):
        parts.append(str(column["quality_note"]))
    if column.get("format"):
        parts.append(f"format {column['format']}")
    if column.get("min") is not None or column.get("max") is not None:
        parts.append(f"observed range {column.get('min')} to {column.get('max')}")
    flags = [
        flag for flag in column.get("quality_flags") or [] if flag != column.get("quality_note")
    ]
    if flags:
        parts.append("flags: " + "; ".join(str(flag) for flag in flags))
    return " ".join(parts)


def _render_join(join: dict[str, Any]) -> list[str]:
    keys = ", ".join(join.get("keys") or [])
    lines = [
        f"### {join['name']}",
        "",
        f"- Status: `{join['status']}`",
        f"- {join['left']} to {join['right']} on `{keys}` ({join.get('relationship')})",
    ]
    if join.get("note"):
        lines.append(f"- Note: {join['note']}")
    if join["status"] != "VERIFIED":
        lines.append(f"- Reason: {join.get('reason')}")
        lines.append("")
        return lines
    lines.extend(
        [
            f"- Left rows / distinct keys: {join['left_rows']:,} / {join['left_keys']:,}",
            f"- Right rows / distinct keys: {join['right_rows']:,} / {join['right_keys']:,}",
            f"- Matched keys: {join['matched_keys']:,}",
            f"- Unmatched left / right: {join['unmatched_left']:,} / {join['unmatched_right']:,}",
            f"- Left match rate, all seasons: {_percent(join.get('left_match_rate'))}",
            f"- Rows per right key: {join.get('rows_per_right_key')}",
            f"- Null key rows left / right: {join['left_null_key_rows']:,} / "
            f"{join['right_null_key_rows']:,}",
        ]
    )
    if join.get("season_left_keys") is not None:
        lines.append(
            f"- Season {join['season']} player-play keys matched: "
            f"{join['season_matched_keys']:,} / {join['season_left_keys']:,} "
            f"({_percent(join.get('season_left_match_rate'))}). "
            "The all-season rate counts plays from other seasons as misses."
        )
    if join.get("one_to_one_ok") is not None:
        lines.append(f"- One-to-one holds: {join['one_to_one_ok']}")
    lines.append("")
    return lines


def _render_quality(payload: dict[str, Any]) -> str:
    lines = [
        "# RouteDNA data quality",
        "",
        "Generated with the data dictionary. Warnings are measurements or skipped checks.",
        "They are not a claim that a column means what a prior Big Data Bowl file meant.",
        "",
        f"- Generated: {payload['generated_at']}",
        f"- Mode: {payload['mode']}",
        "",
        "## Warnings",
        "",
    ]
    if not payload["warnings"]:
        lines.append("No warnings were recorded.")
    for warning in payload["warnings"]:
        lines.append(f"- `{warning['code']}`: {warning['message']}")
    lines.extend(["", "## Frame-interval spot checks", ""])
    lines.append(
        "A median near 0.1 seconds is consistent with 10 Hz on the sampled traces. "
        "It does not prove every drill or every game file has a uniform clock."
    )
    lines.append("")
    for profile in payload["files"]:
        cadence = profile.get("cadence") or {}
        if cadence.get("status") in {None, "not_applicable"}:
            continue
        lines.append(
            f"- `{profile['name']}`: status `{cadence.get('status')}`, "
            f"median dt={cadence.get('median_dt_s')}, "
            f"share near 0.1s={cadence.get('share_near_0_1s')}, "
            f"attempts={cadence.get('n_attempts')}. "
            f"{cadence.get('note') or cadence.get('reason') or ''}"
        )
    lines.extend(["", "## Tracked players per play", ""])
    lines.append(
        "Distinct `nfl_id` values on a game and play. A maximum well below 22 means "
        "the file is not a full offense-plus-defense frame, so separation should not "
        "be rebuilt by assuming every defender is present."
    )
    lines.append("")
    found_density = False
    for profile in payload["files"]:
        density = profile.get("players_per_play")
        if not density:
            continue
        found_density = True
        lines.append(
            f"- `{profile['name']}`: plays={density.get('n_plays')}, "
            f"median players={density.get('median_players')}, "
            f"mean players={density.get('mean_players')}, "
            f"max players={density.get('max_players')}, "
            f"share of plays with one id={density.get('share_single_player')}."
        )
    if not found_density:
        lines.append("Not computed. Full mode computes this for game-tracking files.")
    lines.extend(["", "## Drill-name suggestions", ""])
    lines.append("These labels match after filler tokens are removed. They were not merged.")
    lines.append("")
    if not payload["drill_alias_suggestions"]:
        lines.append("None.")
    for suggestion in payload["drill_alias_suggestions"]:
        names = ", ".join(f"`{name}`" for name in suggestion["observed_names"])
        lines.append(f"- {names} (`{suggestion['status']}`, {suggestion['action']})")
    lines.extend(
        [
            "",
            "## Wide-receiver snapshot",
            "",
            "The detailed route-by-drill matrix is `outputs/reports/wr_feasibility.md`.",
            "",
            "```json",
            json.dumps(payload["wr_summary"], indent=2, default=_plain),
            "```",
            "",
            "## Checks this phase does not treat as settled",
            "",
            "- `dis` is a published step, not a verified cumulative path length.",
            "- `dir` is direction of motion. `o`, when the column exists, is orientation.",
            "- Combine coordinates are not rotated into a shared drill frame.",
            "- NFL `play_direction` is not applied yet.",
            "- Penalty-nullified plays are still counted in the raw profile.",
            "- No predictive model was trained.",
            "",
        ]
    )
    return "\n".join(lines).rstrip() + "\n"


def _format_vocab(info: dict[str, Any]) -> str:
    if info.get("note") and not info.get("values"):
        return str(info["note"])
    parts = []
    for row in info.get("values") or []:
        label = "null" if row["value"] is None else str(row["value"])
        parts.append(f"{label} ({row['count']:,})")
    text = ", ".join(parts)
    if info.get("note"):
        text = f"{text}. {info['note']}"
    return text


def _parse_time(value: object) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None


def _plain(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, (str, int, bool)):
        return value
    if isinstance(value, float):
        return None if value != value or value in {float("inf"), float("-inf")} else value
    if hasattr(value, "item"):
        try:
            return _plain(value.item())
        except (ValueError, AttributeError):
            return str(value)
    return str(value)


def _number(value: Any) -> float | int | None:
    plain = _plain(value)
    if isinstance(plain, bool) or plain is None:
        return None
    if isinstance(plain, (int, float)):
        if isinstance(plain, float):
            return round(plain, 4)
        return plain
    return None


def _rate(numerator: int, denominator: int) -> float | None:
    if not denominator:
        return None
    return round(numerator / denominator, 4)


def _percent(value: Any) -> str:
    if value is None:
        return "n/a"
    return f"{100.0 * float(value):.2f}%"


def _cell(value: object) -> str:
    text = "" if value is None else str(value)
    return text.replace("|", "/").replace("\n", " ")
