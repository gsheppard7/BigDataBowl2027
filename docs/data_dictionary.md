# RouteDNA observed data dictionary

Generated from the local competition CSVs. Do not hand-edit this file;
run `python scripts/profile_data.py --full` again.

- Generated: 2026-11-22T06:06:41Z
- Mode: full
- Data directory: `data`
- Package: routedna 0.1.0

Provenance labels: `observed` means the name or dtype was read from a file;
`inferred` means the description or unit is a research judgment;
`unverified` means the column was unexpected or the unit is not established.
A sampled statistic is labeled. It is not a full-file result.

## players.csv

- Size: 47,301 bytes
- Parsed rows: 510 (exact)
- Parser: polars
- Newline bytes: 511
- Embedded line breaks: False
- Selected grain: prospect [nfl_id] status `verified_unique`

| Column | Dtype | Null % | n unique | Units | Role | Provenance | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `nfl_id` | Int64 | 0.00 | 510 (exact) | identifier (observed) | key | inferred | Prospect identifier shared across the competition tables. format integer |
| `display_name` | String | 0.00 | skipped | text (observed) | context | inferred | Prospect name. Do not copy values into docs or commits. |
| `draft_year` | Int64 | 0.00 | 3 (exact) | year (observed) | filter | inferred | Draft cohort year. This is not the NFL game season. format integer |
| `nfl_position` | String | 0.00 | 17 (exact) | category (observed) | filter | inferred | NFL position abbreviation. The WR cohort is nfl_position == WR. This is finer than combine_position. |
| `birth_date` | String | 0.00 | skipped | date (observed) | context | inferred | Birth date. Do not copy values into docs. format iso8601-date |
| `college_name` | String | 0.00 | skipped | text (observed) | context | inferred | College name. Suppressed from generated docs. |
| `college_conference` | String | 0.00 | 21 (exact) | category (observed) | context | inferred | College conference. |
| `draft_round` | Int64 | 24.90 | 8 (exact) | count (observed) | context | inferred | Draft round. Null for undrafted prospects. Post-draft information. Use only as a separate comparator flags: elevated_nulls |
| `draft_pick_within_round` | Int64 | 24.90 | 43 (exact) | count (observed) | context | inferred | Pick number inside the draft round. Post-draft information. Use only as a separate comparator. flags: elevated_nulls |
| `draft_overall_pick` | Int64 | 24.90 | 223 (exact) | count (observed) | context | inferred | Overall draft pick. Post-draft information. Use only as a separate comparator. flags: elevated_nulls |

## combine_results.csv

- Size: 41,020 bytes
- Parsed rows: 510 (exact)
- Parser: polars
- Newline bytes: 511
- Embedded line breaks: False
- Selected grain: prospect [nfl_id] status `verified_unique`

| Column | Dtype | Null % | n unique | Units | Role | Provenance | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `draft_year` | Int64 | 0.00 | 3 (exact) | year (observed) | filter | inferred | Combine cohort year. |
| `nfl_id` | Int64 | 0.00 | 510 (exact) | identifier (observed) | key | inferred | Prospect identifier. format integer |
| `combine_position` | String | 0.00 | 5 (exact) | category (observed) | filter | inferred | Coarse Combine group such as WR |
| `combine_height` | Float64 | 0.00 | 95 (exact) | inches (inferred) | feature | inferred | Combine height. Inches are inferred from values near 70-80. |
| `combine_weight` | Int64 | 0.00 | 149 (exact) | pounds (inferred) | feature | inferred | Combine weight. Pounds are inferred from values near 180-320. |
| `hand_size` | Float64 | 0.00 | 27 (exact) | inches (inferred) | feature | inferred | Hand size. Inches are inferred. |
| `arm_length` | Float64 | 0.00 | 60 (exact) | inches (inferred) | feature | inferred | Arm length. Inches are inferred. |
| `wing_span` | Float64 | 0.00 | 114 (exact) | inches (inferred) | feature | inferred | Wingspan. Inches are inferred. |
| `ten_yd_split` | Float64 | 16.67 | 47 (exact) | seconds (inferred) | feature | inferred | Ten-yard split. Seconds are inferred. |
| `forty` | Float64 | 16.86 | 107 (exact) | seconds (inferred) | feature | inferred | Forty-yard dash. Seconds are inferred. A conventional baseline |
| `vertical` | Float64 | 14.12 | 42 (exact) | inches (inferred) | feature | inferred | Vertical jump. Inches are inferred. |
| `broad_jump` | Int64 | 17.06 | 43 (exact) | inches (inferred) | feature | inferred | Broad jump. Inches are inferred from values near 100-140. |
| `three_cone` | Float64 | 64.71 | 96 (exact) | seconds (inferred) | feature | inferred | Three-cone drill time. Often missing. Seconds are inferred. flags: majority_null |
| `short_shuttle` | Float64 | 60.59 | 89 (exact) | seconds (inferred) | feature | inferred | Short shuttle time. Often missing. Seconds are inferred. flags: majority_null |
| `bench_reps` | Int64 | 62.35 | 26 (exact) | count (inferred) | feature | inferred | Bench-press repetitions. Often missing. flags: majority_null |
| `ngs_athleticism_score` | Int64 | 0.00 | 48 (exact) | score (unverified) | context | unverified | Next Gen Stats athleticism score. The scale is unverified. |
| `ngs_college_production_score` | Int64 | 0.20 | 45 (exact) | score (unverified) | context | unverified | Next Gen Stats college production score. College production is not a pre-draft athletic measurement. Keep it out of a Combine-only feature set. |
| `ngs_final_score` | Int64 | 0.20 | 43 (exact) | score (unverified) | context | unverified | Next Gen Stats final score. Scale unverified. Composite score. Do not treat it as a pure Combine measurement. |

## combine_tracking.csv

- Size: 83,788,174 bytes
- Parsed rows: 463,189 (exact)
- Parser: polars
- Newline bytes: 463190
- Embedded line breaks: False
- Selected grain: with_entity [entity_type, nfl_id, drill_name, attempt, time] status `verified_unique`

