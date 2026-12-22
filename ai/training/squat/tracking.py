"""Suivi des expériences du squat dans MLflow (propriétaire : M2) : chaque expérience y laisse un essai.

Règle : une expérience est une commande (python -m ai.training.squat.<module>) qui enregistre son essai ici, jamais
une cellule de notebook ; le notebook relit les résultats. Toutes les expériences du squat vont dans l'expérience C8
squat-classifier ; le tag run_kind dit ce que fait l'essai (RUN_KINDS), pour filtrer dans l'interface de DagsHub
(par exemple tags.run_kind = "model_comparison"). Seuls les essais « training » enregistrent un modèle, et seul
train.py --publish le publie : les autres essais ne changent jamais ce que charge analyze().

Chaque essai reçoit les tags C8 (owner, dataset, split), le type d'essai, la tâche, les versions des bibliothèques et
l'état du code (commit Git, et s'il y avait des changements non commités) : avec ces informations, les chiffres se
refont à l'identique.

Serveur : MLFLOW_TRACKING_URI (DagsHub, avec MLFLOW_TRACKING_USERNAME et MLFLOW_TRACKING_PASSWORD dans les variables
du terminal, jamais dans le code), sinon une base SQLite locale dans mlruns/ (ignoré par Git).
"""

import os
import platform
import subprocess
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import numpy as np
import pandas as pd

from coach_contracts.conventions import Exercise
from coach_contracts.mlflow_conventions import EXPERIMENT, SPLIT_TAG_VALUE

REPO = Path(__file__).resolve().parents[3]
OWNER = "M2"
DATASET_TAG = "REHAB26 exercice 6 (squat)"
# Types d'essais : entraînement du modèle livré (train.py), comparaison de modèles (compare_models.py), comparaison
# des règles qui transforment les probabilités en étiquette (compare_rules.py)
RUN_KINDS = ("training", "model_comparison", "rule_comparison")


def default_tracking_uri() -> str:
    """MLFLOW_TRACKING_URI si elle est renseignée (Compose, DagsHub), sinon une base SQLite locale dans mlruns/."""
    return os.environ.get("MLFLOW_TRACKING_URI") or "sqlite:///" + (REPO / "mlruns" / "mlflow.db").as_posix()


def environment() -> dict[str, str]:
    """Versions qui ont produit un essai (revue de M1, 22/11) : avec les mêmes versions, les chiffres se refont à
    l'identique."""
    import sklearn

    return {
        "python_version": platform.python_version(),
        "numpy_version": np.__version__,
        "pandas_version": pd.__version__,
        "sklearn_version": sklearn.__version__,
    }


def git_state(repo: Path = REPO) -> dict[str, str]:
    """Commit Git du code qui a produit l'essai, et « true » s'il y avait des changements non commités dans les
    fichiers suivis (le commit seul ne suffit alors pas à refaire l'essai). « inconnu » hors d'un dépôt Git."""

    def git(*args: str) -> str:
        return subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, check=True).stdout.strip()

    try:
        return {
            "git_commit": git("rev-parse", "HEAD"),
            "git_dirty": str(bool(git("status", "--porcelain", "--untracked-files=no"))).lower(),
        }
    except (OSError, subprocess.CalledProcessError):
        return {"git_commit": "inconnu", "git_dirty": "inconnu"}


def _use_squat_experiment(tracking_uri: str | None):
    """Serveur et expérience squat-classifier ; base locale : artefacts à côté de la base (M2.11)."""
    import mlflow

    uri = tracking_uri or default_tracking_uri()
    mlflow.set_tracking_uri(uri)
    name = EXPERIMENT[Exercise.SQUAT]
    if mlflow.get_experiment_by_name(name) is None and uri.startswith("sqlite:///"):
        artifacts = Path(uri.removeprefix("sqlite:///")).parent / "artifacts"
        mlflow.create_experiment(name, artifact_location=artifacts.as_uri())
    mlflow.set_experiment(name)


@contextmanager
def experiment_run(
    run_kind: str,
    task: str,
    run_name: str,
    tracking_uri: str | None = None,
    tags: dict[str, str] | None = None,
    nested: bool = False,
) -> Iterator:
    """Ouvre un essai de l'expérience squat-classifier avec tous les tags communs (voir le haut du fichier).
    `nested` : essai enfant de l'essai ouvert (un candidat d'une comparaison), sur le même serveur. ValueError si
    `run_kind` n'est pas dans RUN_KINDS."""
    import mlflow  # import local : seul l'entraînement a besoin de MLflow

    if run_kind not in RUN_KINDS:
        raise ValueError(f"type d'essai inconnu : {run_kind} (attendu : {', '.join(RUN_KINDS)})")
    if not nested:
        _use_squat_experiment(tracking_uri)
    with mlflow.start_run(run_name=run_name, nested=nested) as run:
        mlflow.set_tags(
            {
                "owner": OWNER,
                "dataset": DATASET_TAG,
                "split": SPLIT_TAG_VALUE,
                "run_kind": run_kind,
                "task": task,
                **environment(),
                **git_state(),
                **(tags or {}),
            }
        )
        yield run


def log_tables(tables: dict[str, pd.DataFrame]) -> None:
    """Tableaux de l'essai ouvert, en CSV (un fichier par tableau, nommé par sa clé)."""
    import mlflow

    for file_name, table in tables.items():
        mlflow.log_text(table.to_csv(), f"{file_name}.csv")
