#!/usr/bin/env python3
"""Audit wide-receiver drill and route coverage."""

from __future__ import annotations

import argparse
from pathlib import Path

from routedna.analysis.wr_audit import audit_wr
from routedna.config import load_settings, with_data_dir


def main() -> None:
    parser = argparse.ArgumentParser(description="Write the WR feasibility memo from local CSVs.")
    parser.add_argument("--data-dir", type=Path, default=None, help="Override the data directory.")
    args = parser.parse_args()
    settings = load_settings()
    if args.data_dir is not None:
        settings = with_data_dir(settings, args.data_dir)
    audit_wr(settings)


if __name__ == "__main__":
    main()