| Column | Dtype | Null % | n unique | Units | Role | Provenance | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `draft_year` | Int64 | 0.00 | 3 (exact) | year (observed) | filter | inferred | Combine cohort year of the drill. |
| `event_id` | String | 0.00 | 6,310 (exact) | identifier (inferred) | key | inferred | Session identifier for a drill recording. Attempt numbers alone are not a dense rep index. |
| `nfl_id` | Int64 | 0.00 | 510 (exact) | identifier (observed) | key | inferred | Prospect identifier. BALL rows reuse an athlete id format integer |
| `entity_type` | String | 0.00 | 2 (exact) | category (observed) | filter | inferred | PLAYER or BALL. Filter to PLAYER before studying athletes. BALL rows are not people. |
| `time` | String | 0.00 | 167,480 (sampled) | timestamp (observed) | key | inferred | Sample timestamp. Frame rate has to be measured from these timestamps. format iso8601 flags: n_unique_sampled |
| `drill_type` | String | 0.00 | 9 (exact) | category (observed) | filter | inferred | Drill family label |
| `drill_name` | String | 0.00 | 56 (exact) | category (observed) | filter | inferred | Specific drill name. Labels can drift across years. Similar names are not aliases until config/drill_aliases.yaml says so. |
| `attempt` | Int64 | 0.00 | 17 (exact) | count (inferred) | key | inferred | Attempt label. Do not assume it starts at 1 for every prospect. |
| `x` | Float64 | 0.00 | 178,249 (sampled) | yards (inferred) | feature | inferred | Recorded x coordinate. Yards are inferred. The Combine frame is not yet normalized to a common drill origin. observed range 1.3 to 103.9 flags: n_unique_sampled |
| `y` | Float64 | 0.00 | 179,425 (sampled) | yards (inferred) | feature | inferred | Recorded y coordinate. Yards are inferred. observed range -11.4598 to 66.2828 flags: n_unique_sampled |
| `s` | Float64 | 0.00 | 181,715 (sampled) | yards/s (inferred) | feature | inferred | Published speed. Published speed. Compare with a derivative of x/y before relying on it. observed range 0.0 to 25.7942 flags: n_unique_sampled |
| `a` | Float64 | 0.00 | 199,046 (sampled) | yards/s^2 (inferred) | feature | inferred | Published acceleration. Published acceleration. Compare with a derivative of x/y before treating it as braking. observed range 0.0 to 44.6073 flags: n_unique_sampled |
| `dis` | Float64 | 0.00 | 179,375 (sampled) | yards (inferred) | feature | inferred | Published distance increment for the sample. Not a cumulative path. Published step distance. Do not sum it as a verified path length until it is compared with x/y. observed range 0.0 to 45.2853 flags: n_unique_sampled |
| `dir` | Float64 | 0.00 | 199,383 (sampled) | degrees (inferred) | feature | inferred | Direction of movement. Direction of motion. Not body orientation. This file has no o column. observed range 0.0 to 359.9997 flags: n_unique_sampled |

Other grain candidates:

- `without_entity` [nfl_id, drill_name, attempt, time] `verified_not_unique` extra_rows=32095
- `with_event` [entity_type, nfl_id, drill_name, event_id, time] `verified_unique` extra_rows=0

## player_play.csv

- Size: 146,879,042 bytes
- Parsed rows: 314,197 (exact)
- Parser: polars
- Newline bytes: 327020
- Embedded line breaks: True
- Selected grain: player_play [game_id, play_id, nfl_id] status `verified_unique`

