"""Player-level means and ridge baselines.

Every split is by receiver. NFL tracking and separation are outcomes.
Draft round is fit only in a separate comparator.
"""

from __future__ import annotations

import json
from typing import Any

import numpy as np
import polars as pl
from sklearn.linear_model import Ridge
from sklearn.model_selection import GroupKFold

from routedna.config import Settings

CONVENTIONAL = ("forty", "ten_yd_split")
MOVEMENT = ("approach_speed", "peak_braking", "speed_retention", "heading_change")


def iter_group_folds(groups: np.ndarray, n_splits: int):
    """Yield train and test indices with no shared group."""
    unique = np.unique(groups)
    if len(unique) < n_splits:
        raise ValueError(
            f"Need at least {n_splits} receivers for grouped folds, found {len(unique)}"
        )
    splitter = GroupKFold(n_splits=n_splits)
    dummy = np.zeros((len(groups), 1))
    for train, test in splitter.split(dummy, groups=groups):
        if set(groups[train]).intersection(groups[test]):
            raise RuntimeError("A receiver landed in both sides of a split")
        yield train, test


def _standardize(train: np.ndarray, test: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    center = train.mean(axis=0)
    scale = train.std(axis=0)
    scale = np.where(scale < 1e-8, 1.0, scale)
    return (train - center) / scale, (test - center) / scale


def _weighted_mae(y_true: np.ndarray, y_pred: np.ndarray, weights: np.ndarray) -> float:
    return float(np.sum(weights * np.abs(y_true - y_pred)) / np.sum(weights))


def _fit_predict(
    x_train: np.ndarray,
    y_train: np.ndarray,
    w_train: np.ndarray,
    x_test: np.ndarray,
    alpha: float,
) -> np.ndarray:
    if x_train.shape[1] == 0:
        return np.full(len(x_test), np.average(y_train, weights=w_train))
    train_x, test_x = _standardize(x_train, x_test)
    model = Ridge(alpha=alpha)
    model.fit(train_x, y_train, sample_weight=w_train)
    return model.predict(test_x)


def out_of_fold(
    frame: pl.DataFrame,
    feature_sets: dict[str, list[str]],
    target: str,
    *,
    n_splits: int,
    alpha: float,
    weight_column: str,
) -> dict[str, Any]:
    """Predict every receiver from folds that do not contain that receiver."""
    groups = frame["nfl_id"].to_numpy()
    y_values = frame[target].to_numpy().astype(float)
    weights = frame[weight_column].to_numpy().astype(float)
    predictions = {name: np.full(frame.height, np.nan) for name in feature_sets}
    for train, test in iter_group_folds(groups, n_splits):
        for name, columns in feature_sets.items():
            x_train = (
                np.column_stack(
                    [frame[column].to_numpy().astype(float)[train] for column in columns]
                )
                if columns
                else np.zeros((len(train), 0))
            )
            x_test = (
                np.column_stack(
                    [frame[column].to_numpy().astype(float)[test] for column in columns]
                )
                if columns
                else np.zeros((len(test), 0))
            )
            predictions[name][test] = _fit_predict(
                x_train, y_values[train], weights[train], x_test, alpha
            )
    scores = {}
    order = list(feature_sets)
    for index, name in enumerate(order):
        mae = _weighted_mae(y_values, predictions[name], weights)
        previous = None
        if index:
            previous = _weighted_mae(y_values, predictions[order[index - 1]], weights)
        scores[name] = {
            "mae": mae,
            "mae_change_vs_previous": None if previous is None else mae - previous,
        }
    return {
        "n": frame.height,
        "target": target,
        "scores": scores,
        "y": y_values,
        "weights": weights,
        "predictions": predictions,
        "groups": groups,
    }


def bootstrap_change(
    y_true: np.ndarray,
    newer: np.ndarray,
    older: np.ndarray,
    weights: np.ndarray,
    *,
    draws: int,
    seed: int,
) -> dict[str, float]:
    """Bootstrap the weighted mean of |new error| minus |old error|."""
    delta = np.abs(y_true - newer) - np.abs(y_true - older)
    rng = np.random.default_rng(seed)
    stats = np.empty(draws)
    size = len(delta)
    for draw in range(draws):
        picked = rng.integers(0, size, size)
        stats[draw] = np.average(delta[picked], weights=weights[picked])
    low, high = np.quantile(stats, [0.025, 0.975])
    return {
        "mean_paired_change": float(np.average(delta, weights=weights)),
        "low": float(low),
        "high": float(high),
    }


def _complete(
    frame: pl.DataFrame,
    columns: list[str],
    target: str,
    minimum_plays: int,
    weight_column: str,
    extra_keep: list[str] | None = None,
) -> pl.DataFrame:
    extras = extra_keep or []
    needed = ["nfl_id", "draft_year", target, weight_column, *columns, *extras]
    present = [column for column in needed if column in frame.columns]
    subset = frame.select(present).drop_nulls(subset=[target, weight_column, *columns])
    return subset.filter(pl.col(weight_column) >= minimum_plays)


def build_player_table(
    attempts: pl.DataFrame,
    plays: pl.DataFrame,
    measurements: pl.DataFrame,
    receivers: pl.DataFrame,
    drill: str,
    breaking_route: str,
    *,
    require_stable: bool = True,
) -> pl.DataFrame:
    """One row per receiver. Combine columns are predictors. NFL columns are outcomes.

    ``require_stable`` keeps only traces whose heading change clears the break rule.
    A straight route should pass False, because that rule drops the reps that stayed straight.
    """
    drill_rows = attempts.filter(pl.col("drill_name") == drill)
    if require_stable:
        drill_rows = drill_rows.filter(pl.col("stable"))
    combine = drill_rows.group_by("nfl_id").agg(
        pl.col("approach_speed").median(),
        pl.col("peak_braking").median(),
        pl.col("speed_retention").median(),
        pl.col("heading_change").median(),
        pl.col("censored_exit").mean().alias("share_censored_exit"),
    )
    post = plays.filter((pl.col("route_ran") == breaking_route) & ~pl.col("nullified"))
    if require_stable:
        movement_rows = post.filter(pl.col("stable"))
    else:
        movement_rows = post.filter(pl.col("heading_change").is_not_null())
    movement = movement_rows.group_by("nfl_id").agg(
        pl.col("peak_braking").median().alias("nfl_peak_braking"),
        pl.col("speed_retention").median().alias("nfl_speed_retention"),
        pl.len().alias("n_movement_plays"),
    )
    separation = (
        post.filter(pl.col("separation_at_pass_forward").is_not_null())
        .group_by("nfl_id")
        .agg(
            pl.col("separation_at_pass_forward").median().alias("nfl_separation"),
            pl.len().alias("n_separation_plays"),
        )
    )
    return (
        receivers.select(["nfl_id", "draft_year", "draft_round"])
        .join(measurements, on="nfl_id", how="left")
        .join(combine, on="nfl_id", how="left")
        .join(movement, on="nfl_id", how="left")
        .join(separation, on="nfl_id", how="left")
    )


def run_models(table: pl.DataFrame, experiment: dict[str, Any], drill: str) -> dict[str, Any]:
    alpha = float(experiment["model"]["ridge_alpha"])
    n_splits = int(experiment["model"]["n_splits"])
    draws = int(experiment["model"]["bootstrap_draws"])
    seed = int(experiment["model"]["seed"])
    holdout_year = int(experiment["model"]["holdout_draft_year"])
    feature_sets = {
        "mean": [],
        "forty": list(CONVENTIONAL),
        "movement": [*CONVENTIONAL, *MOVEMENT],
    }
    draft_sets = {
        "forty_plus_draft": [*CONVENTIONAL, experiment["model"]["draft_feature"]],
    }
    targets = [
        ("nfl_peak_braking", int(experiment["model"]["min_segmented_plays"]), "n_movement_plays"),
        (
            "nfl_speed_retention",
            int(experiment["model"]["min_segmented_plays"]),
            "n_movement_plays",
        ),
        ("nfl_separation", int(experiment["model"]["min_separation_plays"]), "n_separation_plays"),
    ]
    blocks = []
    for target, minimum, weight_column in targets:
        sample = _complete(
            table,
            feature_sets["movement"],
            target,
            minimum,
            weight_column,
            extra_keep=[experiment["model"]["draft_feature"]],
        )
        block: dict[str, Any] = {"target": target, "n": sample.height, "minimum_plays": minimum}
        if sample.height < n_splits:
            block["status"] = "too_few_receivers"
            blocks.append(block)
            continue
        fitted = out_of_fold(
            sample,
            feature_sets,
            target,
            n_splits=n_splits,
            alpha=alpha,
            weight_column=weight_column,
        )
        change = bootstrap_change(
            fitted["y"],
            fitted["predictions"]["movement"],
            fitted["predictions"]["forty"],
            fitted["weights"],
            draws=draws,
            seed=seed,
        )
        block["status"] = "fit"
        block["scores"] = fitted["scores"]
        block["movement_vs_forty"] = change
        block["beats_forty"] = change["high"] < 0
        holdout = _holdout(sample, feature_sets, target, weight_column, holdout_year, alpha)
        block["holdout"] = holdout
        draft_sample = _complete(
            sample,
            draft_sets["forty_plus_draft"],
            target,
            minimum,
            weight_column,
        )
        if draft_sample.height >= n_splits:
            draft_fit = out_of_fold(
                draft_sample,
                {"forty": list(CONVENTIONAL), **draft_sets},
                target,
                n_splits=n_splits,
                alpha=alpha,
                weight_column=weight_column,
            )
            block["draft_comparator"] = {
                "n": draft_sample.height,
                "scores": draft_fit["scores"],
                "note": "Draft round is post-draft information. It is not a Combine feature.",
            }
        else:
            block["draft_comparator"] = {"n": draft_sample.height, "status": "too_few_receivers"}
        blocks.append(block)
    return {"drill_name": drill, "targets": blocks, "alpha": alpha, "n_splits": n_splits}


def _holdout(
    sample: pl.DataFrame,
    feature_sets: dict[str, list[str]],
    target: str,
    weight_column: str,
    holdout_year: int,
    alpha: float,
) -> dict[str, Any]:
    train = sample.filter(pl.col("draft_year") != holdout_year)
    test = sample.filter(pl.col("draft_year") == holdout_year)
    result: dict[str, Any] = {
        "draft_year": holdout_year,
        "n_train": train.height,
        "n_test": test.height,
        "note": "Secondary check. This class has less NFL exposure than earlier classes.",
    }
    if train.height < 10 or test.height < 8:
        result["status"] = "too_few_receivers"
        return result
    y_train = train[target].to_numpy().astype(float)
    y_test = test[target].to_numpy().astype(float)
    w_train = train[weight_column].to_numpy().astype(float)
    w_test = test[weight_column].to_numpy().astype(float)
    scores = {}
    for name, columns in feature_sets.items():
        x_train = _matrix(train, columns)
        x_test = _matrix(test, columns)
        predicted = _fit_predict(x_train, y_train, w_train, x_test, alpha)
        scores[name] = {"mae": _weighted_mae(y_test, predicted, w_test)}
    result["status"] = "fit"
    result["scores"] = scores
    return result


def _matrix(frame: pl.DataFrame, columns: list[str]) -> np.ndarray:
    if not columns:
        return np.zeros((frame.height, 0))
    return np.column_stack([frame[column].to_numpy().astype(float) for column in columns])


def write_baseline_report(settings: Settings, payload: dict[str, Any]) -> None:
    settings.reports_dir.mkdir(parents=True, exist_ok=True)
    (settings.reports_dir / "baseline_results.json").write_text(
        json.dumps(_public_payload(payload), indent=2),
        encoding="utf-8",
    )
    (settings.reports_dir / "baseline_results.md").write_text(
        render_baselines(payload), encoding="utf-8"
    )


def _public_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Drop arrays before writing JSON."""
    return json.loads(json.dumps(payload, default=_json_default))


def _json_default(value: Any) -> Any:
    if isinstance(value, np.ndarray):
        return None
    if isinstance(value, (np.floating, np.integer)):
        return value.item()
    raise TypeError(type(value))


def render_baselines(payload: dict[str, Any]) -> str:
    lines = [
        "# Baseline results",
        "",
        "Splits are by receiver. A lower MAE is a better prediction.",
        "Movement features beat the forty model only when the bootstrap interval",
        "for the paired error change lies entirely below zero.",
        "",
    ]
    if payload.get("status") == "stopped":
        lines.append(payload["reason"])
        lines.append("")
        return "\n".join(lines)
    lines.append(f"Chosen drill: `{payload['drill_name']}`. Ridge alpha {payload['alpha']}.")
    lines.append("")
    for block in payload["targets"]:
        lines.append(f"## {block['target']}")
        lines.append("")
        lines.append(f"Receivers: {block['n']}. Minimum plays: {block['minimum_plays']}.")
        if block.get("status") != "fit":
            lines.append("Too few receivers to fit the grouped folds.")
            lines.append("")
            continue
        for name, score in block["scores"].items():
            change = score["mae_change_vs_previous"]
            change_text = "n/a" if change is None else f"{change:.4f}"
            lines.append(f"- `{name}` MAE {score['mae']:.4f} (change vs previous {change_text})")
        change = block["movement_vs_forty"]
        lines.append(
            f"- Movement minus forty, paired: {change['mean_paired_change']:.4f} "
            f"(interval {change['low']:.4f} to {change['high']:.4f})."
        )
        if block["beats_forty"]:
            lines.append("- The movement features beat the forty model on held-out receivers.")
        else:
            lines.append(
                "- The movement features do not beat the forty model. This target is a null."
            )
        holdout = block["holdout"]
        lines.append(
            f"- {holdout['draft_year']} holdout: train {holdout['n_train']}, "
            f"test {holdout['n_test']}. "
            f"{holdout['note']}"
        )
        if holdout.get("status") == "fit":
            for name, score in holdout["scores"].items():
                lines.append(f"  - holdout `{name}` MAE {score['mae']:.4f}")
        else:
            lines.append(
                "  - The holdout model was not fit because one side has too few receivers."
            )
        draft = block.get("draft_comparator") or {}
        if draft.get("scores"):
            lines.append(f"- Draft comparator, {draft['n']} receivers. {draft['note']}")
            for name, score in draft["scores"].items():
                lines.append(f"  - `{name}` MAE {score['mae']:.4f}")
        lines.append("")
    return "\n".join(lines)
