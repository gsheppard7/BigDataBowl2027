"""Read-only CSV scans.

Source files are opened for reading. This module refuses to place an output
path inside ``data/raw``.
"""

from __future__ import annotations

import re
from pathlib import Path

import polars as pl

from routedna.config import NULL_TOKEN, QUICK_TRACKING_ROWS
from routedna.data.discover import count_newlines, count_records

_GAME_TRACKING = re.compile(r"game_tracking_(\d{4})\.csv$")
_INT_KEYS = {"nfl_id", "game_id", "play_id", "draft_year", "attempt"}


def tracking_season(filename: str) -> int | None:
    match = _GAME_TRACKING.search(filename)
    if match is None:
        return None
    return int(match.group(1))


def assert_outside_raw(dest: Path, raw_dir: Path) -> None:
    """Stop a write that would land in the raw competition directory."""
    dest_resolved = dest.resolve()
    raw_resolved = raw_dir.resolve()
    if dest_resolved == raw_resolved or raw_resolved in dest_resolved.parents:
        raise RuntimeError(f"Refusing to write into raw data: {dest_resolved}")


def _streaming_kwargs() -> dict[str, object]:
    parameters = pl.LazyFrame.collect.__code__.co_varnames
    if "engine" in parameters:
        return {"engine": "streaming"}
    if "streaming" in parameters:
        return {"streaming": True}
    return {}


def collect_lf(frame: pl.LazyFrame) -> pl.DataFrame:
    """Collect with the streaming engine when this Polars version has one."""
    kwargs = _streaming_kwargs()
    if not kwargs:
        return frame.collect()
    try:
        return frame.collect(**kwargs)  # type: ignore[arg-type]
    except (TypeError, pl.exceptions.PolarsError):
        return frame.collect()


def scan_raw_csv(path: Path, *, n_rows: int | None = None) -> pl.LazyFrame:
    """Lazy scan that treats the competition null token as null.

    ``NA`` is null. ``N`` and ``FALSE`` are left as values. Quoted line breaks
    stay inside their field because the CSV quote character is set.
    """
    kwargs: dict[str, object] = {
        "null_values": [NULL_TOKEN],
        "empty_string_is_null": False,
        "quote_char": '"',
        "infer_schema_length": 100_000,
        "try_parse_dates": False,
        "truncate_ragged_lines": False,
    }
    if n_rows is not None:
        kwargs["n_rows"] = n_rows
    return pl.scan_csv(path, **kwargs)  # type: ignore[arg-type]


def frame_from_pyarrow(path: Path) -> pl.LazyFrame:
    """Eager quote-aware read used only when Polars disagrees with the csv module."""
    import pyarrow.csv as pacsv

    table = pacsv.read_csv(
        path,
        read_options=pacsv.ReadOptions(block_size=1 << 24),
        parse_options=pacsv.ParseOptions(newlines_in_values=True, quote_char='"'),
        convert_options=pacsv.ConvertOptions(null_values=[NULL_TOKEN], strings_can_be_null=True),
    )
    frame = pl.from_arrow(table)
    if not isinstance(frame, pl.DataFrame):
        raise TypeError(f"Expected a DataFrame from {path}")
    return frame.lazy()


def open_csv(path: Path, *, n_rows: int | None = None) -> tuple[pl.LazyFrame, dict[str, object]]:
    """Open a competition CSV for a lazy scan.

    Newline counts are recorded so the profiler can detect quoted line breaks.
    The parser fallback itself lives in the profiler, after the row count from
    the statistics pass is known, so a healthy file is not read twice.
    """
    report: dict[str, object] = {
        "parser": "polars",
        "truncated": n_rows is not None,
        "newline_count": None if n_rows is not None else count_newlines(path),
        "csv_module_rows": None,
        "embedded_breaks": False,
    }
    return scan_raw_csv(path, n_rows=n_rows), report


def reconcile_embedded_breaks(
    path: Path,
    frame: pl.LazyFrame,
    report: dict[str, object],
    polars_rows: int,
) -> tuple[pl.LazyFrame, dict[str, object]]:
    """Use PyArrow when Polars and the csv module disagree about record count."""
    newline_count = report.get("newline_count")
    if report.get("truncated") or not isinstance(newline_count, int):
        return frame, report
    if newline_count <= polars_rows + 1:
        return frame, report
    report["embedded_breaks"] = True
    csv_rows = count_records(path) - 1
    report["csv_module_rows"] = csv_rows
    if csv_rows == polars_rows:
        return frame, report
    report["parser"] = "pyarrow"
    return frame_from_pyarrow(path), report


def cast_keys(frame: pl.LazyFrame | pl.DataFrame, keys: list[str]) -> pl.LazyFrame | pl.DataFrame:
    """Cast join keys to one type so an int in one file matches an int in another."""
    expressions = []
    for key in keys:
        if key in _INT_KEYS:
            expressions.append(pl.col(key).cast(pl.Int64, strict=False))
        else:
            expressions.append(pl.col(key).cast(pl.Utf8, strict=False))
    return frame.with_columns(expressions)


def verified_scan(path: Path) -> pl.LazyFrame:
    """Scan a full CSV, switching parsers when quoted line breaks fool Polars."""
    frame, report = open_csv(path)
    rows = int(collect_lf(frame.select(pl.len())).item())
    frame, _report = reconcile_embedded_breaks(path, frame, report, rows)
    return frame


def quick_row_limit(filename: str, mode: str) -> int | None:
    """Game tracking is sampled in quick mode. Every other file is read in full."""
    if mode == "quick" and filename.startswith("game_tracking_"):
        return QUICK_TRACKING_ROWS
    return None