| Column | Dtype | Null % | n unique | Units | Role | Provenance | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `game_id` | Int64 | 0.00 | 1,001 (exact) | identifier (observed) | key | inferred | Game identifier. |
| `play_id` | Int64 | 0.00 | 4,931 (exact) | identifier (observed) | key | inferred | Play identifier within the game. |
| `team_abbr` | String | 0.00 | 33 (exact) | category (observed) | context | inferred | Prospect team abbreviation on the play. |
| `nfl_id` | Int64 | 0.00 | 497 (exact) | identifier (observed) | key | inferred | Prospect identifier. |
| `lined_up_position` | String | 0.44 | 18 (exact) | category (observed) | filter | inferred | Alignment on the play |
| `play_description` | String | 0.00 | skipped | text (observed) | ignore-pending-review | inferred | Play description. Free text with embedded line breaks. Do not copy values into docs. A raw line count will not match the parsed row count. |
| `quarter` | Int64 | 0.00 | 5 (exact) | count (observed) | filter | inferred | Quarter. |
| `down` | Int64 | 0.00 | 5 (exact) | count (observed) | filter | inferred | Down. |
| `yards_to_go` | Int64 | 0.00 | 39 (sampled) | yards (inferred) | context | inferred | Distance to go. flags: n_unique_sampled |
| `possession_team` | String | 0.00 | 33 (exact) | category (observed) | context | inferred | Team with possession. |
| `yardline_side` | String | 1.31 | 34 (exact) | category (observed) | context | inferred | Side of the field for the yard line. |
| `yardline_number` | Int64 | 0.00 | 50 (sampled) | yards (inferred) | context | inferred | Yard line number. flags: n_unique_sampled |
| `game_clock` | String | 0.00 | 901 (sampled) | clock (inferred) | context | inferred | Game clock. format mm:ss flags: n_unique_sampled |
| `pre_snap_home_score` | Int64 | 0.00 | 52 (sampled) | points (inferred) | context | inferred | Home score before the snap. flags: n_unique_sampled |
| `pre_snap_visitor_score` | Int64 | 0.00 | 46 (sampled) | points (inferred) | context | inferred | Visitor score before the snap. flags: n_unique_sampled |
| `play_direction` | String | 0.02 | 3 (exact) | category (observed) | context | inferred | Direction of the offense Needed later to face NFL routes the same way. Not applied in this phase. |
| `pre_snap_home_team_win_probability` | Float64 | 0.00 | 97,579 (sampled) | probability (inferred) | context | inferred | Home pre-snap win probability. flags: n_unique_sampled |
| `pre_snap_visitor_team_win_probability` | Float64 | 0.00 | 97,579 (sampled) | probability (inferred) | context | inferred | Visitor pre-snap win probability. flags: n_unique_sampled |
| `home_team_win_probability_added` | Float64 | 0.00 | 98,045 (sampled) | probability (inferred) | context | inferred | Home win probability added. flags: n_unique_sampled |
| `visitor_team_win_probility_added` | Float64 | 0.00 | 98,045 (sampled) | probability (inferred) | context | inferred | Visitor win probability added The header spells probability as probility. Do not rename the source column. flags: n_unique_sampled |
| `expected_points_added` | Float64 | 0.00 | 96,896 (sampled) | points (inferred) | context | inferred | Expected points added on the play. flags: n_unique_sampled |
| `expected_points` | Float64 | 0.00 | 90,666 (sampled) | points (inferred) | context | inferred | Expected points before the play. flags: n_unique_sampled |
| `offense_formation` | String | 1.70 | 8 (exact) | category (observed) | context | inferred | Offensive formation. |
| `receiver_alignment` | String | 1.46 | 16 (exact) | category (observed) | context | inferred | Receiver alignment |
| `pass_result` | String | 0.00 | 6 (exact) | category (observed) | context | inferred | Pass result code. |
| `pass_length` | Int64 | 41.20 | 82 (sampled) | yards (inferred) | context | inferred | Pass length. Yards are inferred. flags: elevated_nulls; n_unique_sampled |
| `play_nullified_by_penalty` | String | 0.00 | 2 (exact) | category (observed) | filter | inferred | Whether a penalty nullified the play. Values are not dropped in the Phase 1 audit. |
| `penalty_yards` | Int64 | 93.40 | 72 (sampled) | yards (inferred) | context | inferred | Penalty yards. flags: majority_null; n_unique_sampled |
| `pre_penalty_yards_gained` | Int64 | 0.00 | 120 (sampled) | yards (inferred) | context | inferred | Yards gained before a penalty. flags: n_unique_sampled |
| `yards_gained` | Int64 | 0.00 | 143 (sampled) | yards (inferred) | context | inferred | Play yards gained. flags: n_unique_sampled |
| `team_coverage_man_zone` | String | 12.39 | 3 (exact) | category (observed) | context | inferred | Man or zone coverage label. |
| `team_coverage_type` | String | 12.39 | 9 (exact) | category (observed) | context | inferred | Coverage type |
| `in_motion_at_ball_snap` | Boolean | 50.36 | 3 (exact) | flag (observed) | context | inferred | Whether the prospect was in motion at the snap. flags: majority_null |
| `target` | Boolean | 0.00 | 2 (exact) | flag (observed) | target | inferred | Whether the prospect was the target. Separation is also populated on some non-targets. |
| `rec_yards` | Int64 | 98.01 | 84 (sampled) | yards (inferred) | target | inferred | Receiving yards. flags: majority_null; n_unique_sampled |
| `rush_yards` | Int64 | 99.99 | 8 (sampled) | yards (inferred) | context | inferred | Rushing yards. flags: majority_null; n_unique_sampled |
| `yards_after_catch` | Int64 | 98.01 | 59 (sampled) | yards (inferred) | target | inferred | Yards after the catch. flags: majority_null; n_unique_sampled |
| `fumble` | Int64 | 99.98 | 2 (exact) | flag (observed) | context | inferred | Fumble indicator. flags: majority_null |
| `fumble_lost` | Int64 | 99.98 | 3 (exact) | flag (observed) | context | inferred | Fumble lost indicator. flags: majority_null |
| `route_ran` | String | 83.03 | 13 (exact) | category (observed) | target | inferred | Route label. Families are taken from values that actually appear. Similar names are not merged. flags: majority_null |
| `separation_at_pass_forward` | Float64 | 85.12 | 21,678 (sampled) | yards (inferred) | target | inferred | Separation at the forward pass. Candidate football outcome. Yards are inferred. Do not recompute it from partial tracking. observed range 0.0922 to 22.7941 flags: majority_null; n_unique_sampled |
| `cushion` | Float64 | 66.98 | 1,411 (sampled) | yards (inferred) | context | inferred | Cushion. Yards are inferred. flags: majority_null; n_unique_sampled |
| `expected_yards_after_catch` | Float64 | 97.14 | 5,658 (sampled) | yards (inferred) | context | inferred | Expected yards after the catch. flags: majority_null; n_unique_sampled |
| `dropback_duration` | Float64 | 80.65 | 5,406 (sampled) | seconds (inferred) | context | inferred | Dropback duration. flags: majority_null; n_unique_sampled |
| `extended_sack_allowed` | Float64 | 80.65 | 4 (exact) | flag (inferred) | context | inferred | Extended sack allowed. Mostly an offensive-line field. flags: majority_null |
| `pass_rushers_encountered` | Int64 | 80.65 | 5 (exact) | count (inferred) | context | inferred | Pass rushers encountered. flags: majority_null |
| `peak_pressure_probability_allowed` | Float64 | 81.53 | 1,546 (sampled) | probability (inferred) | context | inferred | Peak pressure probability allowed. flags: majority_null; n_unique_sampled |
| `pressure_allowed` | Boolean | 80.65 | 3 (exact) | flag (observed) | context | inferred | Pressure allowed. flags: majority_null |
| `sack_allowed` | Float64 | 80.65 | 4 (exact) | flag (inferred) | context | inferred | Sack allowed. flags: majority_null |
| `time_to_pressure_allowed` | Float64 | 98.42 | 76 (sampled) | seconds (inferred) | context | inferred | Time to pressure allowed. flags: majority_null; n_unique_sampled |
| `quick_pressure` | Boolean | 98.80 | 3 (exact) | flag (observed) | context | inferred | Quick pressure. flags: majority_null |
| `unblocked_pressure` | Boolean | 72.36 | 3 (exact) | flag (observed) | context | inferred | Unblocked pressure. flags: majority_null |
| `blitzing` | Boolean | 36.11 | 3 (exact) | flag (observed) | context | inferred | Whether the prospect blitzed. flags: elevated_nulls |
| `player_get_off` | Float64 | 86.00 | 1,614 (sampled) | seconds (unverified) | context | unverified | Get-off time. Units are unverified. Not a receiver route feature. flags: majority_null; n_unique_sampled |
| `sack` | Float64 | 72.36 | 4 (exact) | flag (observed) | context | inferred | Sack indicator. flags: majority_null |
| `tackle` | Int64 | 96.21 | 4 (exact) | flag (observed) | context | inferred | Tackle indicator. flags: majority_null |
| `assist` | Int64 | 96.21 | 3 (exact) | flag (observed) | context | inferred | Assist indicator. flags: majority_null |
| `caused_forced_fumble` | Int64 | 96.21 | 3 (exact) | flag (observed) | context | inferred | Forced fumble indicator. flags: majority_null |
| `recovered_fumble` | Boolean | 99.30 | 3 (exact) | flag (observed) | context | inferred | Recovered fumble indicator. flags: majority_null |
| `tackle_for_loss` | Boolean | 96.21 | 3 (exact) | flag (observed) | context | inferred | Tackle for loss indicator. flags: majority_null |
| `time_to_pressure` | Float64 | 98.79 | 73 (sampled) | seconds (inferred) | context | inferred | Time to pressure. flags: majority_null; n_unique_sampled |
| `time_to_qb_hurry` | Float64 | 98.77 | 74 (sampled) | seconds (inferred) | context | inferred | Time to quarterback hurry. flags: majority_null; n_unique_sampled |
| `coverage_assignment` | String | 76.88 | 21 (exact) | category (observed) | context | inferred | Coverage assignment. Relevant to defensive prospects. flags: majority_null |
| `coverage_assignment_at_snap` | String | 77.04 | 21 (exact) | category (observed) | context | inferred | Coverage assignment at the snap. flags: majority_null |

## games.csv

- Size: 43,174 bytes
- Parsed rows: 1,002 (exact)
- Parser: polars
- Newline bytes: 1003
- Embedded line breaks: False
- Selected grain: game [game_id] status `verified_unique`

