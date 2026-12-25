"""Random Forest du squat (M2.11, propriétaire : M2) : entraînement sur REHAB26, évaluation par participant, MLflow.

Le modèle dit, pour chaque répétition comptée, si le squat est correct et sinon quelle erreur : une classe parmi
CLASSES (CORRECT + les 5 codes C5 du squat ; dans REHAB26, une répétition de squat n'a qu'une erreur). Entrées : les
55 variables de la répétition (squat.MODEL_FEATURES, calculées par repetition_features).

Évaluation (C8) : une personne de côté, chacune à son tour (participant_split) ; les trois caméras d'une répétition
restent ensemble. Le réglage des paramètres se fait à l'intérieur des quatre autres personnes (validation imbriquée) :
la personne de test n'intervient jamais. Mêmes métriques que la baseline par règles (counting.rules_summary) :
comparaison directe. Le modèle final est entraîné sur les cinq personnes et enregistré dans MLflow (expérience
squat-classifier, métriques et tags obligatoires C8, versions des bibliothèques, réglages retenus pour chaque personne).
Autres modèles : --model choisit un candidat de candidates.py (Random Forest par défaut) ; chaque entraînement est
un essai « training » avec son modèle, que compare_models.py compare ensuite. Publication : avec --publish, le modèle
final devient une nouvelle version de squat-classifier, le challenger ; il ne prend l'alias production, celui que
charge analyze() (M3.12), que s'il passe les quatre contrôles de la porte champion / challenger (promotion.py).
Seuil de décision (M2.15) : il dépend du modèle. Chaque entraînement choisit le sien sur ses probabilités « une
personne de côté » (own_threshold : le plus d'erreurs repérées avec au plus FALSE_ALARM_CAP de fausses alertes), mesure
le modèle à ce seuil, tel qu'il servirait, et le pose sur le modèle final (squat.THRESHOLD_ATTRIBUTE) : le module
le relit (squat.model_threshold). Chaque essai garde aussi ces probabilités (probabilities.csv) : la porte rejuge ainsi
le champion à son propre seuil.

Le notebook notebooks/M2.11_random_forest_squat.ipynb lit ce code. Lancement, depuis la racine du dépôt :
    python -m ai.training.squat.train                            # Random Forest, ≈ 3 min ; jeu en argument, sinon
                                                                 # KINE_DATASETS ou ../datasets
    python -m ai.training.squat.train --model gradient_boosting  # un autre candidat (≈ 13 min)
    python -m ai.training.squat.train --publish                  # … challenger, en production s'il passe la porte
    python -m ai.training.squat.train --cap 0.20                 # autre plafond de fausses alertes pour le seuil
Essais MLflow : tracking.py (serveur, expérience squat-classifier, tags communs).
"""

import argparse
import os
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
    CONFIDENCE_THRESHOLD,
    CORRECT,
    DECISION_RULE,
    MODEL_FEATURES,
    THRESHOLD_ATTRIBUTE,
    classify,
    model_probabilities,
    model_threshold,
    repetition_summaries,
)
from ai.training.squat.candidates import DEFAULT as DEFAULT_CANDIDATE
from ai.training.squat.candidates import Candidate, candidates
from ai.training.squat.counting import rules_summary
from ai.training.squat.dataset import VIEW_BINS, view_bin
from ai.training.squat.promotion import CHALLENGER_ALIAS, promote
from ai.training.squat.tracking import (  # noqa: F401 (default_tracking_uri : importée par le module du bras)
    DATASET_TAG,
    REPO,
    default_tracking_uri,
    experiment_run,
    log_tables,
)
from coach_contracts.conventions import Exercise
from coach_contracts.mlflow_conventions import PRODUCTION_ALIAS, REGISTERED_MODEL, model_version_string

