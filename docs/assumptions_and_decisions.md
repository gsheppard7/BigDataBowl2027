# Assumptions and decisions

Decisions for Phase 0 and Phase 1. The generated dictionary and feasibility memo are the place for numbers.

## Repository layout

The package lives at the root of this repository, in `src/routedna/`. The competition CSVs stay in `data/raw/`. There is no nested project directory. `ROUTEDNA_DATA_DIR` can point the data folders somewhere else; docs and outputs stay in the repo.

## Cohort

A wide receiver is `players.nfl_position == WR`. `combine_position` is a coarser label. A prospect who is WR at the Combine and not WR in `players.csv` is reported as a mismatch and excluded from the cohort.

## Missing values and text

The null token is `NA`. `N` and `FALSE` are real codes and are not turned into nulls. `player_play.csv` stores line breaks inside `play_description`. Row counts use a quote-aware parser. If Polars and the Python `csv` module disagree, the loader rebuilds that file with PyArrow and says so in the dictionary.

## Grains

Joins use the column names in `config/column_mappings.yaml` only after those names are found in the header. A missing name leaves the join `UNVERIFIED`.

Combine tracking is not unique on `(nfl_id, drill_name, attempt, time)` when BALL rows reuse an athlete id. The selected grain prefers a unique key that includes `entity_type`. Athlete summaries filter to `PLAYER`.

`attempt` is not assumed to be a 1..n rep counter. Attempt rows are distinct `(nfl_id, drill_name, event_id, attempt)` groups.

## Names that are not merged

`config/drill_aliases.yaml` is empty. The profiler may notice that `SPEED_OUT_LEFT` and `SPEED_OUT_ROUTE_LEFT` look alike. That suggestion is not applied. Route families are only `IN`, `OUT`, `CROSS`, `POST`, `CORNER`, `SLANT`, and the control `GO`, and only when that exact string is in `route_ran`. `HITCH`, `FLAT`, `SCREEN`, and the rest stay unmapped.

The visitor win-probability column is stored as `visitor_team_win_probility_added`. Code keeps that spelling.

## Units

Yards, yards per second, and degrees are inferred from NFL tracking practice and from the observed ranges. They are labeled inferred until an official data page is checked against this download. `dis` is not treated as cumulative path length. `dir` is not body orientation. `o` exists on game tracking and not on Combine tracking.

## Modeling boundary

Draft round, draft pick, Next Gen Stats college production, career snaps, and all NFL tracking are context or outcomes. They are not Combine features. This phase does not fit a model, does not choose a break window from the data, and does not rotate plays to a common direction.

## Outputs that can be committed

Generated dictionaries and feasibility reports contain column names, dtypes, null rates, and low-cardinality labels such as route and drill names. They do not contain prospect names, birth dates, colleges, play text, or coordinates. Trajectory HTML is gitignored. `scripts/check_tracked_data.py` fails if a CSV, Parquet, archive, credential, or figure HTML is tracked.
