# RouteDNA — Provisional data dictionary and schema audit guide

**Status: STARTER / UNVERIFIED COLUMN-LEVEL DICTIONARY — updated 2026-11-22**

This document is intentionally a *research scaffold*, not a verified field-by-field dump of the Kaggle CSVs. The exact 2027 field names, types, join keys, units, and valid values **must be observed from the local Kaggle files** before implementation. Do not copy the 2019-2026 Big Data Bowl schemas into 2027 code without checking. When local data is available, generate `docs/data_dictionary.md` automatically and preserve this starter as a checklist.

Competition: https://www.kaggle.com/competitions/nfl-big-data-bowl-2027

## Inventory and anticipated role

| File | Expected grain / analysis role | Priority |
|---|---|---|
| `players.csv` | One record per prospect; WR filter, identifiers, draft cohort, prospect metadata. **Verify unique key.** | First |
| `combine_results.csv` | Conventional Combine measurements per prospect; may have different missingness across tests; verify grain. | First |
| `combine_tracking.csv` | One athlete-drill-attempt-frame record; drill-specific motion, compare x/y to reported distance and speed; verify actual attempt keys. | First |
| `player_play.csv` | One player-play record; NFL route family, route running indicator, separation, and contexts **where columns exist and have meaningful values**. | First |
| `games.csv` | One game; season, game type, schedule metadata; filter regular-season plays. | First |
| `player_career_successes.csv` | One player; exposure/career-success context, not necessarily a fair performance label. | First |
| `game_tracking_2023.csv` | One player-game-play-frame, 2023; route motion if usable frame events exist. | Later |
| `game_tracking_2024.csv` | One player-game-play-frame, 2024; route motion. | Later |
| `game_tracking_2025.csv` | One player-game-play-frame, 2025; route motion; potentially ~1 GB file. | Later |

Public project documentation reports ~510 total prospects, ~107 WR prospects, 6,310 Combine drill attempts, and ~2.3 GB total CSV size. These are **public audit estimates**; verify counts, file versions, and filters locally.

## Candidate schema checks (not guaranteed exact column names)

| Semantic concept | Typical candidates to search | Validation and caveat |
|---|---|---|
| Player ID | `nflId`, `nfl_id`, `playerId` | Confirm same semantics across player and tracking files; never assume string/int types align. |
| Draft class/year | `draftYear`, `combineYear`, `season`, similar | Distinguish Combine cohort from NFL game season. |
| WR position | `position`, `positionAbbr`, `displayName` | Confirm `WR` encoding; avoid join duplicates. |
| Drill/attempt ID | `drill`, `drillName`, `rep`, `attempt`, `drillId` | Drill aliases may change by year; verify identifiers before segmentation. |
| Combine coordinates | `x`, `y` | Confirm yards/coordinate frame; test ranges and axes; read competition documentation. |
| Velocity, acceleration | `s`, `a`, `dis`, `dir` | Verify units; compare with finite differences; `dir` != body orientation. |
| Time/frame | `frameId`, `frame_id`, `time`, `timestamp` | Determine frame-to-seconds conversion and dropped/repeated frames. |
| Game keys | `gameId`, `playId`, `nflId` | Candidate composite tracking key; verify actual 2027 naming. |
| Route assignment | `routeRan`, `wasRunningRoute` | Confirm source, route taxonomy, and availability; not present on every play. |
| Separation | `separation`, `receiverSeparation`, similar | Missingness, units, measurement time, and eligibility are essential. |
| Game type | `gameType`, `season`, `week` | Only regular season is target; confirm codes and null handling. |
| Snap/throw events | `event`, `frameType` | Derive timing only if events are present and reliable. |

Candidate route families: breaking `IN`, `OUT`, `CROSS`, `POST`, `CORNER`, `SLANT`; vertical control `GO`. These are examples from prior published 2027 experiments, **not a confirmed enumeration of your local data**. Retain an unmapped/unknown category until data-driven vocabulary audit is complete.

## Suggested field-level generated dictionary schema

The profiler should create a row for **each observed column** with:

