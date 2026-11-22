#!/usr/bin/env python3
"""Profile local competition CSVs and write the data dictionary."""

from __future__ import annotations

import argparse
from pathlib import Path

from routedna.config import load_settings, with_data_dir
from routedna.data.profile import run_profile


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the observed RouteDNA data dictionary.")
    parser.add_argument(
        "--quick", action="store_true", help="Sample game tracking; exact for the other files."
    )
    parser.add_argument(
        "--full", action="store_true", help="Exact row counts, nulls, grains, and joins."
    )
    parser.add_argument("--data-dir", type=Path, default=None, help="Override the data directory.")
    args = parser.parse_args()
    if args.quick and args.full:
        parser.error("Choose either --quick or --full.")
    settings = load_settings()
    if args.data_dir is not None:
        settings = with_data_dir(settings, args.data_dir)
    mode = "quick" if args.quick else "full"
    run_profile(settings, mode=mode)


if __name__ == "__main__":
    main()
