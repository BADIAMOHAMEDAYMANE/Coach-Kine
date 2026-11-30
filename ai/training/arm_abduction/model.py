"""Random Forest du bras (M3.10, propriétaire : M3) : une étiquette par répétition, apprise sur REHAB26.

Pour chaque répétition, le modèle dit « correcte » ou laquelle des 5 erreurs du catalogue C5 (REHAB26 n'en annote
qu'une par répétition). Il ne lit que ce qu'une vidéo de patient donne aussi : MODEL_FEATURES du module du bras, les
variables résumées de la répétition (M3.7) et l'angle de vue signé estimé sur le squelette. Aucune variable relative
aux autres répétitions de la vidéo : dans REHAB26, chaque bloc contient les six cas, ce qui gonfle ces variables à
l'évaluation, alors qu'une vidéo de patient peut n'en contenir qu'un (notebook M3.10).

Évaluation toujours par participant (C8, toolkit.participant_split) : chaque personne est jugée par un modèle entraîné
sans elle, et les réglages du modèle sont choisis de la même façon, parmi les seules personnes d'entraînement
(validation croisée imbriquée). Mesures comparables à la baseline par règles de M3.8 (counting.rules_summary) ;
essais enregistrés dans MLflow selon les conventions C8 (expérience arm-abduction-classifier), avec le modèle livré.
Publication (M3.11) : le modèle livré devient une nouvelle version du modèle enregistré arm-abduction-classifier, qui
prend l'alias production, celui que chargera analyze(). Serveur MLflow : MLFLOW_TRACKING_URI (Compose, ou DagsHub avec
MLFLOW_TRACKING_USERNAME et MLFLOW_TRACKING_PASSWORD, jamais écrits dans le code), sinon la base locale du squat
(mlruns/mlflow.db, hors Git).
Réglage des seuils (Sprint 3) : effet du seuil de confiance du module sur REHAB26, chaque personne jugée par un
modèle entraîné sans elle, puis modèle appliqué aux vidéos de calibration, répétition par répétition.

Lancement, depuis la racine du dépôt (dossier des jeux : argument, sinon KINE_DATASETS, sinon ../datasets) :
    python -m ai.training.arm_abduction.model                  # évaluation sur REHAB26, comparée aux règles
    python -m ai.training.arm_abduction.model --mlflow         # … puis essai et modèle enregistrés dans MLflow
    python -m ai.training.arm_abduction.model --publish        # … essai et modèle publié, alias production (M3.11)
    python -m ai.training.arm_abduction.model --calibration    # … puis réglage des seuils : REHAB26, vidéos p1
"""

import argparse
import os
import platform
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier

