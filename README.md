# RouteDNA

RouteDNA asks whether a wide receiver's Combine route-movement traits — braking, speed retention, curvature, and reacceleration — predict the same receiver's NFL route-family movement and performance, above the usual Combine measurements.

This repository is the research codebase for RouteDNA. Phase 1 built the data dictionary, the receiver audit, and tested movement math. The next phase segments route breaks and fits the simple player-level baselines in `docs/research_plan.md`. It does not train a neural net.

The competition is the [NFL Big Data Bowl 2027](https://www.kaggle.com/competitions/nfl-big-data-bowl-2027). Official column names are whatever is in your local CSVs. `config/column_mappings.yaml` is a checklist the profiler re-reads; it is not a license to invent fields.

## Setup

From the repository root, with [uv](https://docs.astral.sh/uv/) installed:

```bash
uv sync
```

Without uv:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

Commands below use `uv run`. In the venv, drop that prefix.

## Get the data

The Kaggle CLI was not installed in the environment where this project was set up, so there is no download command here. Install and authenticate the CLI yourself if you want it; do not put a token in the repo.

1. Open https://www.kaggle.com/competitions/nfl-big-data-bowl-2027, join, and accept the rules.
2. On the Data tab, download the nine CSVs:
   - `players.csv`
   - `combine_results.csv`
   - `combine_tracking.csv`
   - `player_play.csv`
   - `games.csv`
   - `player_career_successes.csv`
   - `game_tracking_2023.csv`
   - `game_tracking_2024.csv`
   - `game_tracking_2025.csv`
3. Put them in `data/raw/`. Do not rename them and do not edit them. The loaders only read.
4. Optional: set `ROUTEDNA_DATA_DIR` to another directory that contains `raw/`, `interim/`, `processed/`, and `metadata/`. A relative path is resolved from the repo root. See `.env.example` and `config/paths.yaml`.

Missing files do not crash discovery. The dictionary lists them as missing, and the receiver audit writes a blocked memo instead of inventing counts. A plot falls back to a figure titled `SYNTHETIC - NOT COMPETITION DATA` only when `combine_tracking.csv` itself is absent.

## Commands

Run these from the repository root, in this order.

```bash
uv sync
uv run python scripts/check_tracked_data.py
uv run python scripts/profile_data.py --full
uv run python scripts/wr_audit.py
uv run python scripts/visualize_attempt.py
uv run python scripts/compare_sensors.py
uv run python scripts/segment_routes.py
uv run python scripts/choose_drill.py
uv run python scripts/fit_baselines.py
uv run python scripts/diagnose_null.py
uv run python scripts/match_routes.py
uv run python scripts/convert_to_parquet.py
uv run pytest
uv run ruff check src tests scripts
```

`--quick` profiles the smaller files in full and samples the first 200,000 rows of each game-tracking file. Use it while iterating. The dictionary you keep should come from `--full`.

Useful plot options:

```bash
uv run python scripts/visualize_attempt.py --drill-name DAGGER_ROUTE_LEFT
uv run python scripts/visualize_attempt.py --nfl-id NFL_ID --drill-name DAGGER_ROUTE_LEFT --attempt ATTEMPT
uv run python scripts/visualize_attempt.py --synthetic
```

The default attempt is deterministic: the lowest `nfl_id` among wide receivers on that drill, then the lowest attempt and `event_id`. Open `outputs/figures/combine_attempt.html` in a browser. The HTML is gitignored because it contains coordinates.

## Local viewer

A small Streamlit app browses the same reports, saved figures, docs, and Combine attempts in a browser:

```bash
uv sync --extra ui
uv run streamlit run scripts/view_outputs.py
```

Then open the URL Streamlit prints (usually http://localhost:8501). Start with **Player**: pick a receiver by name, a Combine drill or an NFL POST/GO play, and see the path plus the four movement traits and their cohort percentiles. That view is not a single skill grade. The other sections are Overview, Reports, Figures, Attempt plot, and Docs.

`convert_to_parquet.py` writes `data/processed/*.parquet`. Game-tracking Parquet files add `tracking_season` from the file name. That column is not in the CSV.

## What the scripts write

| Command | Output |
| --- | --- |
| `profile_data.py` | `docs/data_dictionary.md`, `docs/data_quality.md`, `data/metadata/schema_profile.json`, `outputs/reports/data_audit.json` |
| `wr_audit.py` | `outputs/reports/wr_feasibility.md`, `outputs/reports/wr_feasibility.json`, `docs/next_steps.md` |
| `visualize_attempt.py` | `outputs/figures/combine_attempt.html` or `synthetic_attempt.html` |
| `compare_sensors.py` | `outputs/reports/sensor_qc.md` |
| `segment_routes.py` | `data/processed/phase_attempts.parquet`, `data/processed/phase_plays.parquet`, phase overlays in `outputs/figures/` |
| `choose_drill.py` | `outputs/reports/drill_choice.md` |
| `fit_baselines.py` | `outputs/reports/baseline_results.md`, `data/processed/player_model_table.parquet` |
| `diagnose_null.py` | `outputs/reports/null_diagnosis.md` |
| `match_routes.py` | `outputs/reports/matched_go.md`, `data/processed/phase_attempts_go.parquet` |

`docs/data_dictionary_template.md` is the original unverified checklist. The generated dictionary replaces it as the working description of this download.

Notebooks `notebooks/01_data_inventory.ipynb` and `notebooks/02_wr_drill_and_outcome_eda.ipynb` call the same inventory and figure helpers. The scripts above are the entry points that refresh the reports. A notebook cell does not rerun the full profile unless you remove the guard.

## Tests

`pytest` uses synthetic fixtures and does not read the game-tracking files. One test compares local headers to `config/column_mappings.yaml` when `data/raw/` is populated. Kinematics tests cover straight, accelerating, braking, turning, repeated-timestamp, and smoothed paths.

## What is still later

No neural net and no competition writeup. The simple baselines stop if the drill-choice memo says no drill has a stable break. A null held-out result is a finished result.

## What must stay out of git

Raw CSVs, Parquet, archives, `.env`, `kaggle.json`, and trajectory HTML. Aggregate markdown and JSON reports are safe to keep because they do not contain names, birth dates, play text, or coordinates. `python scripts/check_tracked_data.py` checks `git ls-files`.
