"""Random Forest du squat (M2.11, propriétaire : M2) : entraînement sur REHAB26, évaluation par participant, MLflow.

Le modèle dit, pour chaque répétition comptée, si le squat est correct et sinon quelle erreur : une classe parmi
CLASSES (CORRECT + les 5 codes C5 du squat ; dans REHAB26, une répétition de squat n'a qu'une erreur). Entrées : les
55 variables de la répétition (squat.MODEL_FEATURES, calculées par repetition_features).

Évaluation (C8) : une personne de côté, chacune à son tour (participant_split) ; les trois caméras d'une répétition
restent ensemble. Le réglage des paramètres se fait à l'intérieur des quatre autres personnes (validation imbriquée) :
la personne de test n'intervient jamais. Mêmes métriques que la baseline par règles (counting.rules_summary) :
comparaison directe. Le modèle final est entraîné sur les cinq personnes et enregistré dans MLflow (expérience
squat-classifier, métriques et tags obligatoires C8, versions des bibliothèques, réglages retenus pour chaque personne).
Publication (M2.12) : avec --publish, le modèle final devient une nouvelle version du modèle enregistré
squat-classifier, qui prend l'alias production, celui que charge analyze() (M3.12).

Le notebook notebooks/M2.11_random_forest_squat.ipynb lit ce code. Lancement, depuis la racine du dépôt :
    python -m ai.training.squat.train              # ≈ 2 min ; jeu en argument, sinon KINE_DATASETS ou ../datasets
    python -m ai.training.squat.train --publish    # … et modèle publié avec l'alias production (M2.12)
MLflow : MLFLOW_TRACKING_URI si elle est renseignée (DagsHub : avec MLFLOW_TRACKING_USERNAME et
MLFLOW_TRACKING_PASSWORD, jamais écrits dans le code), sinon une base locale dans mlruns/ (ignoré par Git).
"""

import argparse
import os
import platform
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import confusion_matrix

from ai.core import analyze as analysis
from ai.core.toolkit import participant_split
from ai.exercises.squat import (
    CLASSES,  # CORRECT + codes C5, ordre du catalogue squat.csv
    CORRECT,
    MODEL_FEATURES,
    classify,
    model_probabilities,
    repetition_summaries,
)
from ai.training.squat.counting import rules_summary
from ai.training.squat.dataset import VIEW_BINS, view_bin
from coach_contracts.conventions import Exercise
from coach_contracts.mlflow_conventions import (
    EXPERIMENT,
    PRODUCTION_ALIAS,
    REGISTERED_MODEL,
    SPLIT_TAG_VALUE,
    model_version_string,
)

REPO = Path(__file__).resolve().parents[3]
SEED = 0
N_TREES = 300
PARAM_GRID = {"min_samples_leaf": (1, 5), "max_features": ("sqrt", 0.5)}  # petit réglage, validation imbriquée
TRUSTED_TYPES = ["sklearn.tree._tree.Tree"]  # arbres de notre propre entraînement (format skops de MLflow 3)
DATASET_TAG = "REHAB26 exercice 6 (squat)"


def make_model(**params) -> RandomForestClassifier:
    """Random Forest du squat : valeurs manquantes acceptées, classes pondérées (deux fois plus de squats corrects
    que de chaque erreur), résultat reproductible."""
    return RandomForestClassifier(n_estimators=N_TREES, class_weight="balanced", random_state=SEED, n_jobs=-1,
                                  **params)


def to_errors(predicted: Sequence[str]) -> pd.Series:
    """Classes prédites -> listes de codes C4 (vide pour CORRECT), comme les prédictions des règles."""
    return pd.Series([[] if label == CORRECT else [label] for label in predicted])


def _grid(grid: dict[str, Sequence]) -> list[dict]:
    return [dict(zip(grid, values, strict=True)) for values in product(*grid.values())]


