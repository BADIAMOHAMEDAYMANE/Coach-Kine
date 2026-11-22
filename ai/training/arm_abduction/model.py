"""Random Forest du bras (M3.10, propriétaire : M3) : une étiquette par répétition, apprise sur REHAB26.

Pour chaque répétition, le modèle dit « correcte » ou laquelle des 5 erreurs du catalogue C5 (REHAB26 n'en annote
qu'une par répétition). Il ne lit que ce qu'une vidéo de patient donne aussi : MODEL_FEATURES du module du bras, les
variables résumées de la répétition (M3.7) et l'angle de vue signé estimé sur le squelette. Aucune variable relative
aux autres répétitions de la vidéo : dans REHAB26, chaque bloc contient les six cas, ce qui gonfle ces variables à
l'évaluation, alors qu'une vidéo de patient peut n'en contenir qu'un (notebook M3.10).

Évaluation toujours par participant (C8, toolkit.participant_split) : chaque personne est jugée par un modèle entraîné
sans elle, et les réglages du modèle sont choisis de la même façon, parmi les seules personnes d'entraînement
(validation croisée imbriquée). Mesures comparables à la baseline par règles de M3.8 (counting.rules_summary) ;
essais enregistrés dans MLflow selon les conventions C8 (expérience arm-abduction-classifier). La publication du
modèle dans le registre est la tâche M3.11.

Lancement, depuis la racine du dépôt (dossier des jeux : argument, sinon KINE_DATASETS, sinon ../datasets) :
    python -m ai.training.arm_abduction.model                  # évaluation sur REHAB26, comparée aux règles
    python -m ai.training.arm_abduction.model --mlflow         # … puis essai enregistré (MLFLOW_TRACKING_URI)
    python -m ai.training.arm_abduction.model --calibration    # … puis modèle appliqué aux vidéos de calibration (M3.9)
"""

import argparse
import os
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier

from ai.core.real_videos import default_videos_dir, video_path
from ai.core.toolkit import clean, participant_split
from ai.exercises.arm_abduction import (
    MODEL_FEATURES,
    RULES,
    arm_features,
    count_repetitions,
    repetition_features,
    signed_view_angle,
)
from ai.training.arm_abduction.counting import (
    arm_blocks,
    count_grid,
    rules_leave_one_person_out,
    rules_summary,
    sequence_features,
)
from ai.training.arm_abduction.dataset import feature_table
from ai.training.squat.counting import count_summary, leave_one_person_out
from coach_contracts.conventions import Exercise
from coach_contracts.mlflow_conventions import EXPERIMENT, REQUIRED_METRICS, SPLIT_TAG_VALUE

REPO = Path(__file__).resolve().parents[3]
TYPES = ("CORRECT", *RULES)  # classes du modèle : répétition correcte, ou une erreur du catalogue C5
N_TREES = 300  # forêts jugées et livrées
SELECTION_TREES = 100  # forêts plus petites pour choisir les réglages : même classement, trois fois plus rapide
# Réglages essayés (le plus simple d'abord) : taille minimale des feuilles, part des variables tirée à chaque nœud
PARAM_GRID = tuple({"min_samples_leaf": leaf, "max_features": share} for leaf in (1, 3, 5) for share in ("sqrt", 0.5))
DEFAULT_PARAMS = {"min_samples_leaf": 1, "max_features": "sqrt"}  # valeurs par défaut de scikit-learn
FRAMING_DEG = (10.0, 60.0)  # cadrage conseillé (M3.7) : de biais, caméra du côté du bras droit
OWNER = "M3"
DATASET = "REHAB26-ex1"  # REHAB26, exercice 1 (abduction du bras droit), squelettes MediaPipe livrés avec le jeu


def make_model(params: dict | None = None, n_trees: int | None = None) -> RandomForestClassifier:
    """Random Forest du bras : N_TREES arbres (ou `n_trees`), classes équilibrées (une erreur ne fait que 10 % des
    répétitions), graine fixée. Taille minimale des feuilles et part des variables tirée à chaque nœud : celles de
    `params`, sinon DEFAULT_PARAMS ; les autres clés de `params` passent telles quelles. Les valeurs manquantes
    sont gérées par les arbres."""
    settings = DEFAULT_PARAMS | (params or {})
    leaf, share = settings.pop("min_samples_leaf"), settings.pop("max_features")
    return RandomForestClassifier(n_estimators=n_trees or N_TREES, min_samples_leaf=leaf, max_features=share,
                                  class_weight="balanced_subsample", random_state=0, n_jobs=-1, **settings)


def as_errors(types: pd.Series) -> pd.Series:
    """Types prédits (CORRECT ou code C5) -> codes de chaque répétition, comme Repetition.errors."""
    return types.map(lambda kind: [] if kind == "CORRECT" else [kind])


def _fit_predict(train: pd.DataFrame, test: pd.DataFrame, params: dict, n_trees: int | None = None) -> np.ndarray:
    return make_model(params, n_trees).fit(train[MODEL_FEATURES], train["type"]).predict(test[MODEL_FEATURES])