| Column | Dtype | Null % | n unique | Units | Role | Provenance | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `game_id` | Int64 | 0.00 | 1,002 (exact) | identifier (observed) | key | inferred | Game identifier. format integer |
| `game_key` | Int64 | 0.00 | 1,002 (exact) | identifier (observed) | key | inferred | Alternate game key. Joins in this phase use game_id. |
| `season` | Int64 | 0.00 | 3 (exact) | year (observed) | filter | inferred | NFL season of the game. Distinct from a prospect draft_year. |
| `season_type` | String | 0.00 | 3 (exact) | category (observed) | filter | inferred | REG |
| `week` | Int64 | 0.00 | 23 (exact) | count (observed) | filter | inferred | Week number within the season type. |
| `home_team_abbr` | String | 0.00 | 33 (exact) | category (observed) | context | inferred | Home team abbreviation. |
| `visitor_team_abbr` | String | 0.00 | 33 (exact) | category (observed) | context | inferred | Visiting team abbreviation. |

## player_career_successes.csv

- Size: 13,801 bytes
- Parsed rows: 510 (exact)
- Parser: polars
- Newline bytes: 511
- Embedded line breaks: False
- Selected grain: prospect [nfl_id] status `verified_unique`

| Column | Dtype | Null % | n unique | Units | Role | Provenance | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `nfl_id` | Int64 | 0.00 | 510 (exact) | identifier (observed) | key | inferred | Prospect identifier. |
| `career_offensive_snaps` | Int64 | 0.00 | 195 (exact) | count (inferred) | context | inferred | Career offensive snaps. Exposure |
| `career_defensive_snaps` | Int64 | 0.00 | 183 (exact) | count (inferred) | context | inferred | Career defensive snaps. |
| `career_special_teams_snaps` | Int64 | 0.00 | 224 (exact) | count (inferred) | context | inferred | Career special-teams snaps. |
| `career_games_active` | Int64 | 0.00 | 51 (exact) | count (inferred) | context | inferred | Career games active. |
| `career_games_started` | Int64 | 0.00 | 46 (exact) | count (inferred) | context | inferred | Career games started. |
| `ap_all_pro_1st_team` | Int64 | 0.00 | 2 (exact) | count (inferred) | context | inferred | Associated Press first-team All-Pro selections. |
| `ap_all_pro_2nd_team` | Int64 | 0.00 | 2 (exact) | count (inferred) | context | inferred | Associated Press second-team All-Pro selections. |
| `pro_bowl_original_ballot` | Int64 | 0.00 | 3 (exact) | count (inferred) | context | inferred | Pro Bowl original-ballot selections. |

## game_tracking_2023.csv

- Size: 335,463,637 bytes
- Parsed rows: 3,665,443 (exact)
- Parser: polars
- Newline bytes: 3665444
- Embedded line breaks: False
- Selected grain: player_frame [game_id, play_id, nfl_id, time] status `verified_unique`
- Parquet copies add derived `tracking_season` = 2023. That column is not in the CSV.

| Column | Dtype | Null % | n unique | Units | Role | Provenance | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `game_id` | Int64 | 0.00 | 333 (exact) | identifier (observed) | key | inferred | Game identifier. |
| `play_id` | Int64 | 0.00 | 4,649 (exact) | identifier (observed) | key | inferred | Play identifier. |
| `nfl_id` | Int64 | 0.00 | 156 (exact) | identifier (observed) | key | inferred | Prospect identifier. Do not assume every defender is in this file. |
| `time` | String | 0.00 | 192,071 (sampled) | timestamp (observed) | key | inferred | Sample timestamp. format iso8601 flags: n_unique_sampled |
| `x` | Float64 | 0.00 | 11,402 (sampled) | yards (inferred) | feature | inferred | Recorded x. Yards are inferred. Facing plays the same direction is future work. observed range -5.89 to 126.73 flags: n_unique_sampled |
| `y` | Float64 | 0.00 | 5,787 (sampled) | yards (inferred) | feature | inferred | Recorded y. Yards are inferred. observed range -7.29 to 61.24 flags: n_unique_sampled |
| `s` | Float64 | 0.00 | 1,002 (sampled) | yards/s (inferred) | feature | inferred | Published speed. Published speed. Compare with a derivative of x/y. observed range 0.0 to 12.67 flags: n_unique_sampled |
| `a` | Float64 | 0.00 | 774 (sampled) | yards/s^2 (inferred) | feature | inferred | Published acceleration. Published acceleration. Compare with a derivative of x/y. observed range 0.0 to 18.33 flags: n_unique_sampled |
| `dis` | Float64 | 0.00 | 112 (sampled) | yards (inferred) | feature | inferred | Published distance increment. Published step distance. Do not treat it as cumulative path length. observed range 0.0 to 3.44 flags: n_unique_sampled |
| `o` | Float64 | 0.00 | 35,373 (sampled) | degrees (inferred) | feature | inferred | Body orientation. Body orientation. Not the same measurement as dir. observed range 0.0 to 360.0 flags: n_unique_sampled |
| `dir` | Float64 | 0.00 | 35,821 (sampled) | degrees (inferred) | feature | inferred | Direction of movement. Direction of motion. Not body orientation. observed range 0.0 to 360.0 flags: n_unique_sampled |
| `event` | String | 93.36 | 45 (exact) | category (observed) | context | inferred | Event tag on a frame flags: majority_null |

## game_tracking_2024.csv

- Size: 717,952,893 bytes
- Parsed rows: 7,827,944 (exact)
- Parser: polars
- Newline bytes: 7827945
- Embedded line breaks: False
- Selected grain: player_frame [game_id, play_id, nfl_id, time] status `verified_unique`
- Parquet copies add derived `tracking_season` = 2024. That column is not in the CSV.