SEED = 0
N_TREES = 300
PARAM_GRID = {"min_samples_leaf": (1, 5), "max_features": ("sqrt", 0.5)}  # petit réglage, validation imbriquée
PROBABILITY_KEYS = ("seq", "person", "cam")  # clés d'une répétition dans dataset.feature_table
TRUSTED_TYPES = ["sklearn.tree._tree.Tree"]  # arbres de notre propre entraînement (format skops de MLflow 3)
FALSE_ALARM_CAP = 0.15  # seuil du modèle : au plus 15 % de squats corrects signalés faux (M2.15)
# Seuils essayés : pas de 0,05 (pas plus fin : cinq personnes), et de 0,01 en bas de la grille pour les modèles qui
# placent P(CORRECT) bas (le gradient boosting)
THRESHOLDS = np.round(np.r_[0.01:0.05:0.01, np.arange(0.05, 1.0, 0.05)], 2)
TOLERANCE = 1e-9  # écarts d'arrondi des mesures


def make_model(**params) -> RandomForestClassifier:
    """Random Forest du squat : valeurs manquantes acceptées, classes pondérées (deux fois plus de squats corrects
    que de chaque erreur), résultat reproductible."""
    return RandomForestClassifier(n_estimators=N_TREES, class_weight="balanced", random_state=SEED, n_jobs=-1, **params)


def to_errors(predicted: Sequence[str]) -> pd.Series:
    """Classes prédites -> listes de codes C4 (vide pour CORRECT), comme les prédictions des règles."""
    return pd.Series([[] if label == CORRECT else [label] for label in predicted])


def _grid(grid: dict[str, Sequence]) -> list[dict]:
    return [dict(zip(grid, values, strict=True)) for values in product(*grid.values())]


def _out_of_fold(
    table: pd.DataFrame, features: Sequence[str], params: dict, factory: Callable[..., object] | None = None
) -> np.ndarray:
    """Classe prédite pour chaque ligne par un modèle qui n'a pas vu la personne de cette ligne."""
    factory = factory or make_model
    predicted = np.empty(len(table), dtype=object)
    for train, test in participant_split(table["person"].to_numpy()):
        model = factory(**params).fit(table.iloc[train][list(features)], table.iloc[train]["type"])
        predicted[test] = model.predict(table.iloc[test][list(features)])
    return predicted


def tune(
    table: pd.DataFrame,
    features: Sequence[str] = MODEL_FEATURES,
    grid: dict[str, Sequence] | None = None,
    factory: Callable[..., object] | None = None,
) -> dict:
    """Paramètres de la grille (PARAM_GRID par défaut) qui donnent le meilleur F1 macro, une personne de côté, sur
    les personnes de `table` seulement. `factory(**params)` construit le modèle (make_model par défaut : le Random
    Forest ; compare_models.py y passe les autres candidats)."""
    grid = grid or PARAM_GRID
    scores = []
    for params in _grid(grid):
        errors = to_errors(_out_of_fold(table, features, params, factory))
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


def cross_validate(
    table: pd.DataFrame,
    features: Sequence[str] = MODEL_FEATURES,
    grid: dict[str, Sequence] | None = None,
    tuner: Callable[..., dict] = tune,
    factory: Callable[..., object] | None = None,
) -> CrossValidation:
    """Une personne de côté, chacune à son tour : réglage (tuner) et entraînement sur les autres, prédiction sur
    elle. `table` : dataset.feature_table (une ligne par répétition et par caméra). `factory(**params)` construit le
    modèle (make_model par défaut) ; un tuner reçoit alors aussi `factory`."""
    result = CrossValidation(
        predicted=pd.Series(index=table.index, dtype=object),
        probabilities=pd.DataFrame(0.0, index=table.index, columns=list(CLASSES)),
    )
    for train, test in participant_split(table["person"].to_numpy()):
        person = str(table.iloc[test]["person"].iloc[0])
        known = table.iloc[train]
        params = tuner(known, features, grid, factory=factory) if factory else tuner(known, features, grid)
        model = (factory or make_model)(**params).fit(known[list(features)], known["type"])
        rows = table.iloc[test][list(features)]
        result.predicted.iloc[test] = model.predict(rows)
        result.probabilities.loc[rows.index, list(model.classes_)] = model.predict_proba(rows)
        result.params[person] = params
        result.trained_on[person] = sorted(known["person"].unique())
    return result


def with_threshold(probabilities: pd.DataFrame, threshold: float) -> pd.Series:
    """Classe annoncée avec la règle du module squat (squat.classify, DECISION_RULE) au seuil `threshold` : l'erreur
    la plus probable dès que la probabilité de CORRECT passe sous le seuil, sinon CORRECT."""
    return classify(probabilities, threshold)