def person_out_types(table: pd.DataFrame, params: dict, n_trees: int | None = None) -> pd.Series:
    """Type prédit pour chaque répétition de `table` par un modèle entraîné sans la personne de cette répétition."""
    predicted = pd.Series(pd.NA, index=table.index, dtype=object)
    for train, test in participant_split(table["person"].to_numpy()):
        predicted.iloc[test] = _fit_predict(table.iloc[train], table.iloc[test], params, n_trees)
    return predicted


def choose_params(table: pd.DataFrame, grid: tuple[dict, ...] | None = None) -> dict:
    """Réglages de `grid` (PARAM_GRID par défaut) au meilleur F1 moyen des erreurs, chaque personne de `table` jugée
    par un modèle entraîné sans elle (forêts de SELECTION_TREES arbres) ; à égalité, le premier de la grille."""
    grid = grid or PARAM_GRID
    scores = [rules_summary(table["errors"], as_errors(person_out_types(table, params, SELECTION_TREES)))["f1_macro"]
              for params in grid]
    return dict(grid[int(np.argmax(scores))])


def cross_validated_types(table: pd.DataFrame,
                          grid: tuple[dict, ...] | None = None) -> tuple[pd.Series, pd.DataFrame]:
    """Validation croisée imbriquée par participant. Pour chaque personne : réglages choisis sur les autres
    (choose_params), modèle entraîné sur les autres, puis jugé sur elle. Rend le type prédit pour chaque répétition
    et les réglages retenus pour chaque personne jugée."""
    grid = grid or PARAM_GRID
    predicted = pd.Series(pd.NA, index=table.index, dtype=object)
    chosen = []
    for train, test in participant_split(table["person"].to_numpy()):
        train_table, test_table = table.iloc[train], table.iloc[test]
        params = choose_params(train_table, grid) if len(grid) > 1 else dict(grid[0])
        predicted.iloc[test] = _fit_predict(train_table, test_table, params)
        chosen.append({"person": ", ".join(sorted(test_table["person"].unique())), **params})
    return predicted, pd.DataFrame(chosen)


def _scores(table: pd.DataFrame, errors: pd.Series) -> dict[str, float]:
    """rules_summary sur toutes les vues, puis avec le cadrage conseillé d'après l'angle réel (préfixe framing_)."""
    framing = table["view_angle_signed"].between(*FRAMING_DEG)
    scores = rules_summary(table["errors"], errors)
    framed = rules_summary(table.loc[framing, "errors"], errors[framing])
    return scores | {f"framing_{name}": value for name, value in framed.items()}


def evaluate(table: pd.DataFrame, predicted: pd.Series) -> dict[str, float]:
    """Mesures C8 de types prédits : exactitude correct / incorrect, rappel des incorrects, fausses alertes, F1 de
    chaque code et F1 moyen (f1_macro), sur toutes les vues puis avec le cadrage conseillé."""
    return _scores(table, as_errors(predicted))


def rules_baseline(table: pd.DataFrame) -> dict[str, float]:
    """Mêmes mesures pour la baseline par règles de M3.8 (seuils réglés sans la personne jugée)."""
    return _scores(table, rules_leave_one_person_out(table))


def fit_final(table: pd.DataFrame, grid: tuple[dict, ...] | None = None) -> tuple[RandomForestClassifier, dict]:
    """Modèle livré : réglages choisis par participant sur toutes les personnes, puis entraînement sur toutes."""
    params = choose_params(table, grid)
    return make_model(params).fit(table[MODEL_FEATURES], table["type"]), params


def counting_mae(datasets_dir: str | Path) -> float:
    """rep_count_mae (C8) : erreur absolue moyenne de comptage par bloc analysable de REHAB26, réglages du comptage
    choisis sans la personne jugée (M3.8). Le comptage ne dépend pas du modèle."""
    features, visible, reps = sequence_features(datasets_dir)
    usable = arm_blocks(reps, visible).query("analysable")
    return count_summary(leave_one_person_out(usable, count_grid(features, usable)))["rep_count_mae"]


def mlflow_metrics(scores: dict[str, float], rep_count_mae: float) -> dict[str, float]:
    """Métriques d'un essai : celles exigées par C8 (f1_macro, recall_incorrect, rep_count_mae, f1_<CODE>), puis les
    autres mesures (exactitude, fausses alertes, cadrage conseillé). ValueError s'il en manque une."""
    metrics = {**scores, "rep_count_mae": rep_count_mae}
    missing = [name for name in (*REQUIRED_METRICS, *(f"f1_{code}" for code in RULES)) if name not in metrics]
    if missing:
        raise ValueError(f"métriques C8 manquantes : {', '.join(missing)}")
    return {name: float(value) for name, value in metrics.items()}


