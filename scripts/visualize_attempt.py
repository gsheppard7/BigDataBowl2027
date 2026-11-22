#!/usr/bin/env python3
"""Write an interactive 2D plot of one Combine attempt."""

from __future__ import annotations

import argparse
from pathlib import Path

from routedna.analysis.tracking_plot import render_attempt
from routedna.config import load_settings, with_data_dir


def main() -> None:
    parser = argparse.ArgumentParser(description="Plot one Combine drill attempt.")
    parser.add_argument("--drill-name", default="DAGGER_ROUTE_LEFT")
    parser.add_argument("--nfl-id", type=int, default=None)
    parser.add_argument("--attempt", type=int, default=None)
    parser.add_argument("--event-id", default=None)
    parser.add_argument(
        "--synthetic",
        action="store_true",
        help="Force the labeled synthetic trace even if competition files are present.",
    )
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument("--data-dir", type=Path, default=None)
    args = parser.parse_args()
    settings = load_settings()
    if args.data_dir is not None:
        settings = with_data_dir(settings, args.data_dir)
    result = render_attempt(
        settings,
        drill_name=args.drill_name,
        nfl_id=args.nfl_id,
        attempt=args.attempt,
        event_id=args.event_id,
        synthetic=args.synthetic,
        output=args.output,
    )
    kind = "SYNTHETIC" if result["synthetic"] else "competition"
    print(f"Wrote {result['path']} ({kind}; {result['reason']})")
    print(result["title"])


if __name__ == "__main__":
    main()
