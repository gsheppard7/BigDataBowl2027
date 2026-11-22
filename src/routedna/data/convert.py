"""Convert raw CSVs to compressed Parquet without modifying the sources."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import polars as pl
import pyarrow.parquet as pq

from routedna.config import Settings
from routedna.data.discover import count_newlines, count_records, inventory_files
from routedna.data.load import (
    assert_outside_raw,
    collect_lf,
    frame_from_pyarrow,
    scan_raw_csv,
    tracking_season,
)


def convert_all(settings: Settings, *, log: Any = print) -> list[dict[str, Any]]:
    """Write one ZSTD Parquet file per present CSV.

    Game-tracking outputs gain a ``tracking_season`` column taken from the
    file name. The CSVs in ``data/raw`` are not opened for writing.
    """
    assert_outside_raw(settings.processed_dir, settings.raw_dir)
    settings.processed_dir.mkdir(parents=True, exist_ok=True)
    results: list[dict[str, Any]] = []
    for item in inventory_files(settings.raw_dir):
        if not item.present:
            log(f"  missing {item.name}")
            results.append({"name": item.name, "status": "missing"})
            continue
        dest = settings.processed_dir / f"{Path(item.name).stem}.parquet"
        assert_outside_raw(dest, settings.raw_dir)
        log(f"  converting {item.name}")
        written = convert_file(item.path, dest, raw_dir=settings.raw_dir)
        written["name"] = item.name
        results.append(written)
        log(f"    {written['rows']:,} rows via {written['parser']} -> {dest.name}")
    return results


def convert_file(path: Path, dest: Path, *, raw_dir: Path) -> dict[str, Any]:
    """Stream one CSV to Parquet, and rebuild it if the record count is wrong."""
    assert_outside_raw(dest, raw_dir)
    dest.parent.mkdir(parents=True, exist_ok=True)
    newline_count = count_newlines(path)
    season = tracking_season(path.name)
    frame = _with_season(scan_raw_csv(path), season)
    _write_parquet(frame, dest)
    rows = pq.ParquetFile(dest).metadata.num_rows
    parser = "polars"
    embedded = newline_count > rows + 1
    if embedded:
        csv_rows = count_records(path) - 1
        if csv_rows != rows:
            rebuilt = _with_season(frame_from_pyarrow(path), season)
            collect_lf(rebuilt).write_parquet(dest, compression="zstd")
            rows = pq.ParquetFile(dest).metadata.num_rows
            parser = "pyarrow"
            if rows != csv_rows:
                raise RuntimeError(
                    f"{path.name} parsed as {rows} rows after the PyArrow rebuild, "
                    f"but the csv module counted {csv_rows}."
                )
    return {
        "status": "written",
        "rows": rows,
        "parser": parser,
        "embedded_breaks": embedded,
        "newline_count": newline_count,
        "tracking_season": season,
        "output": str(dest.name),
    }


def _with_season(frame: pl.LazyFrame, season: int | None) -> pl.LazyFrame:
    if season is None:
        return frame
    return frame.with_columns(pl.lit(season).cast(pl.Int16).alias("tracking_season"))


def _write_parquet(frame: pl.LazyFrame, dest: Path) -> None:
    try:
        frame.sink_parquet(dest, compression="zstd")
    except (TypeError, pl.exceptions.PolarsError):
        collect_lf(frame).write_parquet(dest, compression="zstd")