def log_run(scores: dict[str, float], rep_count_mae: float, params: dict, rows: int) -> str:
    """Enregistre un essai dans l'expérience arm-abduction-classifier du serveur MLflow désigné par
    MLFLOW_TRACKING_URI (conventions C8 : métriques et tags obligatoires) ; rend son identifiant. Le modèle lui-même
    est publié dans le registre en M3.11."""
    import mlflow  # import local : seul l'entraînement a besoin de MLflow

    mlflow.set_experiment(EXPERIMENT[Exercise.ARM_ABDUCTION])
    with mlflow.start_run(run_name="random-forest") as run:
        mlflow.set_tags({"owner": OWNER, "dataset": DATASET, "split": SPLIT_TAG_VALUE, "task": "M3.10",
                         "model_type": "RandomForestClassifier"})
        mlflow.log_params({**params, "n_estimators": N_TREES, "class_weight": "balanced_subsample",
                           "features": len(MODEL_FEATURES), "rows": rows})
        mlflow.log_metrics(mlflow_metrics(scores, rep_count_mae))
    return run.info.run_id


def video_inputs(world: np.ndarray, image: np.ndarray, fps: float) -> pd.DataFrame:
    """Entrées du modèle (MODEL_FEATURES) pour chaque répétition comptée dans une vidéo, comme le fera le module du
    bras (M3.12) : points nettoyés, comptage de M3.8, résumé de chaque répétition, angle de vue de toute la vidéo."""
    world = clean(world)
    features = arm_features(world, clean(image))
    view = signed_view_angle(world)
    rows = [{**repetition_features(features, start, end), "view_angle_estimated": view}
            for start, end in count_repetitions(features["arm_trunk_angle"].to_numpy(), fps)]
    return pd.DataFrame(rows, columns=MODEL_FEATURES)


def calibration_check(model: RandomForestClassifier, videos_dir: str | Path | None = None,
                      ground_truth: str | Path | None = None) -> pd.DataFrame:
    """Le modèle sur les vidéos de calibration de M3.9 (la seule personne dont on peut regarder les résultats) :
    répétitions comptées et types prédits, à côté de la vérité terrain. Les vidéos de test ne sont jamais lues :
    elles servent à l'évaluation finale du Sprint 4."""
    from ai.core import analyze as analysis
    from ai.training.arm_abduction import real_videos

    truth = real_videos.load_ground_truth(ground_truth or real_videos.GROUND_TRUTH)
    videos_dir = videos_dir or default_videos_dir()
    rows = []
    for row in truth[truth["group"] == "calibration"].to_dict("records"):
        path = str(video_path(videos_dir, row["video"]))
        points = analysis.pose_extractor()(path)
        fps = float(points.get("fps") or analysis.read_video_info(path).fps)
        inputs = video_inputs(points["world"], points["image"], fps)
        types = list(model.predict(inputs)) if len(inputs) else []
        rows.append({"vidéo": row["video"], "attendu": f"{row['repetitions']} × {row['error'] or 'CORRECT'}",
                     "comptées": len(types),
                     "prédit": ", ".join(f"{kind} ×{n}" for kind, n in Counter(types).most_common()) or "—"})
    return pd.DataFrame(rows)


def comparison(rf: dict[str, float], rules: dict[str, float]) -> pd.DataFrame:
    """Tableau règles (M3.8) / Random Forest, mêmes mesures."""
    names = ["f1_macro", "framing_f1_macro", "recall_incorrect", "false_alarms", "accuracy",
             *(f"f1_{code}" for code in RULES)]
    return pd.DataFrame({"règles (M3.8)": [rules[n] for n in names], "Random Forest": [rf[n] for n in names]},
                        index=names)


def main(argv: list[str] | None = None) -> int:
    """Évalue le Random Forest sur REHAB26 (validation croisée imbriquée par participant) et le compare aux règles ;
    avec --mlflow, enregistre l'essai ; avec --calibration, applique le modèle final aux vidéos de calibration."""
    parser = argparse.ArgumentParser(description="Random Forest du bras (M3.10), appris et mesuré sur REHAB26.")
    parser.add_argument("datasets", nargs="?", default=None, help="dossier des jeux (défaut : KINE_DATASETS)")
    parser.add_argument("--mlflow", action="store_true", help="enregistrer l'essai dans MLflow (MLFLOW_TRACKING_URI)")
    parser.add_argument("--calibration", action="store_true", help="appliquer le modèle aux vidéos de calibration")
    args = parser.parse_args(argv)
    datasets = args.datasets or os.environ.get("KINE_DATASETS") or REPO.parent / "datasets"
    table = feature_table(datasets)
    predicted, chosen = cross_validated_types(table)
    scores = evaluate(table, predicted)
    print(f"{len(table)} répétitions × caméras, {table['person'].nunique()} personnes, chaque personne jugée par un "
          "modèle entraîné sans elle :")
    print(comparison(scores, rules_baseline(table)).to_string())
    print("\nRéglages retenus pour chaque personne jugée :\n" + chosen.to_string(index=False))
    if args.mlflow or args.calibration:
        model, params = fit_final(table)
        print(f"\nModèle final (toutes les personnes) : {params}")
        if args.mlflow:
            print("Essai MLflow :", log_run(scores, counting_mae(datasets), params, len(table)))
        if args.calibration:
            print("\nVidéos de calibration :\n" + calibration_check(model).to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