| Column | Dtype | Null % | n unique | Units | Role | Provenance | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `game_id` | Int64 | 0.00 | 334 (exact) | identifier (observed) | key | inferred | Game identifier. |
| `play_id` | Int64 | 0.00 | 4,719 (exact) | identifier (observed) | key | inferred | Play identifier. |
| `nfl_id` | Int64 | 0.00 | 318 (exact) | identifier (observed) | key | inferred | Prospect identifier. Do not assume every defender is in this file. |
| `time` | String | 0.00 | 192,226 (sampled) | timestamp (observed) | key | inferred | Sample timestamp. format iso8601 flags: n_unique_sampled |
| `x` | Float64 | 0.00 | 11,595 (sampled) | yards (inferred) | feature | inferred | Recorded x. Yards are inferred. Facing plays the same direction is future work. observed range -6.33 to 125.66 flags: n_unique_sampled |
| `y` | Float64 | 0.00 | 5,769 (sampled) | yards (inferred) | feature | inferred | Recorded y. Yards are inferred. observed range -8.13 to 63.96 flags: n_unique_sampled |
| `s` | Float64 | 0.00 | 1,012 (sampled) | yards/s (inferred) | feature | inferred | Published speed. Published speed. Compare with a derivative of x/y. observed range 0.0 to 13.87 flags: n_unique_sampled |
| `a` | Float64 | 0.00 | 779 (sampled) | yards/s^2 (inferred) | feature | inferred | Published acceleration. Published acceleration. Compare with a derivative of x/y. observed range 0.0 to 22.02 flags: n_unique_sampled |
| `dis` | Float64 | 0.00 | 112 (sampled) | yards (inferred) | feature | inferred | Published distance increment. Published step distance. Do not treat it as cumulative path length. observed range 0.0 to 16.86 flags: n_unique_sampled |
| `o` | Float64 | 0.00 | 35,305 (sampled) | degrees (inferred) | feature | inferred | Body orientation. Body orientation. Not the same measurement as dir. observed range 0.0 to 360.0 flags: n_unique_sampled |
| `dir` | Float64 | 0.00 | 35,816 (sampled) | degrees (inferred) | feature | inferred | Direction of movement. Direction of motion. Not body orientation. observed range 0.0 to 360.0 flags: n_unique_sampled |
| `event` | String | 93.34 | 47 (exact) | category (observed) | context | inferred | Event tag on a frame flags: majority_null |

## game_tracking_2025.csv

- Size: 1,022,575,093 bytes
- Parsed rows: 11,160,903 (exact)
- Parser: polars
- Newline bytes: 11160904
- Embedded line breaks: False
- Selected grain: player_frame [game_id, play_id, nfl_id, time] status `verified_unique`
- Parquet copies add derived `tracking_season` = 2025. That column is not in the CSV.

| Column | Dtype | Null % | n unique | Units | Role | Provenance | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `game_id` | Int64 | 0.00 | 334 (exact) | identifier (observed) | key | inferred | Game identifier. |
| `play_id` | Int64 | 0.00 | 4,746 (exact) | identifier (observed) | key | inferred | Play identifier. |
| `nfl_id` | Int64 | 0.00 | 448 (exact) | identifier (observed) | key | inferred | Prospect identifier. Do not assume every defender is in this file. |
| `time` | String | 0.00 | 192,531 (sampled) | timestamp (observed) | key | inferred | Sample timestamp. format iso8601 flags: n_unique_sampled |
| `x` | Float64 | 0.00 | 11,446 (sampled) | yards (inferred) | feature | inferred | Recorded x. Yards are inferred. Facing plays the same direction is future work. observed range -5.86 to 127.4 flags: n_unique_sampled |
| `y` | Float64 | 0.00 | 5,692 (sampled) | yards (inferred) | feature | inferred | Recorded y. Yards are inferred. observed range -8.78 to 63.05 flags: n_unique_sampled |
| `s` | Float64 | 0.00 | 1,004 (sampled) | yards/s (inferred) | feature | inferred | Published speed. Published speed. Compare with a derivative of x/y. observed range 0.0 to 16.88 flags: n_unique_sampled |
| `a` | Float64 | 0.00 | 746 (sampled) | yards/s^2 (inferred) | feature | inferred | Published acceleration. Published acceleration. Compare with a derivative of x/y. observed range -14.396 to 33.759 flags: n_unique_sampled |
| `dis` | Float64 | 0.00 | 109 (sampled) | yards (inferred) | feature | inferred | Published distance increment. Published step distance. Do not treat it as cumulative path length. observed range 0.0 to 4.2 flags: n_unique_sampled |
| `o` | Float64 | 0.00 | 35,323 (sampled) | degrees (inferred) | feature | inferred | Body orientation. Body orientation. Not the same measurement as dir. observed range 0.0 to 360.0 flags: n_unique_sampled |
| `dir` | Float64 | 0.00 | 35,843 (sampled) | degrees (inferred) | feature | inferred | Direction of movement. Direction of motion. Not body orientation. observed range 0.0 to 360.0 flags: n_unique_sampled |
| `event` | String | 93.41 | 43 (exact) | category (observed) | context | inferred | Event tag on a frame flags: majority_null |

## Joins

Status `VERIFIED` means the check ran on the files below. It does not mean every key matched. `UNVERIFIED` means the check did not run.

### players_to_combine_results

- Status: `VERIFIED`
- players.csv to combine_results.csv on `nfl_id` (one_to_one)
- Note: Prospect key. Both sides should be unique.
- Left rows / distinct keys: 510 / 510
- Right rows / distinct keys: 510 / 510
- Matched keys: 510
- Unmatched left / right: 0 / 0
- Left match rate, all seasons: 100.00%
- Rows per right key: 1.0
- Null key rows left / right: 0 / 0
- One-to-one holds: True

### players_to_combine_tracking

- Status: `VERIFIED`
- players.csv to combine_tracking.csv on `nfl_id` (one_to_many)
- Note: Athlete frames only. BALL rows reuse nfl_id.
- Left rows / distinct keys: 510 / 510
- Right rows / distinct keys: 431,094 / 510
- Matched keys: 510
- Unmatched left / right: 0 / 0
- Left match rate, all seasons: 100.00%
- Rows per right key: 845.2824
- Null key rows left / right: 0 / 0

### players_to_player_play

- Status: `VERIFIED`
- players.csv to player_play.csv on `nfl_id` (one_to_many)
- Note: A prospect can have many plays, or none.
- Left rows / distinct keys: 510 / 510
- Right rows / distinct keys: 314,197 / 497
- Matched keys: 497
- Unmatched left / right: 13 / 0
- Left match rate, all seasons: 97.45%
- Rows per right key: 632.1871
- Null key rows left / right: 0 / 0

### players_to_career

- Status: `VERIFIED`
- players.csv to player_career_successes.csv on `nfl_id` (one_to_one)
- Note: Career exposure context, not a Combine feature.
- Left rows / distinct keys: 510 / 510
- Right rows / distinct keys: 510 / 510
- Matched keys: 510
- Unmatched left / right: 0 / 0
- Left match rate, all seasons: 100.00%
- Rows per right key: 1.0
- Null key rows left / right: 0 / 0
- One-to-one holds: True

### games_to_player_play

- Status: `VERIFIED`
- games.csv to player_play.csv on `game_id` (one_to_many)
- Note: Use season_type to separate regular season from preseason and postseason.
- Left rows / distinct keys: 1,002 / 1,002
- Right rows / distinct keys: 314,197 / 1,001
- Matched keys: 1,001
- Unmatched left / right: 1 / 0
- Left match rate, all seasons: 99.90%
- Rows per right key: 313.8831
- Null key rows left / right: 0 / 0

### player_play_to_game_tracking_2023