def _out_of_fold(table: pd.DataFrame, features: Sequence[str], params: dict) -> np.ndarray:
    """Classe prédite pour chaque ligne par un modèle qui n'a pas vu la personne de cette ligne."""
    predicted = np.empty(len(table), dtype=object)
    for train, test in participant_split(table["person"].to_numpy()):
        model = make_model(**params).fit(table.iloc[train][list(features)], table.iloc[train]["type"])
        predicted[test] = model.predict(table.iloc[test][list(features)])
    return predicted


def tune(table: pd.DataFrame, features: Sequence[str] = MODEL_FEATURES,
         grid: dict[str, Sequence] | None = None) -> dict:
    """Paramètres de la grille (PARAM_GRID par défaut) qui donnent le meilleur F1 macro, une personne de côté, sur
    les personnes de `table` seulement."""
    grid = grid or PARAM_GRID
    scores = []
    for params in _grid(grid):
        errors = to_errors(_out_of_fold(table, features, params))
        scores.append(rules_summary(table["errors"].reset_index(drop=True), errors)["f1_macro"])
    return _grid(grid)[int(np.argmax(scores))]


@dataclass
class CrossValidation:
    """Résultat de l'évaluation par participant : classe prédite pour chaque ligne (par un modèle qui n'a jamais vu
    la personne), paramètres choisis pour chaque personne de test, et personnes vues à l'entraînement."""

    predicted: pd.Series
    probabilities: pd.DataFrame  # probabilité de chaque classe (colonnes CLASSES), même modèle que predicted
    params: dict[str, dict] = field(default_factory=dict)
    trained_on: dict[str, list[str]] = field(default_factory=dict)


def cross_validate(table: pd.DataFrame, features: Sequence[str] = MODEL_FEATURES,
                   grid: dict[str, Sequence] | None = None,
                   tuner: Callable[..., dict] = tune) -> CrossValidation:
    """Une personne de côté, chacune à son tour : réglage (tuner) et entraînement sur les autres, prédiction sur
    elle. `table` : dataset.feature_table (une ligne par répétition et par caméra)."""
    result = CrossValidation(predicted=pd.Series(index=table.index, dtype=object),
                             probabilities=pd.DataFrame(0.0, index=table.index, columns=list(CLASSES)))
    for train, test in participant_split(table["person"].to_numpy()):
        person = str(table.iloc[test]["person"].iloc[0])
        known = table.iloc[train]
        params = tuner(known, features, grid)
        model = make_model(**params).fit(known[list(features)], known["type"])
        rows = table.iloc[test][list(features)]
        result.predicted.iloc[test] = model.predict(rows)
        result.probabilities.loc[rows.index, list(model.classes_)] = model.predict_proba(rows)
        result.params[person] = params
        result.trained_on[person] = sorted(known["person"].unique())
    return result


def with_threshold(probabilities: pd.DataFrame, threshold: float) -> pd.Series:
    """Classe annoncée quand une erreur n'est dite que si le modèle en est assez sûr : l'erreur la plus probable si
    sa probabilité dépasse `threshold` et celle de CORRECT, sinon CORRECT. threshold = 0 : classe la plus probable.
    Un seuil plus haut donne moins de fausses alertes, mais laisse passer plus d'erreurs. Même règle que le module
    squat (squat.classify)."""
    return classify(probabilities, threshold)


def summary(table: pd.DataFrame, predicted: pd.Series) -> dict[str, float]:
    """Métriques C8 (f1_macro, recall_incorrect, f1_<CODE>) et fausses alertes, calculées comme pour les règles."""
    return rules_summary(table["errors"].reset_index(drop=True), to_errors(predicted.to_numpy()))


def per_person(table: pd.DataFrame, predicted: pd.Series) -> pd.DataFrame:
    """F1 macro, rappel des incorrects et fausses alertes pour chaque personne (vue comme une inconnue)."""
    rows = {person: summary(table[table["person"] == person], predicted[table["person"] == person])
            for person in sorted(table["person"].unique())}
    return pd.DataFrame(rows).T[["f1_macro", "recall_incorrect", "false_alarms"]]