| Field | Explanation |
|---|---|
| `file` | Exact filename |
| `column` | Exact column name (case-sensitive) |
| `dtype` | Actual observed/inferred type |
| `rows_observed` | Exact or sampled, clearly labeled |
| `null_count` / `null_pct` | Sampled or full |
| `n_unique` | Exact or sampled |
| `description` | Semantics, with `verified / inferred / unknown` |
| `units` | `yards`, `yards/s`, `degrees`, `count`, etc., verified or unknown |
| `role` | `key / feature / target / filter / context / ignore-pending-review` |
| `quality_flags` | Unit concerns, duplicates, missingness, spurious values |
| `join_notes` | Verified key mapping and cardinality |
| `lineage` | Official docs/local field observation/manual notes |

## Expected relationships (validate before coding)

```text
players [prospect key] 1 --- ? combine_results [prospect key]
players [prospect key] 1 --- M combine_tracking [prospect key + drill + attempt + frame]
players [prospect key] 1 --- M player_play [game + play + prospect key]
games   [game key]    1 --- M player_play [game key + play key + prospect key]
player_play [game + play + prospect key] 1 --- M game_tracking_YEAR [game + play + prospect + frame]
players [prospect key] 1 --- ? player_career_successes [prospect key]
```

`?` means not guaranteed one-to-one, and `M` indicates many. Actual key names and grain to be discovered. Test uniqueness, match rate, duplicates, null IDs, and whether a player-play record can have multiple routes or tracking segments. Do not join tables blindly: many-to-many merges could silently inflate routes and outcomes.

## Minimum EDA / validation outputs

1. File inventory: present, size, rows, exact headers, types, nulls, duplicate samples.
2. WR cohort: per draft year, verified join counts, number of players with any NFL route observations.
3. Combine drill catalog: exact names, year distribution, distinct WRs, attempts, frame count distributions, available source and derived units.
4. NFL route catalog: actual vocabulary, valid target coverage, game-type filter, receiver route opportunities, exposure distribution.
5. Matched cohort: distinct prospects with Combine drill **and** corresponding NFL route-family label; exclude impossible/sparse pairs.
6. Quality warnings: resampling, inconsistent frame cadence, alias drift, unrealistic speed/accel, differing observation years.
7. Proposed initial model targets: route-adjusted separation and matched NFL movement (distinct questions), with missingness and reliability assessment.

## Research safeguards

- Split by player (and consider held-out draft year), not by tracking frame or play; the effective sample size for prospect evaluation is the number of distinct prospects.
- For pre-draft predictions use **Combine-only input features**. NFL routes, post-draft outcomes and player career metrics may serve as labels/validation but not pre-draft input.
- Draft selection may be used as a *separately reported* evaluation comparator, not as a raw athletic attribute.
- Avoid measuring a break as the minimum speed anywhere in a whole route; isolate comparable phase windows and route geometry.
- At 10 Hz, derivatives are noisy; check smoothing and sensitivity to sample intervals. `dis` can be cross-checked against path length from x/y. Use orientation and direction appropriately.
- Do not infer complete defender positions, cognitive route-reading, foot placement, or exact body lean from this dataset.
- Report player counts, route opportunities, uncertainty, and null findings.
- License/competition terms: accept rules; do not commit or publicly redistribute competition CSVs, tracking excerpts, or row-level data without authorization. Keep API tokens out of version control.

## Source and provenance notes

- Official competition and requirements: https://www.kaggle.com/competitions/nfl-big-data-bowl-2027 and https://www.kaggle.com/competitions/nfl-big-data-bowl-2027/overview/submission-requirements
- Public file inventory / sizes, **third-party report**: https://github.com/Abdelhaleem1/nfl-big-data-bowl-2027-docs
- Public dataset audit / data quirks, **third-party report**: https://github.com/bansal1600/kaggle-NFL-big-data-2027
- Public WR route-matched experiment and null results, **third-party report**: https://github.com/D3v1n04/nfl-combine-movement-to-nfl-outcomes

**This file is not the final data dictionary. The final dictionary should be generated from the actual user-downloaded CSVs, then supplemented with human-confirmed semantics and units.**