from ai.core.real_videos import default_videos_dir, video_path
from ai.core.toolkit import participant_split
from ai.exercises.arm_abduction import (
    CLASSES,
    CORRECT,
    MODEL_FEATURES,
    PROFILE_VIEW_DEG,
    RULES,
    analyze_arm_abduction,
    classify,
    model_probabilities,
    repetition_summaries,
    rule_errors,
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
from ai.training.squat.train import TRUSTED_TYPES, default_tracking_uri
from coach_contracts.conventions import Exercise
from coach_contracts.mlflow_conventions import (
    EXPERIMENT,
    PRODUCTION_ALIAS,
    REGISTERED_MODEL,
    REQUIRED_METRICS,
    SPLIT_TAG_VALUE,
    model_version_string,
)

REPO = Path(__file__).resolve().parents[3]
N_TREES = 300  # forêts jugées et livrées
SELECTION_TREES = 100  # forêts plus petites pour choisir les réglages : même classement, trois fois plus rapide
# Réglages essayés (le plus simple d'abord) : taille minimale des feuilles, part des variables tirée à chaque nœud
PARAM_GRID = tuple({"min_samples_leaf": leaf, "max_features": share} for leaf in (1, 3, 5) for share in ("sqrt", 0.5))
DEFAULT_PARAMS = {"min_samples_leaf": 1, "max_features": "sqrt"}  # valeurs par défaut de scikit-learn
FRAMING_DEG = (10.0, 60.0)  # cadrage conseillé (M3.7) : de biais, caméra du côté du bras droit
# Seuils de confiance du module comparés au Sprint 3 (classify) et mesures montrées pour chacun
THRESHOLDS = (0.0, 0.3, 0.35, 0.4, 0.45, 0.5, 0.6)
TRADEOFF_MEASURES = ("f1_macro", "framing_f1_macro", "recall_incorrect", "false_alarms", "f1_LOW_ABDUCTION")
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
    return types.map(lambda kind: [] if kind == CORRECT else [kind])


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


def person_out_probabilities(table: pd.DataFrame, chosen: pd.DataFrame) -> pd.DataFrame:
    """Probabilités de chaque classe (colonnes CLASSES) pour chaque répétition de `table`, chaque personne jugée par
    un modèle entraîné sans elle, avec les réglages retenus pour elle (`chosen` : second résultat de
    cross_validated_types, même découpage). Comme dans le module (model_probabilities), les erreurs de côté sont
    retirées des vues de profil. ValueError si `chosen` ne suit pas ce découpage."""
    folds, records = participant_split(table["person"].to_numpy()), chosen.to_dict("records")
    if len(records) != len(folds):
        raise ValueError(f"{len(records)} réglages pour {len(folds)} découpages par participant")
    profile = (table["view_angle_estimated"].abs() > PROFILE_VIEW_DEG).to_numpy()
    probabilities = pd.DataFrame(np.nan, index=table.index, columns=list(CLASSES))
    for (train, test), record in zip(folds, records, strict=True):
        judged = table.iloc[test]
        if record["person"] != ", ".join(sorted(judged["person"].unique())):
            raise ValueError(f"réglages de {record['person']} donnés pour un autre découpage")
        params = {key: value for key, value in record.items() if key != "person" and pd.notna(value)}
        model = make_model(params).fit(table.iloc[train][MODEL_FEATURES], table.iloc[train]["type"])
        for side_hidden in (False, True):
            rows = judged[profile[test] == side_hidden]
            if len(rows):
                probabilities.loc[rows.index] = model_probabilities(model, rows, profile=side_hidden)
    return probabilities


def threshold_tradeoff(table: pd.DataFrame, probabilities: pd.DataFrame,
                       thresholds: tuple[float, ...] | None = None) -> pd.DataFrame:
    """Effet du seuil de confiance du module (classify) : une ligne par seuil (THRESHOLDS par défaut) et les mesures
    TRADEOFF_MEASURES (F1 moyen des erreurs, aussi avec le cadrage conseillé ; répétitions incorrectes repérées ;
    répétitions correctes signalées à tort ; F1 de LOW_ABDUCTION), pour les probabilités de chaque répétition de
    `table` (person_out_probabilities : chaque personne jugée par un modèle entraîné sans elle)."""
    rows = []
    for threshold in thresholds or THRESHOLDS:
        scores = evaluate(table, classify(probabilities, threshold))
        rows.append({"seuil": threshold, **{name: scores[name] for name in TRADEOFF_MEASURES}})
    return pd.DataFrame(rows).set_index("seuil")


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


def environment() -> dict[str, str]:
    """Versions qui ont produit un essai (revue de M1, 22/11) : avec les mêmes versions, les chiffres se refont à
    l'identique."""
    import sklearn

    return {"python_version": platform.python_version(), "numpy_version": np.__version__,
            "pandas_version": pd.__version__, "sklearn_version": sklearn.__version__}


def log_run(scores: dict[str, float], rep_count_mae: float, model: RandomForestClassifier, params: dict,
            chosen: pd.DataFrame, rows: int, publish: bool = False, tracking_uri: str | None = None):
    """Enregistre un essai dans l'expérience arm-abduction-classifier du serveur MLflow `tracking_uri` (par défaut
    MLFLOW_TRACKING_URI, sinon la base locale mlruns/ du squat) : métriques et tags C8, versions des bibliothèques,
    réglages retenus pour chaque personne (CSV) et modèle livré (format skops, avec un exemple d'entrée). Avec
    `publish` (M3.11), le modèle devient une nouvelle version du modèle enregistré arm-abduction-classifier, qui prend
    l'alias production. Rend les informations du modèle enregistré (ModelInfo de MLflow : run_id,
    registered_model_version)."""
    import mlflow  # import local : seul l'entraînement a besoin de MLflow

    uri = tracking_uri or default_tracking_uri()
    mlflow.set_tracking_uri(uri)
    name = EXPERIMENT[Exercise.ARM_ABDUCTION]
    if mlflow.get_experiment_by_name(name) is None and uri.startswith("sqlite:///"):
        artifacts = Path(uri.removeprefix("sqlite:///")).parent / "artifacts"  # à côté de la base locale (M2.11)
        mlflow.create_experiment(name, artifact_location=artifacts.as_uri())
    mlflow.set_experiment(name)
    registered = REGISTERED_MODEL[Exercise.ARM_ABDUCTION] if publish else None
    with mlflow.start_run(run_name="random-forest"):
        mlflow.set_tags({"owner": OWNER, "dataset": DATASET, "split": SPLIT_TAG_VALUE,
                         "task": "M3.11" if publish else "M3.10", "model_type": "RandomForestClassifier",
                         **environment()})
        mlflow.log_params({**params, "n_estimators": N_TREES, "class_weight": "balanced_subsample",
                           "features": len(MODEL_FEATURES), "rows": rows})
        mlflow.log_metrics(mlflow_metrics(scores, rep_count_mae))
        mlflow.log_text(chosen.to_csv(index=False), "reglages_par_personne.csv")
        example = pd.DataFrame([np.zeros(len(MODEL_FEATURES))], columns=MODEL_FEATURES)
        logged = mlflow.sklearn.log_model(model, name="model", input_example=example,
                                          skops_trusted_types=TRUSTED_TYPES, registered_model_name=registered)
    if publish:
        mlflow.MlflowClient().set_registered_model_alias(registered, PRODUCTION_ALIAS, logged.registered_model_version)
    return logged


def calibration_check(model: RandomForestClassifier, videos_dir: str | Path | None = None,
                      ground_truth: str | Path | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Le modèle sur les vidéos de calibration de M3.9 (la seule personne dont on peut regarder les résultats), passé
    au module du bras comme le fait analyze(). Rend deux tableaux. Par vidéo : répétitions comptées et types
    annoncés, à côté de la vérité terrain. Par répétition, de quoi régler les seuils (Sprint 3) : angle maximal
    bras / tronc et marge à la règle LOW_ABDUCTION (positive : la règle se déclenche), probabilités de CORRECT et du
    type attendu, types annoncés par le modèle et par les règles. Les vidéos de test ne sont jamais lues : elles
    servent à l'évaluation finale du Sprint 4."""
    from ai.core import analyze as analysis
    from ai.training.arm_abduction import real_videos

    truth = real_videos.load_ground_truth(ground_truth or real_videos.GROUND_TRUTH)
    videos_dir = videos_dir or default_videos_dir()
    low_limit = RULES["LOW_ABDUCTION"][2]
    videos, repetitions = [], []
    for row in truth[truth["group"] == "calibration"].to_dict("records"):
        path = str(video_path(videos_dir, row["video"]))
        points = analysis.pose_extractor()(path)
        fps = float(points.get("fps") or analysis.read_video_info(path).fps)
        reps = analyze_arm_abduction(points["world"], points["image"], fps, model=model)
        expected, types = row["error"] or CORRECT, [rep.errors[0] if rep.errors else CORRECT for rep in reps]
        videos.append({"vidéo": row["video"], "attendu": f"{row['repetitions']} × {expected}", "comptées": len(types),
                       "prédit": ", ".join(f"{kind} ×{n}" for kind, n in Counter(types).most_common()) or "—"})
        if not reps:
            continue
        _, inputs, view = repetition_summaries(points["world"], points["image"], fps)
        profile = abs(view) > PROFILE_VIEW_DEG
        chances = model_probabilities(model, inputs, profile).to_dict("records")
        for rep, kind, summary, chance in zip(reps, types, inputs.to_dict("records"), chances, strict=True):
            peak = summary["arm_trunk_angle_peak"]
            repetitions.append({"vidéo": Path(row["video"]).name, "rép.": rep.index, "attendu": expected,
                                "angle max (°)": peak, "marge LOW_ABDUCTION (°)": low_limit - peak,
                                "P(CORRECT)": chance[CORRECT], "P(attendu)": chance[expected], "modèle": kind,
                                "règles": ", ".join(rule_errors(summary, profile=profile)) or CORRECT})
    return pd.DataFrame(videos), pd.DataFrame(repetitions)


def highest_threshold(repetitions: pd.DataFrame) -> float:
    """Plus haut seuil de confiance (exclu) qui garde chaque erreur attendue et bien annoncée des vidéos de
    calibration (second tableau de calibration_check) : la plus petite probabilité du type attendu parmi ces
    répétitions, 1 s'il n'y en a aucune. Au-delà, classify ne les annoncerait plus toutes."""
    if repetitions.empty:
        return 1.0
    found = repetitions[(repetitions["attendu"] != CORRECT) & (repetitions["modèle"] == repetitions["attendu"])]
    return float(found["P(attendu)"].min()) if len(found) else 1.0


def comparison(rf: dict[str, float], rules: dict[str, float]) -> pd.DataFrame:
    """Tableau règles (M3.8) / Random Forest, mêmes mesures."""
    names = ["f1_macro", "framing_f1_macro", "recall_incorrect", "false_alarms", "accuracy",
             *(f"f1_{code}" for code in RULES)]
    return pd.DataFrame({"règles (M3.8)": [rules[n] for n in names], "Random Forest": [rf[n] for n in names]},
                        index=names)


def main(argv: list[str] | None = None) -> int:
    """Évalue le Random Forest sur REHAB26 (validation croisée imbriquée par participant) et le compare aux règles ;
    avec --mlflow, enregistre l'essai et le modèle livré ; avec --publish, publie aussi ce modèle avec l'alias
    production (M3.11) ; avec --calibration, mesure l'effet du seuil de confiance sur REHAB26 et applique le modèle
    livré aux vidéos de calibration, répétition par répétition (réglage des seuils, Sprint 3)."""
    parser = argparse.ArgumentParser(description="Random Forest du bras (M3.10), appris et mesuré sur REHAB26.")
    parser.add_argument("datasets", nargs="?", default=None, help="dossier des jeux (défaut : KINE_DATASETS)")
    parser.add_argument("--mlflow", action="store_true", help="enregistrer l'essai et le modèle dans MLflow")
    parser.add_argument("--publish", action="store_true", help="--mlflow, puis modèle publié avec l'alias production")
    parser.add_argument("--calibration", action="store_true", help="régler les seuils : REHAB26 et calibration")
    args = parser.parse_args(argv)
    datasets = args.datasets or os.environ.get("KINE_DATASETS") or REPO.parent / "datasets"
    table = feature_table(datasets)
    predicted, chosen = cross_validated_types(table)
    scores = evaluate(table, predicted)
    print(f"{len(table)} répétitions × caméras, {table['person'].nunique()} personnes, chaque personne jugée par un "
          "modèle entraîné sans elle :")
    print(comparison(scores, rules_baseline(table)).to_string())
    print("\nRéglages retenus pour chaque personne jugée :\n" + chosen.to_string(index=False))
    if args.mlflow or args.publish or args.calibration:
        model, params = fit_final(table)
        print(f"\nModèle final (toutes les personnes) : {params}")
        if args.mlflow or args.publish:
            logged = log_run(scores, counting_mae(datasets), model, params, chosen, len(table), publish=args.publish)
            print("Essai MLflow :", logged.run_id)
            if args.publish:
                version = model_version_string(Exercise.ARM_ABDUCTION, int(logged.registered_model_version))
                print(f"Modèle publié : {version} (alias {PRODUCTION_ALIAS})")
        if args.calibration:
            tradeoff = threshold_tradeoff(table, person_out_probabilities(table, chosen))
            print("\nSeuil de confiance du module sur REHAB26 (chaque personne jugée par un modèle entraîné sans "
                  "elle) :\n" + tradeoff.to_string(float_format="{:.3f}".format))
            videos, repetitions = calibration_check(model)
            print("\nVidéos de calibration :\n" + videos.to_string(index=False))
            print("\nRépétitions des vidéos de calibration :\n"
                  + repetitions.to_string(index=False, float_format="{:.2f}".format))
            print("Erreurs attendues toutes annoncées tant que le seuil de confiance reste sous "
                  f"{highest_threshold(repetitions):.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