- Status: `VERIFIED`
- player_play.csv to game_tracking_2023.csv on `game_id, play_id, nfl_id` (one_to_many)
- Note: Tracking grain adds time. Many player-play rows may have no 2023 frames.
- Left rows / distinct keys: 314,197 / 314,197
- Right rows / distinct keys: 3,665,443 / 50,911
- Matched keys: 50,462
- Unmatched left / right: 263,735 / 449
- Left match rate, all seasons: 16.06%
- Rows per right key: 71.9971
- Null key rows left / right: 0 / 0
- Season 2023 player-play keys matched: 50,462 / 50,755 (99.42%). The all-season rate counts plays from other seasons as misses.

### player_play_to_game_tracking_2024

- Status: `VERIFIED`
- player_play.csv to game_tracking_2024.csv on `game_id, play_id, nfl_id` (one_to_many)
- Note: Tracking grain adds time.
- Left rows / distinct keys: 314,197 / 314,197
- Right rows / distinct keys: 7,827,944 / 108,720
- Matched keys: 107,863
- Unmatched left / right: 206,334 / 857
- Left match rate, all seasons: 34.33%
- Rows per right key: 72.001
- Null key rows left / right: 0 / 0
- Season 2024 player-play keys matched: 107,863 / 108,524 (99.39%). The all-season rate counts plays from other seasons as misses.

### player_play_to_game_tracking_2025

- Status: `VERIFIED`
- player_play.csv to game_tracking_2025.csv on `game_id, play_id, nfl_id` (one_to_many)
- Note: Tracking grain adds time.
- Left rows / distinct keys: 314,197 / 314,197
- Right rows / distinct keys: 11,160,903 / 155,313
- Matched keys: 154,122
- Unmatched left / right: 160,075 / 1,191
- Left match rate, all seasons: 49.05%
- Rows per right key: 71.8607
- Null key rows left / right: 0 / 0
- Season 2025 player-play keys matched: 154,122 / 154,918 (99.49%). The all-season rate counts plays from other seasons as misses.

## Safe vocabularies

Low-cardinality labels only. Names, birth dates, and play text are omitted.

### players.csv

- `draft_year` (exact): 2024 (177), 2025 (173), 2023 (160)
- `nfl_position` (exact): WR (106), CB (60), G (51), T (50), DT (47), TE (42), DE (36), OLB (30), SS (28), FS (25), C (20), DB (5), NT (5), ILB (2), FB (1), MLB (1), RB (1)
- `college_conference` (exact): Southeastern Conference (142), Big Ten Conference (96), Atlantic Coast Conference (81), Big Twelve Conference (71), Pacific Twelve Conference (44), American Athletic Conference (14), Independent (14), Mountain West Conference (10), Mid-American Conference (8), Conference USA (6), Missouri Valley Football Conference (6), Sun Belt Conference (6), Southwestern Athletic Conference (3), Patriot League (2), Big South - Ohio Valley Conference (1), Great Lakes Intercollegiate Athletic Conference (1), Ivy League (1), Mid-Eastern Athletic Conference (1), Southern Conference (1), Southland Conference (1), United Athletic Conference (1)
- `draft_round` (exact): null (127), 5 (62), 2 (59), 3 (59), 4 (59), 7 (56), 6 (50), 1 (38)

### combine_results.csv

- `draft_year` (exact): 2024 (177), 2025 (173), 2023 (160)
- `combine_position` (exact): DB (122), OL (121), DL (118), WR (107), TE (42)

### combine_tracking.csv

- `draft_year` (exact): 2025 (179,277), 2024 (147,815), 2023 (136,097)
- `entity_type` (exact): PLAYER (431,094), BALL (32,095)
- `drill_type` (exact): SKILL_DRILLS_WR (120,383), SKILL_DRILLS_DB (94,623), SKILL_DRILLS_DL (77,428), SKILL_DRILLS_OL (61,129), FORTY_YARD_DASH (41,500), SKILL_DRILLS_TE (37,222), THREE_CONE_DRILL (15,951), SHORT_SHUTTLE (11,690), SKILL_DRILLS_LB (3,263)
- `drill_name` (exact): FORTY_YARD_DASH (41,500), GAUNTLET_DRILL (38,228), BACK_PEDAL_AND_TRANSITION_45_DEGREE_REACTION (21,569), FIVE_YARD_WAVE_DRILL_SLIDE_AND_SHUFFLE (18,087), THREE_CONE_DRILL (15,951), FRONT_START_WAVE_DRILL_AND_LATERAL_REACTION (12,845), OVER_SHOULDER_ADJUST (12,149), LINE_DRILL (11,895), FOUR_BAG_AGILITY_DRILL (11,709), SHORT_SHUTTLE (11,690), PASS_RUSH_DROP (10,752), POST_CORNER_ROUTE_RIGHT (10,517), PASS_RUSH_DRILL (10,285), W_DRILL (10,214), DAGGER_ROUTE_LEFT (9,917), GO_ROUTE_RIGHT (9,843), SLOT_SAIL_ROUTE_RIGHT (9,524), TERYL_AUSTIN_DRILL_2 (9,514), BOX_DRILL (9,439), COMEBACK_ROUTE_RIGHT (9,266), RUN_THE_HOOP_DRILL (9,120), SHORT_ZONE_BREAKS (9,044), SLOT_STRIKE_ROUTE_LEFT (8,457), BACK_PEDAL_AND_90_DEGREE_BREAK_TO_BALL (8,422), RUN_AND_CLUB_DRILL (8,180), SCREEN_DRILL (8,031), CURL_ROUTE_RIGHT (7,993), TERYL_AUSTIN_DRILL_1 (7,765), PASS_PRO-MIRROR_DRILL (7,020), BODY_CONTROL_DRILL (6,611), BACK_PEDAL_AND_REACT (6,505), CORNER_ROUTE (6,467), RED_ZONE_FADE_RIGHT (6,256), SPEED_OUT_ROUTE_LEFT (5,619), SLANT_ROUTE_LEFT (5,320), CIRCUS_ROUTE_LEFT (4,739), OL_PULL_DRILL_LONG_PULL_RIGHT (4,720), OL_PULL_DRILL_FOLD_BLOCK_RIGHT (4,706), OL_PULL_DRILL_DEEP_SHORT_PULL_LEFT (4,412), POST_CORNER_ROUTE_LEFT (4,289), HOOK_ROUTE_RIGHT (3,986), IN_ROUTE_LEFT (3,842), LINE (3,552), PASS_PRO_MIRROR_DRILL (3,401), WHEEL_ROUTE_LEFT (3,323), FLAT_ROUTE_LEFT (3,066), SHORT_ZONE_BREAK_FLAT_WHEEL (2,374), BLOCK_EXPLOSION (2,330), END_ZONE_FADE_RIGHT (2,290), SPEED_OUT_LEFT (1,675), SHORT_ZONE_BREAK_INSIDE (1,534), SHORT_ZONE_BREAK_FORWARD (1,256), OVER_THE_SHOULDER_ADJUST (762), WAVE_DRILL (477), SHUFFLE_SPRINT_AND_COD_DRILL (386), FOUR_BAG_SHUFFLE_DRILL (365)
- `attempt` (exact): 1 (247,474), 2 (75,934), 3 (23,012), 7 (14,697), 6 (14,237), 5 (14,046), 4 (13,486), 8 (12,616), 10 (11,056), 9 (10,527), 11 (8,639), 12 (6,335), 13 (4,980), 14 (3,572), 15 (1,836), 16 (668), 17 (74)

