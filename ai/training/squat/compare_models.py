"""Comparaison des modèles du squat (propriétaire : M2), enregistrée dans MLflow (essai « model_comparison »).

Même question que la section 6 du notebook M2.11, cette fois à armes égales : chaque candidat a sa petite grille de
réglages, choisis comme ceux du Random Forest (validation imbriquée : réglage sur quatre personnes, mesure sur la
cinquième, chacune à son tour), puis il est jugé avec les mêmes mesures (F1 macro, rappel des incorrects, fausses
alertes, F1 de chaque erreur) et la même règle de décision que le module (squat.classify au seuil choisi).

Dans MLflow : un essai parent (tableau de synthèse, graphique, meilleur candidat en tag), et un essai enfant par
candidat (réglages, métriques C8, résultats par personne), que l'interface de DagsHub compare côte à côte. Aucun
modèle n'est enregistré ni publié ici : seul train.py publie, et seulement le Random Forest. XGBoost est un candidat
s'il est installé (pip install xgboost, pour l'essai seulement : il n'est pas dans ai/requirements.txt).

Lancement, depuis la racine du dépôt (≈ 15 min ; jeu en argument, sinon KINE_DATASETS ou ../datasets) :
    python -m ai.training.squat.compare_models
    python -m ai.training.squat.compare_models --candidates random_forest,xgboost --threshold 0.3
"""

import argparse
import os
import time
from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.utils.class_weight import compute_sample_weight

from ai.exercises.squat import CONFIDENCE_THRESHOLD, RULES, classify
from ai.training.squat import train
from ai.training.squat.tracking import REPO, experiment_run, log_tables

TASK = "M2.11"  # même question que la section 6 du notebook M2.11 (quel modèle ?)
SUMMARY_COLUMNS = ["f1_macro", "recall_incorrect", "false_alarms", "accuracy"]


class EncodedXGBoost(ClassifierMixin, BaseEstimator):
    """XGBoost avec les noms de classes du squat : XGBoost n'accepte que des classes numérotées (0 à 5), le module
    et les mesures attendent les noms (CORRECT, codes C5). Classes pondérées comme les autres candidats."""

    def __init__(self, max_depth: int = 6, learning_rate: float = 0.1, n_estimators: int = 300):
        self.max_depth = max_depth
        self.learning_rate = learning_rate
        self.n_estimators = n_estimators

    def fit(self, features: pd.DataFrame, labels: pd.Series):
        from xgboost import XGBClassifier

        self.encoder_ = LabelEncoder().fit(labels)
        self.classes_ = self.encoder_.classes_
        self.feature_names_in_ = np.asarray(features.columns, dtype=object)
        self.model_ = XGBClassifier(max_depth=self.max_depth, learning_rate=self.learning_rate,
                                    n_estimators=self.n_estimators, tree_method="hist", random_state=train.SEED,
                                    n_jobs=-1)
        self.model_.fit(features, self.encoder_.transform(labels),
                        sample_weight=compute_sample_weight("balanced", labels))
        return self

    def predict_proba(self, features: pd.DataFrame) -> np.ndarray:
        return self.model_.predict_proba(features)

    def predict(self, features: pd.DataFrame) -> np.ndarray:
        return self.classes_[np.argmax(self.predict_proba(features), axis=1)]


@dataclass(frozen=True)
class Candidate:
    """Un modèle à comparer : `factory(**params)` le construit, `grid` liste les réglages essayés."""

    name: str
    model_type: str
    factory: Callable[..., object]
    grid: dict[str, tuple]


def _logistic(C: float):  # noqa: N803 (nom du paramètre de scikit-learn)
    return make_pipeline(SimpleImputer(), StandardScaler(),
                         LogisticRegression(C=C, class_weight="balanced", max_iter=3000))


def _gradient_boosting(**params):
    return HistGradientBoostingClassifier(class_weight="balanced", random_state=train.SEED, **params)


def candidates() -> dict[str, Candidate]:
    """Les candidats, chacun avec une grille de 4 réglages (comme le Random Forest). XGBoost seulement s'il est
    installé."""
    found = {
        "random_forest": Candidate("random_forest", "RandomForestClassifier", train.make_model, train.PARAM_GRID),
        "gradient_boosting": Candidate("gradient_boosting", "HistGradientBoostingClassifier", _gradient_boosting,
                                       {"learning_rate": (0.05, 0.1), "max_leaf_nodes": (15, 31)}),
        "logistic_regression": Candidate("logistic_regression", "LogisticRegression", _logistic,
                                         {"C": (0.03, 0.1, 0.3, 1.0)}),
    }
    try:
        import xgboost  # noqa: F401
    except ImportError:
        return found
    found["xgboost"] = Candidate("xgboost", "XGBClassifier", EncodedXGBoost,
                                 {"max_depth": (3, 6), "learning_rate": (0.05, 0.1)})
    return found


def evaluate(table: pd.DataFrame, candidate: Candidate, threshold: float) -> dict:
    """Candidat jugé une personne de côté (réglages choisis sans elle) : mesures, résultats par personne, réglages
    retenus pour chaque personne et durée."""
    start = time.perf_counter()
    result = train.cross_validate(table, grid=candidate.grid, factory=candidate.factory)
    predicted = classify(result.probabilities, threshold)
    return {"metrics": train.summary(table, predicted), "per_person": train.per_person(table, predicted),
            "params": pd.DataFrame(result.params).T.rename_axis("personne_jugee"),
            "seconds": round(time.perf_counter() - start, 1)}