def threshold_curve(
    table: pd.DataFrame, probabilities: pd.DataFrame, thresholds: Sequence[float] = THRESHOLDS
) -> pd.DataFrame:
    """Mesures (summary) avec la règle du module à chaque seuil de `thresholds` : une ligne par seuil."""
    return pd.DataFrame(
        [{"threshold": float(t), **summary(table, with_threshold(probabilities, float(t)))} for t in thresholds]
    )


def choose_threshold(curve: pd.DataFrame, cap: float = FALSE_ALARM_CAP) -> pd.Series | None:
    """Ligne de `curve` qui repère le plus d'erreurs avec au plus `cap` de fausses alertes (à égalité, le moins de
    fausses alertes) ; None si aucun seuil ne tient sous le plafond."""
    allowed = curve[curve["false_alarms"] <= cap + TOLERANCE]
    if allowed.empty:
        return None
    return allowed.sort_values(["recall_incorrect", "false_alarms"], ascending=[False, True]).iloc[0]


def own_threshold(table: pd.DataFrame, probabilities: pd.DataFrame, cap: float = FALSE_ALARM_CAP) -> tuple[float, bool]:
    """Seuil de décision propre au modèle, choisi sur ses probabilités « une personne de côté » sous le plafond
    `cap`, et s'il tient sous ce plafond. Aucun seuil sous le plafond : CONFIDENCE_THRESHOLD (le modèle sera
    mesuré, et jugé par la porte, avec plus de fausses alertes que le plafond)."""
    chosen = choose_threshold(threshold_curve(table, probabilities), cap)
    return (CONFIDENCE_THRESHOLD, False) if chosen is None else (float(chosen["threshold"]), True)


def probability_table(table: pd.DataFrame, probabilities: pd.DataFrame) -> pd.DataFrame:
    """Probabilités « une personne de côté » de chaque répétition, avec ses clés (séquence, personne, caméra) :
    enregistrées dans l'essai pour que la porte rejuge ce modèle avec une autre règle ou un autre seuil."""
    return pd.concat([table[list(PROBABILITY_KEYS)], probabilities[list(CLASSES)]], axis=1)


def summary(table: pd.DataFrame, predicted: pd.Series) -> dict[str, float]:
    """Métriques C8 (f1_macro, recall_incorrect, f1_<CODE>) et fausses alertes, calculées comme pour les règles."""
    return rules_summary(table["errors"].reset_index(drop=True), to_errors(predicted.to_numpy()))


def per_person(table: pd.DataFrame, predicted: pd.Series) -> pd.DataFrame:
    """F1 macro, rappel des incorrects et fausses alertes pour chaque personne (vue comme une inconnue)."""
    rows = {
        person: summary(table[table["person"] == person], predicted[table["person"] == person])
        for person in sorted(table["person"].unique())
    }
    return pd.DataFrame(rows).T[["f1_macro", "recall_incorrect", "false_alarms"]]


def per_view(table: pd.DataFrame, predicted: pd.Series) -> pd.DataFrame:
    """Mêmes métriques par tranche d'angle de vue de la caméra (dataset.VIEW_BINS)."""
    bins = table["view_angle"].map(view_bin)
    rows = {name: summary(table[bins == name], predicted[bins == name]) for name in VIEW_BINS if (bins == name).any()}
    return pd.DataFrame(rows).T[["f1_macro", "recall_incorrect", "false_alarms"]]


def confusion(table: pd.DataFrame, predicted: pd.Series) -> pd.DataFrame:
    """Matrice de confusion : vraie classe (lignes) contre classe prédite (colonnes), dans l'ordre CLASSES."""
    return pd.DataFrame(
        confusion_matrix(table["type"], predicted, labels=list(CLASSES)), index=list(CLASSES), columns=list(CLASSES)
    )


def fit_final(
    table: pd.DataFrame,
    features: Sequence[str] = MODEL_FEATURES,
    grid: dict[str, Sequence] | None = None,
    factory: Callable[..., object] | None = None,
) -> tuple[object, dict]:
    """Modèle final : paramètres réglés sur les cinq personnes (une de côté), entraîné sur toutes. `factory` :
    make_model (le Random Forest) par défaut."""
    params = tune(table, features, grid, factory) if factory else tune(table, features, grid)
    return (factory or make_model)(**params).fit(table[list(features)], table["type"]), params


