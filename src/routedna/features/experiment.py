"""Load the frozen experiment file."""

from __future__ import annotations

from typing import Any

from routedna.config import Settings, load_yaml


def experiment_path(settings: Settings):
    return settings.repo_root / "config" / "experiment.yaml"


def load_experiment(settings: Settings) -> dict[str, Any]:
    path = experiment_path(settings)
    if not path.is_file():
        raise FileNotFoundError(f"Missing frozen experiment config: {path}")
    payload = load_yaml(path)
    for key in ("cohort", "routes", "candidate_drills", "segmentation", "model"):
        if key not in payload:
            raise ValueError(f"{path} is missing `{key}`")
    return payload