def per_view(table: pd.DataFrame, predicted: pd.Series) -> pd.DataFrame:
    """Mêmes métriques par tranche d'angle de vue de la caméra (dataset.VIEW_BINS)."""
    bins = table["view_angle"].map(view_bin)
    rows = {name: summary(table[bins == name], predicted[bins == name]) for name in VIEW_BINS if (bins == name).any()}
    return pd.DataFrame(rows).T[["f1_macro", "recall_incorrect", "false_alarms"]]


def confusion(table: pd.DataFrame, predicted: pd.Series) -> pd.DataFrame:
    """Matrice de confusion : vraie classe (lignes) contre classe prédite (colonnes), dans l'ordre CLASSES."""
    return pd.DataFrame(confusion_matrix(table["type"], predicted, labels=list(CLASSES)),
                        index=list(CLASSES), columns=list(CLASSES))


def fit_final(table: pd.DataFrame, features: Sequence[str] = MODEL_FEATURES,
              grid: dict[str, Sequence] | None = None) -> tuple[RandomForestClassifier, dict]:
    """Modèle final : paramètres réglés sur les cinq personnes (une de côté), entraîné sur toutes."""
    params = tune(table, features, grid)
    return make_model(**params).fit(table[list(features)], table["type"]), params


def importances(model: RandomForestClassifier) -> pd.Series:
    """Importance de chaque variable dans le modèle, de la plus utile à la moins utile."""
    return pd.Series(model.feature_importances_, index=model.feature_names_in_).sort_values(ascending=False)


def video_repetitions(model: RandomForestClassifier, video_path: str | Path) -> pd.DataFrame:
    """Répétitions comptées sur une vraie vidéo et classe annoncée pour chacune (avec sa probabilité), exactement
    comme dans le module squat (repetition_summaries, model_probabilities, classify au seuil CONFIDENCE_THRESHOLD).
    Pour les vidéos de calibration seulement : une vidéo de test ne sert qu'à l'évaluation finale."""
    points = analysis.pose_extractor()(str(video_path))
    fps = float(points["fps"])
    bounds, summaries, profile = repetition_summaries(points["world"], points["image"], fps)
    times = pd.DataFrame([{"start_s": round(start / fps, 1), "end_s": round((end + 1) / fps, 1)}
                          for start, end in bounds], columns=["start_s", "end_s"])
    reps = pd.concat([times, summaries], axis=1)
    if reps.empty:
        return reps.assign(predicted=pd.Series(dtype=object), probability=pd.Series(dtype=float))
    probabilities = model_probabilities(model, summaries, profile)
    predicted = classify(probabilities)  # seuil du module (CONFIDENCE_THRESHOLD), lu au moment de l'appel
    chosen = [probabilities.at[row, label] for row, label in predicted.items()]
    return reps.assign(predicted=predicted.to_numpy(), probability=np.round(chosen, 2))


def default_tracking_uri() -> str:
    """MLFLOW_TRACKING_URI si elle est renseignée (Compose, DagsHub), sinon une base SQLite locale dans mlruns/."""
    return os.environ.get("MLFLOW_TRACKING_URI") or "sqlite:///" + (REPO / "mlruns" / "mlflow.db").as_posix()


def environment() -> dict[str, str]:
    """Versions qui ont produit un essai (revue de M1, 22/11) : avec les mêmes versions, les chiffres se refont à
    l'identique."""
    import sklearn

    return {"python_version": platform.python_version(), "numpy_version": np.__version__,
            "pandas_version": pd.__version__, "sklearn_version": sklearn.__version__}