def importances(model) -> pd.Series:
    """Importance de chaque variable dans le modèle, de la plus utile à la moins utile (modèles à arbres qui la
    donnent ; série vide sinon)."""
    if not hasattr(model, "feature_importances_"):
        return pd.Series(dtype=float)
    return pd.Series(model.feature_importances_, index=model.feature_names_in_).sort_values(ascending=False)


def video_probabilities(model, video_path: str | Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Répétitions comptées sur une vraie vidéo (temps et résumé, une ligne par répétition) et probabilité de
    chaque classe selon le modèle, exactement comme dans le module squat (repetition_summaries,
    model_probabilities). Pour les vidéos de calibration seulement : une vidéo de test ne sert qu'à l'évaluation
    finale."""
    points = analysis.pose_extractor()(str(video_path))
    fps = float(points["fps"])
    bounds, summaries, profile = repetition_summaries(points["world"], points["image"], fps)
    times = pd.DataFrame(
        [{"start_s": round(start / fps, 1), "end_s": round((end + 1) / fps, 1)} for start, end in bounds],
        columns=["start_s", "end_s"],
    )
    reps = pd.concat([times, summaries], axis=1)
    if reps.empty:
        return reps, pd.DataFrame(columns=list(CLASSES), dtype=float)
    return reps, model_probabilities(model, summaries, profile)


def video_repetitions(model, video_path: str | Path) -> pd.DataFrame:
    """Répétitions comptées sur une vraie vidéo et classe annoncée pour chacune (avec sa probabilité), comme le
    module squat : classify au seuil du modèle (squat.model_threshold)."""
    reps, probabilities = video_probabilities(model, video_path)
    if reps.empty:
        return reps.assign(predicted=pd.Series(dtype=object), probability=pd.Series(dtype=float))
    predicted = classify(probabilities, model_threshold(model))
    chosen = [probabilities.at[row, label] for row, label in predicted.items()]
    return reps.assign(predicted=predicted.to_numpy(), probability=np.round(chosen, 2))


def trusted_types(model) -> list[str]:
    """Types du modèle que le format skops de MLflow 3 doit accepter au chargement : ceux de notre propre
    entraînement (TRUSTED_TYPES pour le Random Forest)."""
    from skops.io import dumps, get_untrusted_types

    return sorted(set(TRUSTED_TYPES) | set(get_untrusted_types(data=dumps(model))))


def model_size_mb(model, publishable: bool = True) -> float:
    """Taille du modèle tel qu'il est enregistré (format skops, ou format natif de XGBoost), en Mo : contrôle de
    compatibilité de la porte (mémoire de la VM)."""
    if not publishable:
        return round(len(model.model_.get_booster().save_raw()) / 1e6, 2)
    from skops.io import dumps

    return round(len(dumps(model)) / 1e6, 2)


def log_run(
    model,
    params: dict,
    metrics: dict[str, float],
    tables: dict[str, pd.DataFrame],
    tracking_uri: str | None = None,
    publish: bool = False,
    candidate: Candidate | None = None,
    cap: float = FALSE_ALARM_CAP,
    under_cap: bool | None = None,
    extra_tags: dict[str, str] | None = None,
):
    """Enregistre un entraînement (essai « training ») dans l'expérience squat-classifier : paramètres, métriques
    (dont les obligatoires C8), tags communs (tracking.experiment_run) et du candidat, tableaux (CSV) et modèle final
    avec un exemple d'entrée (noms des variables). Un candidat publiable est enregistré au format scikit-learn (celui
    qu'analyze() relit), XGBoost dans son format natif. Avec `publish`, le modèle devient aussi une nouvelle version
    du modèle enregistré squat-classifier, sans alias : promotion.promote() décide de la suite. Paramètres du seuil :
    `threshold` (celui du modèle, squat.model_threshold), `false_alarm_cap` (`cap`) et, si connu, `threshold_under_cap`.
    `extra_tags` : étiquettes en plus (essais lancés par la chaîne d'entraînement continu, retrain.py).
    Rend les informations du modèle enregistré (ModelInfo de MLflow : run_id, registered_model_version)."""
    import mlflow  # import local : seul l'enregistrement a besoin de MLflow

    candidate = candidate or candidates()[DEFAULT_CANDIDATE]
    registered = REGISTERED_MODEL[Exercise.SQUAT] if publish else None
    with experiment_run(
        "training",
        "M2.12" if publish else "M2.11",
        candidate.name,
        tracking_uri,
        tags={
            "model_type": candidate.model_type,
            "candidate": candidate.name,
            "publishable": str(candidate.publishable).lower(),
            **(extra_tags or {}),
        },
    ):
        mlflow.log_params(
            {
                "model": candidate.model_type,
                "features": len(model.feature_names_in_),
                "decision_rule": DECISION_RULE,
                "threshold": model_threshold(model),
                "false_alarm_cap": cap,
                **({} if under_cap is None else {"threshold_under_cap": str(under_cap).lower()}),
                **params,
                **(
                    {"n_estimators": N_TREES, "class_weight": "balanced"} if candidate.name == DEFAULT_CANDIDATE else {}
                ),
            }
        )
        mlflow.log_metrics({key: float(value) for key, value in metrics.items()})
        mlflow.log_metric("model_size_mb", model_size_mb(model, candidate.publishable))
        log_tables(tables)
        if not candidate.publishable:  # XGBoost : son format natif, et les noms de ses classes numérotées
            mlflow.log_text("\n".join(map(str, model.classes_)), "classes.txt")
            return mlflow.xgboost.log_model(model.model_, name="model")
        example = pd.DataFrame([np.zeros(len(model.feature_names_in_))], columns=model.feature_names_in_)
        return mlflow.sklearn.log_model(
            model,
            name="model",
            input_example=example,
            skops_trusted_types=trusted_types(model),
            registered_model_name=registered,
        )


@dataclass
class TrainingOutcome:
    """Résultat d'un entraînement : essai MLflow et, s'il a été publié, version, décision de la porte et contrôles."""

    run_id: str
    candidate: str
    metrics: dict[str, float]
    threshold: float
    version: str | None = None  # « squat-classifier@N » si publié
    promoted: bool = False  # alias production posé sur cette version
    decision: str | None = None  # accepted, refused ou forced (porte)
    dry_run: bool = False
    checks: list = field(default_factory=list)


def train_on(
    table: pd.DataFrame,
    rules: dict[str, float],
    counting: dict[str, float],
    candidate: Candidate,
    cap: float = FALSE_ALARM_CAP,
    publish: bool = False,
    force: bool = False,
    dry_run: bool = False,
    calibration: Callable[..., tuple[int, int]] | None = None,
    extra_tags: dict[str, str] | None = None,
) -> TrainingOutcome:
    """Un entraînement complet sur `table` (dataset.feature_table) : évaluation par participant, seuil propre au
    modèle, modèle final et essai MLflow ; avec `publish`, version publiée puis porte champion / challenger
    (promotion.promote ; `dry_run` : contrôles sans déplacer les alias). `rules` : mesures de la baseline par règles ;
    `counting` : mesures du comptage (rep_count_mae) ; `calibration` : compteur de fausses alertes de la porte
    (promotion.calibration_false_alarms par défaut, sur les vidéos de calibration). Partagé par main() et par la chaîne
    d'entraînement continu (retrain.py)."""
    result = cross_validate(table, grid=candidate.grid, factory=candidate.factory)
    threshold, under_cap = own_threshold(table, result.probabilities, cap)
    predicted = with_threshold(result.probabilities, threshold)  # comme le module, au seuil de ce modèle
    scores = summary(table, predicted)
    model, params = fit_final(table, grid=candidate.grid, factory=candidate.factory)
    setattr(model, THRESHOLD_ATTRIBUTE, threshold)  # relu par le module (squat.model_threshold)
    metrics = {**scores, "rep_count_mae": counting["rep_count_mae"], **{f"rules_{k}": v for k, v in rules.items()}}
    people = per_person(table, predicted)
    tables = {
        "confusion": confusion(table, predicted),
        "per_person": people,
        "per_view": per_view(table, predicted),
        "reglages_par_personne": pd.DataFrame(result.params).T.rename_axis("personne_jugee"),
        "probabilities": probability_table(table, result.probabilities),
    }
    if hasattr(model, "feature_importances_"):
        tables["importances"] = importances(model).to_frame("importance")
    logged = log_run(
        model,
        params,
        metrics,
        tables,
        publish=publish,
        candidate=candidate,
        cap=cap,
        under_cap=under_cap,
        extra_tags=extra_tags,
    )
    print(pd.DataFrame({"règles": rules, candidate.name: scores}).to_string())
    print(
        f"Seuil de {candidate.name} : {threshold:.2f} (règle {DECISION_RULE}, "
        + (
            f"au plus {cap:.0%} de fausses alertes)"
            if under_cap
            else f"aucun seuil sous {cap:.0%} de fausses alertes : seuil par défaut du module)"
        )
    )
    print(f"Comptage : {counting} ; paramètres : {params} ; essai MLflow {logged.run_id} ({default_tracking_uri()})")
    outcome = TrainingOutcome(logged.run_id, candidate.name, metrics, threshold, dry_run=dry_run)
    if publish:
        outcome.version = model_version_string(Exercise.SQUAT, int(logged.registered_model_version))
        outcome.promoted, outcome.decision, outcome.checks = promote(
            logged, metrics, people, candidate.publishable, table, force=force, calibration=calibration, dry_run=dry_run
        )
        for check in outcome.checks:
            print(f"  contrôle {check.name} : {check.status} — {check.detail}")
        if outcome.promoted:
            print(f"Modèle publié : {outcome.version} (alias {PRODUCTION_ALIAS}, décision {outcome.decision})")
        elif dry_run:
            print(f"Essai à blanc : la porte a répondu « {outcome.decision} » pour {outcome.version} ; alias inchangés")
        else:
            print(f"Version {outcome.version} refusée : alias {CHALLENGER_ALIAS}, pas {PRODUCTION_ALIAS}")
    return outcome


def main(argv: list[str] | None = None) -> str:
    """Un essai d'entraînement pour le modèle choisi (--model, le Random Forest par défaut) : évaluation par
    participant (comparée aux règles), comptage, modèle final et essai MLflow. Avec --publish, le modèle final devient
    le challenger et passe la porte champion / challenger (promotion.py) ; avec --dry-run en plus, la porte juge sans
    déplacer les alias. Rend l'id de l'essai."""
    available = candidates()
    parser = argparse.ArgumentParser(
        description="Modèle du squat, appris et mesuré sur REHAB26, enregistré dans MLflow."
    )
    parser.add_argument("datasets", nargs="?", default=None, help="dossier des jeux (défaut : KINE_DATASETS)")
    parser.add_argument(
        "--model",
        default=DEFAULT_CANDIDATE,
        choices=sorted(available),
        help=f"modèle à entraîner (défaut : {DEFAULT_CANDIDATE})",
    )
    parser.add_argument(
        "--publish",
        action="store_true",
        help="challenger : en production seulement s'il passe les quatre contrôles de la porte (promotion.py)",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="avec --publish : en production malgré un échec des "
        "contrôles 1 à 3 (noté sur la version) ; jamais sans le contrôle de compatibilité",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="avec --publish : la porte juge et note sa décision sur la version, sans jamais déplacer les alias",
    )
    parser.add_argument(
        "--cap",
        type=float,
        default=FALSE_ALARM_CAP,
        help=f"plafond de fausses alertes pour le seuil du modèle (défaut : {FALSE_ALARM_CAP})",
    )
    args = parser.parse_args(argv)
    candidate = available[args.model]
    if args.publish and not candidate.publishable:
        parser.error(f"{candidate.name} n'est pas publiable (voir candidates.py) : sans --publish")
    if args.dry_run and not args.publish:
        parser.error("--dry-run s'utilise avec --publish")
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
    features, reps = sequence_features(datasets_dir)
    blocks_table = blocks(reps)
    counting = count_summary(leave_one_person_out(blocks_table, count_grid(features, blocks_table)))
    outcome = train_on(
        table,
        rules,
        counting,
        candidate,
        cap=args.cap,
        publish=args.publish,
        force=args.force,
        dry_run=args.dry_run,
    )
    return outcome.run_id


if __name__ == "__main__":
    main()
