"""Grain checks and join coverage.

A relationship stays ``UNVERIFIED`` until the required files and columns are
present and the check actually runs. A measured mismatch is still a result;
it is not silently treated as a pass.
"""

from __future__ import annotations

from typing import Any

import polars as pl

from routedna.data.load import cast_keys, collect_lf


def key_uniqueness(frame: pl.DataFrame | pl.LazyFrame, keys: list[str]) -> dict[str, Any]:
    """Compare row count with the number of distinct key tuples."""
    if isinstance(frame, pl.DataFrame):
        work = frame.lazy()
    else:
        work = frame
    schema = work.collect_schema()
    missing = [key for key in keys if key not in schema]
    if missing:
        return {
            "keys": keys,
            "status": "UNVERIFIED",
            "reason": f"missing columns: {', '.join(missing)}",
            "unique": None,
            "rows": None,
            "unique_keys": None,
            "extra_rows": None,
        }
    stats = collect_lf(
        cast_keys(work.select(keys), keys).select(
            pl.len().alias("rows"),
            pl.struct(keys).n_unique().alias("unique_keys"),
        )
    )
    rows = int(stats["rows"][0])
    unique_keys = int(stats["unique_keys"][0])
    extra = rows - unique_keys
    return {
        "keys": keys,
        "status": "verified_unique" if extra == 0 else "verified_not_unique",
        "reason": "",
        "unique": extra == 0,
        "rows": rows,
        "unique_keys": unique_keys,
        "extra_rows": extra,
    }


def coverage(left: pl.DataFrame, right: pl.DataFrame, keys: list[str]) -> dict[str, Any]:
    """Match rate between two unique-key tables."""
    left_keys = cast_keys(left.select(keys), keys).unique()
    right_keys = cast_keys(right.select(keys), keys).unique()
    if isinstance(left_keys, pl.LazyFrame):
        left_keys = collect_lf(left_keys)
    if isinstance(right_keys, pl.LazyFrame):
        right_keys = collect_lf(right_keys)
    matched = left_keys.join(right_keys, on=keys, how="inner").height
    left_n = left_keys.height
    right_n = right_keys.height
    return {
        "keys": keys,
        "left_keys": left_n,
        "right_keys": right_n,
        "matched_keys": matched,
        "unmatched_left": left_n - matched,
        "unmatched_right": right_n - matched,
        "left_match_rate": (matched / left_n) if left_n else None,
        "right_match_rate": (matched / right_n) if right_n else None,
    }


def select_grain(candidates: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Prefer the first unique grain that includes ``entity_type`` when one exists.

    Combine BALL rows reuse ``nfl_id``. A unique grain that ignores
    ``entity_type`` would hide that. If nothing is unique, the first tested
    candidate is reported with its failure.
    """
    tested = [item for item in candidates if item.get("status") != "UNVERIFIED"]
    if not tested:
        return candidates[0] if candidates else None
    unique = [item for item in tested if item.get("unique")]
    with_entity = [item for item in unique if "entity_type" in item.get("keys", [])]
    if with_entity:
        return with_entity[0]
    if unique:
        return unique[0]
    return tested[0]