def log_run(model: RandomForestClassifier, params: dict, metrics: dict[str, float],
            tables: dict[str, pd.DataFrame], tracking_uri: str | None = None, publish: bool = False):
    """Enregistre un entraînement dans l'expérience squat-classifier : paramètres, métriques (dont les obligatoires
    C8), tags C8, versions des bibliothèques, tableaux (CSV) et modèle final avec un exemple d'entrée (noms des
    variables). Avec `publish` (M2.12), le modèle devient une nouvelle version du modèle enregistré squat-classifier,
    qui prend l'alias production. Rend les informations du modèle enregistré (ModelInfo de MLflow : run_id,
    registered_model_version)."""
    import mlflow  # import local : seul l'enregistrement a besoin de MLflow

    uri = tracking_uri or default_tracking_uri()
    mlflow.set_tracking_uri(uri)
    name = EXPERIMENT[Exercise.SQUAT]
    if mlflow.get_experiment_by_name(name) is None and uri.startswith("sqlite:///"):
        artifacts = Path(uri.removeprefix("sqlite:///")).parent / "artifacts"  # à côté de la base locale
        mlflow.create_experiment(name, artifact_location=artifacts.as_uri())
    mlflow.set_experiment(name)
    registered = REGISTERED_MODEL[Exercise.SQUAT] if publish else None
    with mlflow.start_run(run_name="random-forest"):
        mlflow.set_tags({"owner": "M2", "dataset": DATASET_TAG, "split": SPLIT_TAG_VALUE,
                         "task": "M2.12" if publish else "M2.11", "model_type": "RandomForestClassifier",
                         **environment()})
        mlflow.log_params({"model": "RandomForestClassifier", "n_estimators": N_TREES, "class_weight": "balanced",
                           "features": len(model.feature_names_in_), **params})
        mlflow.log_metrics({key: float(value) for key, value in metrics.items()})
        for file_name, table in tables.items():
            mlflow.log_text(table.to_csv(), f"{file_name}.csv")
        example = pd.DataFrame([np.zeros(len(model.feature_names_in_))], columns=model.feature_names_in_)
        logged = mlflow.sklearn.log_model(model, name="model", input_example=example,
                                          skops_trusted_types=TRUSTED_TYPES, registered_model_name=registered)
    if publish:
        mlflow.MlflowClient().set_registered_model_alias(registered, PRODUCTION_ALIAS, logged.registered_model_version)
    return logged


def main(argv: list[str] | None = None) -> str:
    """Évaluation par participant (règles et Random Forest), comptage, modèle final et run MLflow ; avec --publish,
    le modèle final est publié avec l'alias production (M2.12). Rend l'id du run."""
    parser = argparse.ArgumentParser(description="Random Forest du squat (M2.11), appris et mesuré sur REHAB26.")
    parser.add_argument("datasets", nargs="?", default=None, help="dossier des jeux (défaut : KINE_DATASETS)")
    parser.add_argument("--publish", action="store_true", help="publier le modèle final avec l'alias production")
    args = parser.parse_args(argv)
    datasets_dir = args.datasets or os.environ.get("KINE_DATASETS") or REPO.parent / "datasets"

    from ai.training.squat.counting import (
        blocks,
        count_grid,
        count_summary,
        leave_one_person_out,
        rules_leave_one_person_out,
        sequence_features,
    )
    from ai.training.squat.dataset import feature_table

    table = feature_table(datasets_dir)
    rules = rules_summary(table["errors"], rules_leave_one_person_out(table))
    result = cross_validate(table)
    forest = summary(table, result.predicted)
    features, reps = sequence_features(datasets_dir)
    blocks_table = blocks(reps)
    counting = count_summary(leave_one_person_out(blocks_table, count_grid(features, blocks_table)))
    model, params = fit_final(table)
    metrics = {**forest, "rep_count_mae": counting["rep_count_mae"], **{f"rules_{k}": v for k, v in rules.items()}}
    tables = {"confusion": confusion(table, result.predicted), "per_person": per_person(table, result.predicted),
              "per_view": per_view(table, result.predicted), "importances": importances(model).to_frame("importance"),
              "reglages_par_personne": pd.DataFrame(result.params).T.rename_axis("personne_jugee")}
    logged = log_run(model, params, metrics, tables, publish=args.publish)
    print(pd.DataFrame({"règles": rules, "random forest": forest}).to_string())
    print(f"Comptage : {counting} ; paramètres : {params} ; run MLflow {logged.run_id} ({default_tracking_uri()})")
    if args.publish:
        version = model_version_string(Exercise.SQUAT, int(logged.registered_model_version))
        print(f"Modèle publié : {version} (alias {PRODUCTION_ALIAS})")
    return logged.run_id


if __name__ == "__main__":
    main()
