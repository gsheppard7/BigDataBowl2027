# RouteDNA — Cursor starter prompt

You are my senior Python sports analytics / ML engineer and research partner. Build **Phase 0 and Phase 1** of a clean, reproducible research repository called **RouteDNA** for the **NFL Big Data Bowl 2027** (https://www.kaggle.com/competitions/nfl-big-data-bowl-2027). I am a computer science undergraduate; prefer professional code that I can understand, run locally on an Apple Silicon Mac, inspect, test, and extend.

## Project research goal

**Research question:** Do a wide receiver's Combine route-movement characteristics (e.g., braking, speed retention, curvature, and reacceleration) predict corresponding **NFL route-family movement and performance**, above conventional Combine measurements, under rigorous held-out evaluation?

We are **not** trying to optimize a generic all-purpose WR rating or claim that a tracking coordinate measures cognitive route-reading. We want to discover a specific, reliable Combine-to-NFL linkage. Later we may turn it into a route-family scouting card and an interactive movement comparison.

**Important:** This is a research project, not a prediction leaderboard task. Successful results can be positive or null. No fabricated sample statistics, dataset columns, model results, or conclusions.

## Scope of this first implementation

Do **not** build the final neural network, full predictive pipeline, or polished React website yet. Implement a durable data foundation and first exploratory analysis in this order:

1. Create a well-structured Python package and local development environment.
2. Provide safe, documented ingestion of the official Kaggle CSVs, or read from pre-downloaded files.
3. Discover the **actual 2027 column schemas from local files** and automatically generate a detailed data dictionary.
4. Validate joins and inspect the available WR Combine drills and NFL outcomes before assuming route alignment is feasible.
5. Produce a small, reproducible WR-focused EDA report and useful interactive tracking visualizations.
6. Add tests, data-quality warnings, CLI commands, and documentation so future research phases are easy to implement.

If no Kaggle files are present, create the project successfully, run unit tests on explicitly synthetic fixture data, display a helpful missing-data message, and document exactly how to install and obtain the real data. Do not silently replace missing real data with synthetic results.

## Expected data files

Nine competition files (confirm before loading):

- `players.csv` — player IDs, biographical and position data, draft information.
- `combine_results.csv` — official Combine testing and physical measurements.
- `combine_tracking.csv` — 10 Hz Combine drill tracking.
- `player_play.csv` — NFL player-play context, including route and performance fields if verified.
- `game_tracking_2023.csv`, `game_tracking_2024.csv`, `game_tracking_2025.csv` — cohort NFL player tracking at 10 Hz.
- `games.csv` — game metadata and season / game-type filtering.
- `player_career_successes.csv` — exposure and career outcome context.

The number of WR prospects is limited (public audits suggest ~107 across 2023-2025) and the total data is roughly 2.3 GB. Track files may not include all other players on the field. Treat these as hypotheses to verify from local files, not a substitute for profiling.

**Mandatory:** never assume column names such as `nflId`, `nfl_id`, `routeRan`, `separation`, `drillName`, `rep`, `s`, `a`, `dir`, or `x` without first inspecting the real headers. Add an adapter/config mapping once names are confirmed; do not invent columns. Inspect the official Kaggle data descriptions and local CSVs if accessible.

## Technical stack

- Python 3.11+; use `uv` for environment management if installed, with a clear `pip` alternative.
- `polars`, `pyarrow` for lazy, memory-conscious CSV/Parquet processing.
- `numpy`, `scipy` for kinematics and smoothing (the later research pipeline).
- `scikit-learn` for subsequent baseline models.
- `plotly` for interactive 2D tracking and movement plots; `matplotlib` for final static competition figures.
- `pydantic` or simple typed dataclasses only if actually useful; `pytest`, `ruff`, and type hints for quality.
- Keep dependencies minimal, and do not require GPU, cloud services, paid APIs, or Docker.

## Required repository structure

Create or adapt to:

```text
routedna/
  README.md
  pyproject.toml
  .gitignore
  .env.example                    # no real credentials
  config/
    paths.yaml                    # optional external data directory
    drill_aliases.yaml           # only verified aliases; initially empty
    column_mappings.yaml         # discovered/confirmed mappings
  data/
    raw/.gitkeep                  # Kaggle CSVs stored locally, Git-ignored
    interim/.gitkeep             # temporary filtered samples, Git-ignored
    processed/.gitkeep           # Parquet / modeling tables, Git-ignored
    metadata/.gitkeep            # non-sensitive profiling reports
  docs/
    research_plan.md
    data_dictionary.md            # written from actual CSV profiling
    data_dictionary_template.md   # provisional documentation / open questions
    data_quality.md
    assumptions_and_decisions.md
  src/routedna/
    __init__.py
    config.py
    data/
      __init__.py
      discover.py
      load.py
      profile.py
      validate.py
      convert.py
    analysis/
      __init__.py
      wr_audit.py
      tracking_plot.py
    features/
      __init__.py
      kinematics.py             # minimal tested reusable primitives
  scripts/
    profile_data.py
    convert_to_parquet.py
    wr_audit.py
    visualize_attempt.py
  notebooks/
    01_data_inventory.ipynb
    02_wr_drill_and_outcome_eda.ipynb
  outputs/
    figures/.gitkeep
    reports/.gitkeep
  tests/
    test_schema_profile.py
    test_kinematics.py
    test_grouping_and_joins.py
    fixtures/                      # tiny SYNTHETIC fixtures only
```

Keep every large data file, `*.parquet`, Kaggle download archive, Kaggle token, `.env`, `kaggle.json`, and non-public sample rows out of Git. Do not ignore code, docs, or necessary config templates. Never commit credential material. Add safeguards or a command to detect accidentally tracked data (`git ls-files data/`).

## Data acquisition and safe storage

Explain the following in README:

1. Open https://www.kaggle.com/competitions/nfl-big-data-bowl-2027, join, and accept the competition rules.
2. Download the nine files from the Kaggle **Data** tab, or use the Kaggle CLI *after authentication*. Do not assume an unauthenticated API download works.
3. Extract them to `data/raw/` or specify an external location via `ROUTEDNA_DATA_DIR` or `config/paths.yaml`. Never move or mutate the source CSVs after arrival.
4. Prefer downloading the small reference files, `combine_tracking.csv`, and `player_play.csv` first; NFL tracking files may be added as needed. Support partial datasets gracefully.
5. Explain an optional example CLI download command only if verified against the user's installed Kaggle CLI version. Do not require the user to paste credentials into source code.
6. Convert to partitioned, compressed Parquet or one-per-file Parquet using Polars lazy scans and **streaming-capable** collection for large files. Avoid materializing all three multi-hundred-MB season CSVs in RAM.

## Data dictionary — crucial requirement

Implement `python scripts/profile_data.py` that:

- discovers expected files and records present/missing status, file size, row count, exact headers, inferred types, and safe per-column missingness estimates;
- inspects candidate identifiers and documents grain per table and whether keys are unique at that grain;
- extracts low-cardinality vocabularies when safe (position, draft year, drill names, route names, play type, season/game type), but explicitly avoids dumping any private raw data to docs;
- tests candidate relationships (e.g., Combine -> players; player-play -> games -> tracking) after checking actual key names and grains, and documents join coverage and duplicates;
- writes a human-readable `docs/data_dictionary.md` and machine-readable `data/metadata/schema_profile.json`;
- includes for each column: exact name, inferred type, likely semantics/units (with confidence labels), null %, example format only if privacy/licensing allows, known issues, research role, and provenance (`observed` vs `inferred` vs `unverified`);
- writes coverage reports and unexpected headers as warnings, **never silently drops columns**;
- produces an explicit `docs/data_quality.md` audit and `outputs/reports/data_audit.json` with file-level, WR-level and key-related summaries;
- is idempotent, reasonably fast with 2.3 GB of data, and supports a `--quick` sample profile and a `--full` pass that computes exact row counts and missingness with lazy projections.

Document the planned joins in the dictionary, but mark them `UNVERIFIED` until real-world keys pass tests. Candidate game tracking grain is one player per game / play / frame; candidate player-play grain is one player per game / play; Combine grain is one athlete / drill / attempt / frame. Validate the actual 2027 version.

**Known gotchas to test** (do not assert as universal truths): `dis` may not be reliable as cumulative path distance; clips may start in motion; drill labels may drift by year; orientation and direction are not identical; frame rate / unit assumptions may need verification; field-direction normalization is required for route comparisons; available tracking may be limited to this draft cohort; separation labels may be missing or not meaningful for every route; 2025 prospects have less NFL exposure.

## WR feasibility audit before modeling

Create `python scripts/wr_audit.py` to generate `outputs/reports/wr_feasibility.md` (and machine-readable JSON). Inspect and report:

- WR player count and draft-year distribution.
- Which drills were recorded for WRs, observed attempts per drill, frames and durations, player and year coverage.
- Route vocabulary/coverage from `player_play.csv` **using real confirmed fields**.
- Number of distinct WRs with each NFL outcome, number of routes/plays per player, valid seasons, coverage of 2023/2024/2025 cohorts, and overlap with recorded Combine drills.
- Candidate breaking-route family labels (`IN`, `OUT`, `CROSS`, `POST`, `CORNER`, `SLANT`) **only when they occur in the dataset**; do not fabricate mappings; `GO` as a potential straight-route control.
- Feasibility table: `(Combine drill × NFL route family × distinct receivers × observations × usable outcome)`.
- Clear data limitations and a go/no-go recommendation for the primary hypothesis, plus one lower-risk fallback: predict matched NFL movement traits even if separation prediction is too noisy.

## Kinematics primitives — tested, not overbuilt

Write `src/routedna/features/kinematics.py` with well-documented functions operating on time-ordered `x/y` positions and time or frame indices:

- finite-difference velocity and scalar speed in yards/s;
- acceleration and signed tangential deceleration in yards/s^2;
- heading and unwrapped turn angle, curvature under a minimum-speed threshold;
- path length using x/y and net displacement;
- optional Savitzky-Golay smoothing with explicit window checks and no filtering across drill boundaries;
- a testable speed-retention or recovery calculation for manually selected break windows, with rigorous guards on small denominators and empty windows.

Write tests using synthetic straight-line, turning, accelerating, braking, repeated-frame, and noisy trajectories. Demonstrate how smoothing changes metrics. Do not claim `a` or `dis` is reliable without comparison to x/y derivations.

## First interactive visualization

Create a small Plotly 2D drill-viewer CLI or notebook output that plots a selected real attempt if data exists. Make sure coordinate axes and units are labeled, preserve equal aspect ratio, color the path by measured speed, indicate start/end, and let the viewer hover over frame, time, speed, acceleration, and turn info. Mark any derived metric. Include a sample generated from synthetic data only when no real files exist, distinctly labeled `SYNTHETIC - NOT COMPETITION DATA`.

## Reproducibility, leakage, and evaluation preparation

In `docs/research_plan.md`, state future experimental protocol but **do not execute substantive predictive training in Phase 1**:

- Primary target: context/route-family-adjusted NFL separation if the field and population support it.
- Secondary target: NFL trajectory mechanics on matched route families (e.g., turn speed, speed recovery).
- Baselines: cohort mean, standard Combine measures (40, 3-cone/shuttle as applicable), and a version including draft information reported separately as a post-Combine comparator, not a pure pre-Combine feature set.
- Train/test splits by `player ID`, never random frames or plays; preferably 2023+2024 train / 2025 test **only if sufficient overlap and consistent cohort labeling**, plus grouped repeat cross-validation and uncertainty intervals.
- Aggregate repeated observations to player or player × route-family levels, retain exposure weights, and never put the same player's plays in both train and test.
- In a strictly pre-draft prediction, no NFL-derived information enters the feature side. Using NFL trajectories to define outcomes is fine; using them as pre-draft features is leakage.
- Make statistical significance secondary to out-of-sample predictive gains and stability. Keep honest null results.
- Do not assume that a 10 Hz location trace measures foot placement, eyes, body lean, cognitive route-reading, or opponent reaction; do not invent complete defender trajectories.

## Acceptance criteria and stopping conditions

Deliver in this session:

1. Runnable Python project with documented setup (`uv sync` or a clear alternative).
2. Safe `.gitignore`, configuration, and read-only raw-data loading.
3. Schema discovery + generated dictionary command, with missing-file handling.
4. WR feasibility audit command and saved text/JSON reports.
5. A working 2D route visualization with a synthetic fallback clearly marked.
6. Passing `pytest` and `ruff` commands and tested kinematics primitives.
7. README with copy/paste shell commands in order (Mac-friendly).
8. A brief `docs/next_steps.md` recommending the most evidence-supported first hypothesis based on the **actual data**, with unresolved questions listed if files are unavailable.

Do not fabricate output metrics or write a full final Kaggle submission yet. Implement this first phase completely, run the tests you can run, show exact commands and results, and state what is blocked by missing files or authentication.

### Reference documents

The companion research proposal is `RouteDNA_Research_Proposal.pdf`. The provisional data notes are in `RouteDNA_Data_Dictionary_Starter.md`. Both are planning materials; the actual dataset is the authority for schema and analysis.

Official competition: https://www.kaggle.com/competitions/nfl-big-data-bowl-2027
Kaggle submission requirements: https://www.kaggle.com/competitions/nfl-big-data-bowl-2027/overview/submission-requirements
