# RouteDNA data quality

Generated with the data dictionary. Warnings are measurements or skipped checks.
They are not a claim that a column means what a prior Big Data Bowl file meant.

- Generated: 2026-11-22T06:06:41Z
- Mode: full

## Warnings

- `grain_not_unique`: combine_tracking.csv grain without_entity [nfl_id, drill_name, attempt, time] is not unique (32095 extra rows).
- `embedded_line_breaks`: player_play.csv has more newline bytes than parsed records. Parsed rows=314197, newline bytes=327020.
- `drill_alias_unverified`: Possible drill-name alias, not applied: LINE, LINE_DRILL.
- `drill_alias_unverified`: Possible drill-name alias, not applied: OVER_SHOULDER_ADJUST, OVER_THE_SHOULDER_ADJUST.
- `drill_alias_unverified`: Possible drill-name alias, not applied: PASS_PRO-MIRROR_DRILL, PASS_PRO_MIRROR_DRILL.
- `drill_alias_unverified`: Possible drill-name alias, not applied: SPEED_OUT_LEFT, SPEED_OUT_ROUTE_LEFT.
- `position_label_mismatch`: nfl_id 56062 is combine_position WR and nfl_position TE.

## Frame-interval spot checks

A median near 0.1 seconds is consistent with 10 Hz on the sampled traces. It does not prove every drill or every game file has a uniform clock.

- `combine_tracking.csv`: status `sampled`, median dt=0.1, share near 0.1s=1.0, attempts=25. Spot check on up to 25 attempts. This is not a census of every gap.
- `game_tracking_2023.csv`: status `sampled`, median dt=0.1, share near 0.1s=1.0, attempts=25. Spot check on the first 200,000 records, not the whole file.
- `game_tracking_2024.csv`: status `sampled`, median dt=0.1, share near 0.1s=1.0, attempts=25. Spot check on the first 200,000 records, not the whole file.
- `game_tracking_2025.csv`: status `sampled`, median dt=0.1, share near 0.1s=1.0, attempts=25. Spot check on the first 200,000 records, not the whole file.

## Tracked players per play

Distinct `nfl_id` values on a game and play. A maximum well below 22 means the file is not a full offense-plus-defense frame, so separation should not be rebuilt by assuming every defender is present.

- `game_tracking_2023.csv`: plays=31690, median players=1.0, mean players=1.6065, max players=6, share of plays with one id=0.5597.
- `game_tracking_2024.csv`: plays=40331, median players=3.0, mean players=2.6957, max players=10, share of plays with one id=0.216.
- `game_tracking_2025.csv`: plays=42544, median players=4.0, mean players=3.6506, max players=11, share of plays with one id=0.071.

## Drill-name suggestions

These labels match after filler tokens are removed. They were not merged.

- `LINE`, `LINE_DRILL` (`UNVERIFIED`, not_applied)
- `OVER_SHOULDER_ADJUST`, `OVER_THE_SHOULDER_ADJUST` (`UNVERIFIED`, not_applied)
- `PASS_PRO-MIRROR_DRILL`, `PASS_PRO_MIRROR_DRILL` (`UNVERIFIED`, not_applied)
- `SPEED_OUT_LEFT`, `SPEED_OUT_ROUTE_LEFT` (`UNVERIFIED`, not_applied)

## Wide-receiver snapshot

The detailed route-by-drill matrix is `outputs/reports/wr_feasibility.md`.

```json
{
  "status": "partial",
  "wr_count": 106,
  "wr_by_draft_year": {
    "2023": 38,
    "2024": 31,
    "2025": 37
  },
  "position_mismatches": [
    {
      "nfl_id": 56062,
      "combine_position": "WR",
      "nfl_position": "TE",
      "draft_year": 2023
    }
  ],
  "wr_in_combine_results": 106,
  "wr_measurement_coverage": {
    "forty": {
      "non_null": 96,
      "rows": 106
    },
    "ten_yd_split": {
      "non_null": 96,
      "rows": 106
    },
    "three_cone": {
      "non_null": 32,
      "rows": 106
    },
    "short_shuttle": {
      "non_null": 38,
      "rows": 106
    },
    "vertical": {
      "non_null": 95,
      "rows": 106
    },
    "broad_jump": {
      "non_null": 94,
      "rows": 106
    },
    "bench_reps": {
      "non_null": 28,
      "rows": 106
    }
  },
  "wr_with_player_tracking": 106,
  "wr_player_tracking_frames": 108403,
  "wr_with_player_play": 105,
  "wr_player_play_rows": 42806,
  "wr_rows_with_route": 42806
}
```

## Checks this phase does not treat as settled

- `dis` is a published step, not a verified cumulative path length.
- `dir` is direction of motion. `o`, when the column exists, is orientation.
- Combine coordinates are not rotated into a shared drill frame.
- NFL `play_direction` is not applied yet.
- Penalty-nullified plays are still counted in the raw profile.
- No predictive model was trained.