def figure(summary: pd.DataFrame):
    """Trois petits graphiques côte à côte (F1 macro, erreurs repérées, fausses alertes), un barre par candidat,
    valeur écrite au bout de chaque barre : mêmes échelles 0–1, pas de couleur à décoder."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    titles = {"f1_macro": "F1 macro (plus haut = mieux)", "recall_incorrect": "Erreurs repérées (plus haut = mieux)",
              "false_alarms": "Fausses alertes (plus bas = mieux)"}
    fig, axes = plt.subplots(1, 3, figsize=(13, 0.6 * len(summary) + 1.6), sharey=True)
    for ax, (column, title) in zip(axes, titles.items(), strict=True):
        values = summary[column]
        ax.barh(summary.index, values, color="#257de0", height=0.55)
        for row, value in enumerate(values):
            ax.text(value + 0.01, row, f"{value:.2f}", va="center", fontsize=9, color="#1f1f1f")
        ax.set_xlim(0, 1.1)
        ax.set_title(title, fontsize=10, loc="left", color="#1f1f1f")
        ax.tick_params(colors="#5c5c5c", labelsize=9)
        ax.grid(axis="x", color="#e5e5e5", linewidth=0.8)
        ax.set_axisbelow(True)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
    axes[0].invert_yaxis()
    fig.suptitle("Squat : candidats jugés une personne de côté (REHAB26)", fontsize=11, x=0.01, ha="left")
    fig.tight_layout()
    return fig


def run(table: pd.DataFrame, rep_count_mae: float, threshold: float = CONFIDENCE_THRESHOLD,
        names: list[str] | None = None, tracking_uri: str | None = None) -> tuple[str, pd.DataFrame]:
    """Compare les candidats `names` (tous par défaut) et enregistre l'essai parent et un essai enfant par candidat.
    Rend l'id de l'essai parent et le tableau de synthèse (une ligne par candidat)."""
    import mlflow

    available = candidates()
    unknown = sorted(set(names or []) - set(available))
    if unknown:
        raise ValueError(f"candidat inconnu ou non installé : {', '.join(unknown)}")
    chosen = [available[name] for name in (names or available)]
    rows = {}
    with experiment_run("model_comparison", TASK, "comparaison-modeles", tracking_uri) as parent:
        mlflow.log_params({"threshold": threshold, "candidates": ",".join(c.name for c in chosen),
                           "rows": len(table), "people": table["person"].nunique()})
        for candidate in chosen:
            print(f"{candidate.name} …", flush=True)
            result = evaluate(table, candidate, threshold)
            with experiment_run("model_comparison", TASK, candidate.name, nested=True,
                                tags={"model_type": candidate.model_type, "candidate": candidate.name}):
                mlflow.log_params({"threshold": threshold,
                                   **{f"grid_{key}": str(values) for key, values in candidate.grid.items()}})
                mlflow.log_metrics({**result["metrics"], "rep_count_mae": rep_count_mae,
                                    "seconds": result["seconds"]})
                log_tables({"per_person": result["per_person"], "reglages_par_personne": result["params"]})
            rows[candidate.name] = {**result["metrics"], "seconds": result["seconds"]}
        summary = pd.DataFrame(rows).T[[*SUMMARY_COLUMNS, *(f"f1_{code}" for code in RULES), "seconds"]]
        best = str(summary["f1_macro"].idxmax())
        mlflow.set_tags({"best_candidate": best, "best_f1_macro": f"{summary.loc[best, 'f1_macro']:.3f}"})
        log_tables({"synthese": summary})
        mlflow.log_figure(figure(summary), "comparaison.png")
    return parent.info.run_id, summary


def main(argv: list[str] | None = None) -> str:
    """Charge REHAB26, mesure le comptage (rep_count_mae, le même pour tous les candidats), compare les candidats."""
    parser = argparse.ArgumentParser(description="Comparaison des modèles du squat, enregistrée dans MLflow.")
    parser.add_argument("datasets", nargs="?", default=None, help="dossier des jeux (défaut : KINE_DATASETS)")
    parser.add_argument("--candidates", default=None,
                        help=f"candidats séparés par des virgules (défaut : tous ; {', '.join(candidates())})")
    parser.add_argument("--threshold", type=float, default=CONFIDENCE_THRESHOLD,
                        help="seuil de squat.classify (défaut : CONFIDENCE_THRESHOLD du module)")
    args = parser.parse_args(argv)
    datasets_dir = args.datasets or os.environ.get("KINE_DATASETS") or REPO.parent / "datasets"

    from ai.training.squat.counting import blocks, count_grid, count_summary, leave_one_person_out, sequence_features
    from ai.training.squat.dataset import feature_table

    features, reps = sequence_features(datasets_dir)
    counted = blocks(reps)
    rep_count_mae = count_summary(leave_one_person_out(counted, count_grid(features, counted)))["rep_count_mae"]
    names = args.candidates.split(",") if args.candidates else None
    run_id, summary = run(feature_table(datasets_dir), rep_count_mae, args.threshold, names)
    print(summary.round(3).to_string())
    print(f"Essai MLflow : {run_id} ; meilleur F1 macro : {summary['f1_macro'].idxmax()}")
    return run_id


if __name__ == "__main__":
    main()