### player_play.csv

- `team_abbr` (exact): HOU (17,362), ARI (14,014), PIT (12,663), CHI (12,642), NE (11,862), TEN (11,798), LAC (11,164), NYG (10,829), GB (10,499), TB (10,447), IND (10,310), DAL (10,292), JAX (10,180), SEA (10,105), SF (9,873), BUF (9,859), LA (9,452), PHI (9,112), CLE (8,721), LV (8,669), WAS (8,462), DET (8,333), KC (8,333), CIN (8,161), NO (8,004), ATL (7,728), CAR (7,171), MIA (7,035), LAR (6,965), NYJ (6,583), MIN (5,895), DEN (5,881), BAL (5,793)
- `lined_up_position` (exact): G (48,507), T (42,851), EDGE (38,398), CB (35,017), INTERIOR_LINE (30,301), WR (28,077), HIGH_SAFETY (25,608), SLOT_WR (18,755), C (14,959), SLOT_CB (14,537), TE (6,803), OLB (6,362), MLB (1,824), null (1,383), RB (320), BOX_SAFETY (266), FB (228), EXTRA_OL (1)
- `quarter` (exact): 2 (87,953), 4 (87,462), 3 (69,657), 1 (67,688), 5 (1,437)
- `down` (exact): 1 (130,667), 2 (103,495), 3 (71,072), 4 (8,002), 0 (961)
- `possession_team` (exact): HOU (14,686), PIT (13,608), SEA (13,587), DAL (13,091), TEN (12,515), CHI (12,077), NE (12,043), LV (11,361), ARI (11,263), BUF (10,299), CLE (10,026), TB (9,923), NO (9,922), LAC (9,907), JAX (9,497), SF (9,374), NYG (9,108), IND (8,843), MIN (8,348), ATL (8,253), GB (8,193), MIA (8,176), PHI (8,025), CAR (7,940), CIN (7,896), DET (7,825), DEN (7,781), WAS (7,510), BAL (7,195), KC (7,139), NYJ (6,888), LA (6,535), LAR (5,363)
- `yardline_side` (exact): HOU (12,713), ARI (12,130), TEN (11,556), CHI (11,329), PIT (11,219), NE (11,035), SEA (10,480), IND (10,468), JAX (10,169), LAC (10,045), DAL (9,862), TB (9,744), SF (9,686), BUF (9,652), GB (9,627), NYG (9,620), LV (9,397), CLE (9,239), WAS (9,057), PHI (9,010), NO (8,893), DET (8,803), CIN (8,690), KC (8,546), CAR (8,467), ATL (8,457), NYJ (8,203), BAL (8,025), MIN (7,881), DEN (7,690), MIA (7,623), LA (6,717), LAR (6,062), null (4,102)
- `play_direction` (exact): left (157,872), right (156,275), null (50)
- `offense_formation` (exact): SHOTGUN (182,052), SINGLEBACK (69,220), EMPTY (22,754), I_FORM (16,406), PISTOL (14,880), null (5,335), JUMBO (2,708), WILDCAT (842)
- `receiver_alignment` (exact): 2x2 (130,055), 3x1 (126,352), 2x1 (27,989), 3x2 (21,103), null (4,597), 4x1 (1,974), 1x1 (1,100), 0x0 (643), 3x0 (173), 4x0 (136), 2x0 (46), 3x3 (14), 5x2 (6), 4x2 (4), 4x3 (4), 1x0 (1)
- `pass_result` (exact): C (115,903),  (103,636), I (65,187), S (13,888), R (11,326), IN (4,257)
- `play_nullified_by_penalty` (exact): N (301,707), Y (12,490)
- `team_coverage_man_zone` (exact): ZONE_COVERAGE (197,851), MAN_COVERAGE (77,427), null (38,919)
- `team_coverage_type` (exact): COVER_3_ZONE (97,938), COVER_1_MAN (56,381), COVER_4_ZONE (43,685), null (38,919), COVER_2_ZONE (32,999), COVER_6_ZONE (22,596), COVER_0_MAN (18,179), COVER_2_MAN (2,867), PREVENT (633)
- `in_motion_at_ball_snap` (exact): null (158,231), False (152,549), True (3,417)
- `target` (exact): False (304,355), True (9,842)
- `fumble` (exact): null (314,124), 1 (73)
- `fumble_lost` (exact): null (314,124), 0 (44), 1 (29)
- `route_ran` (exact): null (260,889), GO (9,715), HITCH (8,816), CROSS (6,756), IN (5,582), OUT (5,179), POST (4,865), CORNER (4,232), SLANT (3,413), FLAT (3,287), SCREEN (1,321), WHEEL (83), ANGLE (59)
- `extended_sack_allowed` (exact): null (253,394), 0.0 (60,681), 1.0 (87), 0.5 (35)
- `pass_rushers_encountered` (exact): null (253,394), 1 (56,508), 0 (2,775), 2 (1,518), 3 (2)
- `pressure_allowed` (exact): null (253,394), False (55,829), True (4,974)
- `sack_allowed` (exact): null (253,394), 0.0 (60,143), 1.0 (512), 0.5 (148)
- `quick_pressure` (exact): null (310,434), False (2,546), True (1,217)
- `unblocked_pressure` (exact): null (227,359), False (86,342), True (496)
- `blitzing` (exact): False (163,754), null (113,470), True (36,973)
- `sack` (exact): null (227,362), 0.0 (86,282), 1.0 (437), 0.5 (116)
- `tackle` (exact): null (302,301), 1 (7,375), 0 (4,520), 2 (1)
- `assist` (exact): null (302,301), 0 (7,379), 1 (4,517)
- `caused_forced_fumble` (exact): null (302,301), 0 (11,751), 1 (145)
- `recovered_fumble` (exact): null (311,983), False (2,108), True (106)
- `tackle_for_loss` (exact): null (302,301), False (10,915), True (981)
- `coverage_assignment` (exact): null (241,545), NO_ASSIGNMENT (29,442), MAN (10,745), CURL_FLAT_LEFT (2,988), DEEP_THIRD_RIGHT (2,859), CURL_FLAT_RIGHT (2,781), DEEP_THIRD_MIDDLE (2,655), DEEP_THIRD_LEFT (2,065), QUARTERS_OUTSIDE_RIGHT (2,042), QUARTERS_INSIDE_LEFT (2,036), QUARTERS_INSIDE_RIGHT (1,771), FLAT_RIGHT (1,718), DEEP_HALF_LEFT (1,692), DEEP_HALF_RIGHT (1,481), DEEP_FREE (1,469), HOOK_CURL_LEFT (1,403), FLAT_LEFT (1,361), HOOK_CURL_RIGHT (1,358), QUARTERS_OUTSIDE_LEFT (1,335), HOLE (1,274), PREVENT (177)
- `coverage_assignment_at_snap` (exact): null (242,072), NO_ASSIGNMENT (29,153), MAN (10,744), CURL_FLAT_LEFT (3,098), CURL_FLAT_RIGHT (2,929), DEEP_THIRD_RIGHT (2,857), DEEP_THIRD_MIDDLE (2,650), QUARTERS_INSIDE_LEFT (2,355), QUARTERS_OUTSIDE_RIGHT (2,301), QUARTERS_INSIDE_RIGHT (2,132), DEEP_THIRD_LEFT (2,011), DEEP_HALF_LEFT (1,563), FLAT_RIGHT (1,546), QUARTERS_OUTSIDE_LEFT (1,418), DEEP_HALF_RIGHT (1,340), DEEP_FREE (1,297), FLAT_LEFT (1,172), HOOK_CURL_LEFT (1,151), HOOK_CURL_RIGHT (1,151), HOLE (1,071), PREVENT (186)

