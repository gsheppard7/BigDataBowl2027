#!/usr/bin/env python3
"""Convert raw CSVs to ZSTD Parquet. Does not modify data/raw."""

from __future__ import annotations

import argparse
from pathlib import Path

from routedna.config import load_settings, with_data_dir
from routedna.data.convert import convert_all


def main() -> None:
    parser = argparse.ArgumentParser(description="Write compressed Parquet copies of the raw CSVs.")
    parser.add_argument("--data-dir", type=Path, default=None, help="Override the data directory.")
    args = parser.parse_args()
    settings = load_settings()
    if args.data_dir is not None:
        settings = with_data_dir(settings, args.data_dir)
    convert_all(settings)


if __name__ == "__main__":
    main()