### games.csv

- `season` (exact): 2023 (334), 2024 (334), 2025 (334)
- `season_type` (exact): REG (816), PRE (147), POST (39)
- `week` (exact): 1 (96), 2 (96), 3 (96), 4 (48), 15 (48), 16 (48), 17 (48), 18 (48), 8 (45), 13 (45), 6 (44), 7 (43), 9 (43), 11 (43), 12 (43), 5 (42), 10 (42), 14 (42), 19 (18), 20 (12), 21 (6), 0 (3), 23 (3)
- `home_team_abbr` (exact): PHI (35), BUF (34), DET (34), KC (34), BAL (33), CHI (33), NE (33), DEN (32), HOU (32), SEA (32), SF (32), TB (32), CAR (31), CLE (31), DAL (31), JAX (31), PIT (31), ARI (30), ATL (30), CIN (30), GB (30), IND (30), LAC (30), LV (30), MIA (30), MIN (30), NO (30), NYG (30), NYJ (30), TEN (30), WAS (30), LA (21), LAR (10)
- `visitor_team_abbr` (exact): HOU (35), GB (34), BUF (33), KC (33), LAC (33), SF (33), WAS (33), PIT (32), BAL (31), CLE (31), DEN (31), DET (31), MIA (31), MIN (31), NE (31), NYJ (31), PHI (31), SEA (31), TB (31), ARI (30), ATL (30), CAR (30), CHI (30), CIN (30), DAL (30), IND (30), JAX (30), LV (30), NO (30), NYG (30), TEN (30), LA (22), LAR (13)

### player_career_successes.csv

- `ap_all_pro_1st_team` (exact): 0 (504), 1 (6)
- `ap_all_pro_2nd_team` (exact): 0 (508), 1 (2)
- `pro_bowl_original_ballot` (exact): 0 (499), 1 (8), 2 (3)

### game_tracking_2023.csv

- `event` (exact): null (3,422,066), ball_snap (50,813), pass_forward (31,422), tackle (29,011), first_contact (28,345), pass_arrived (23,967), pass_outcome_caught (18,845), handoff (14,053), pass_outcome_incomplete (10,862), play_action (8,274), out_of_bounds (6,082), autoevent_passinterrupted (4,237), run (2,899), qb_sack (2,104), man_in_motion (1,827), line_set (1,610), play_submit (1,264), touchdown (1,174), dropped_pass (807), pass_outcome_interception (754), pass_outcome_touchdown (646), pass_tipped (561), fumble (496), qb_kneel (493), qb_slide (419), shift (397), fumble_offense_recovered (316), fumble_defense_recovered (304), qb_sneak (293), qb_strip_sack (249), lateral (151), pass_shovel (134), snap_direct (108), autoevent_playaction (96), two_point_conversion (91), qb_spike (77), penalty_flag (52), run_attempt (41), touchback (39), huddle_break_offense (25), huddle_start_offense (15), safety (10), penalty_accepted (6), penalty_declined (6), field_goal_attempt (2)

### game_tracking_2024.csv

- `event` (exact): null (7,306,249), ball_snap (108,626), pass_forward (64,826), first_contact (64,745), tackle (64,072), pass_arrived (48,877), pass_outcome_caught (39,397), handoff (31,977), pass_outcome_incomplete (22,030), play_action (17,841), out_of_bounds (12,225), autoevent_passinterrupted (9,302), run (6,177), qb_sack (4,386), man_in_motion (3,054), line_set (2,942), play_submit (2,648), touchdown (2,604), autoevent_playaction (2,348), dropped_pass (1,718), pass_outcome_touchdown (1,451), pass_outcome_interception (1,369), fumble (1,309), pass_tipped (1,106), qb_kneel (1,018), fumble_offense_recovered (787), qb_slide (783), qb_sneak (743), fumble_defense_recovered (727), run_attempt (659), lateral (494), qb_strip_sack (480), pass_shovel (289), qb_spike (180), snap_direct (122), touchback (110), two_point_conversion (103), penalty_flag (92), huddle_break_offense (22), safety (21), huddle_start_offense (13), penalty_accepted (13), kick_recovered (4), penalty_declined (2), punt_fake (1), punt_land (1), two_point_play (1)

### game_tracking_2025.csv

- `event` (exact): null (10,425,238), ball_snap (154,839), first_contact (91,278), pass_forward (91,231), tackle (91,186), pass_arrived (68,478), pass_outcome_caught (54,929), handoff (46,564), pass_outcome_incomplete (31,977), play_action (25,740), out_of_bounds (16,484), autoevent_passinterrupted (11,209), run (7,513), qb_sack (6,039), man_in_motion (5,653), line_set (4,207), touchdown (4,016), play_submit (3,869), dropped_pass (2,971), pass_outcome_touchdown (2,178), pass_outcome_interception (2,141), pass_tipped (1,984), qb_kneel (1,591), fumble (1,540), qb_slide (1,158), qb_sneak (1,073), fumble_defense_recovered (1,001), fumble_offense_recovered (956), lateral (701), qb_strip_sack (682), run_attempt (580), snap_direct (450), pass_shovel (334), qb_spike (307), touchback (232), penalty_flag (225), two_point_conversion (210), safety (43), huddle_break_offense (34), shift (26), penalty_accepted (20), huddle_start_offense (11), penalty_declined (5)
