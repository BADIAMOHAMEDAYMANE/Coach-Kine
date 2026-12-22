"""Tests de l'entraînement du Random Forest du squat (ai/training/squat/train.py, M2.11).

Données fabriquées : chaque erreur décale sa variable de référence (dataset.KEY_VARIABLES), quatre personnes. Le test
REHAB26 (ignoré si le jeu est absent) vérifie que le modèle fait mieux que la baseline par règles.
"""

import numpy as np
import pandas as pd
import pytest

from ai.core import analyze as analysis
from ai.exercises.squat import FEATURES, MODEL_FEATURES, REP_STATS, RULES
from ai.tests.test_squat_counting import squat_video
from ai.tests.test_squat_features import DATASETS, HAS_REHAB26
from ai.training.squat import train
from ai.training.squat.dataset import KEY_VARIABLES
from coach_contracts.conventions import Exercise
from coach_contracts.mlflow_conventions import EXPERIMENT, REQUIRED_METRICS, REQUIRED_TAGS, SPLIT_TAG_VALUE

PEOPLE = ("p1", "p2", "p3", "p4")
ONE = {"min_samples_leaf": (1,), "max_features": ("sqrt",)}  # grille d'un seul point : tests rapides


@pytest.fixture(autouse=True)
def few_trees(monkeypatch):
    """20 arbres au lieu de 300 : même code, tests rapides."""
    monkeypatch.setattr(train, "N_TREES", 20)


def fake_table(per_class: int = 6, seed: int = 0) -> pd.DataFrame:
    """Une ligne par répétition : clés (séquence, caméra, personne), 55 variables de bruit, la variable de référence
    de l'erreur décalée de +4."""
    rng = np.random.default_rng(seed)
    rows = []
    for person in PEOPLE:
        for label in train.CLASSES:
            for _ in range(per_class):
                row = dict(zip(MODEL_FEATURES, rng.normal(size=len(MODEL_FEATURES)), strict=True))
                if label != train.CORRECT:
                    row[KEY_VARIABLES[label]] += 4.0
                rows.append(
                    {
                        "seq": len(rows) // 3,
                        "cam": len(rows) % 3,
                        "person": person,
                        "type": label,
                        "errors": [] if label == train.CORRECT else [label],
                        "view_angle": rng.uniform(0, 90),
                        **row,
                    }
                )
    return pd.DataFrame(rows)


def test_model_features_follow_the_repetition_summary():
    assert len(MODEL_FEATURES) == len(FEATURES) * len(REP_STATS) == 55
    assert set(KEY_VARIABLES.values()) <= set(MODEL_FEATURES)
    assert list(train.CLASSES) == ["CORRECT", *RULES]  # ordre du catalogue


def test_each_person_is_predicted_by_a_model_that_never_saw_them():
    table = fake_table()
    result = train.cross_validate(table, grid=ONE)
    assert result.predicted.notna().all()
    assert set(result.trained_on) == set(PEOPLE)
    for person, seen in result.trained_on.items():
        assert person not in seen and len(seen) == len(PEOPLE) - 1


def test_tuning_never_sees_the_test_person():
    table, received = fake_table(), {}

    def spy(known, features, grid):
        received[len(received)] = set(known["person"])
        return train.tune(known, features, grid)

    result = train.cross_validate(table, grid=ONE, tuner=spy)
    tested = list(result.trained_on)
    assert all(tested[k] not in people for k, people in received.items())


def test_separable_errors_are_found_and_metrics_follow_c8():
    table = fake_table()
    result = train.cross_validate(table, grid=ONE)
    scores = train.summary(table, result.predicted)
    assert {"f1_macro", "recall_incorrect", *(f"f1_{code}" for code in RULES)} <= set(scores)
    assert scores["f1_macro"] > 0.8  # chaque erreur a sa variable : le modèle la retrouve chez une inconnue
    assert set(train.per_person(table, result.predicted).index) == set(PEOPLE)
    assert train.confusion(table, result.predicted).to_numpy().sum() == len(table)


def test_predictions_become_c4_error_lists_and_are_reproducible():
    assert list(train.to_errors(["CORRECT", "KNEES_INSIDE"])) == [[], ["KNEES_INSIDE"]]
    table = fake_table()
    first = train.cross_validate(table, grid=ONE).predicted
    assert first.equals(train.cross_validate(table, grid=ONE).predicted)
    assert set(first) <= set(train.CLASSES)


def test_probabilities_and_threshold_trade_false_alarms_for_missed_errors():
    table = fake_table()
    result = train.cross_validate(table, grid=ONE)
    assert list(result.probabilities.columns) == list(train.CLASSES)
    assert np.allclose(result.probabilities.sum(axis=1), 1)
    assert (train.with_threshold(result.probabilities, 0.0) == train.CORRECT).all()  # P(correct) jamais sous 0
    flagged = [(train.with_threshold(result.probabilities, t) != train.CORRECT).sum() for t in (0.1, 0.5, 0.9)]
    assert flagged == sorted(flagged)  # seuil plus haut : plus d'erreurs annoncées (et plus de fausses alertes)
    below = result.probabilities[train.CORRECT] < 0.5
    assert (train.with_threshold(result.probabilities, 0.5) != train.CORRECT).eq(below).all()


def test_each_model_gets_its_own_threshold_under_the_cap():
    curve = pd.DataFrame(
        {
            "threshold": [0.01, 0.05, 0.10, 0.15],
            "recall_incorrect": [0.40, 0.49, 0.62, 0.69],
            "false_alarms": [0.02, 0.06, 0.13, 0.187],
        }
    )
    assert train.choose_threshold(curve, 0.15)["threshold"] == 0.10  # le plus d'erreurs sous le plafond
    assert train.choose_threshold(curve, 0.13)["threshold"] == 0.10  # plafond atteint tout juste : admis
    assert train.choose_threshold(curve, 0.01) is None  # aucun seuil sous le plafond
    assert list(train.THRESHOLDS[:5]) == [0.01, 0.02, 0.03, 0.04, 0.05]  # bas de la grille au pas de 0,01
    table = fake_table()
    probabilities = train.cross_validate(table, grid=ONE).probabilities
    threshold, under_cap = train.own_threshold(table, probabilities, cap=1.0)  # tout seuil admis : le plus haut rappel
    assert under_cap and threshold in train.THRESHOLDS
    assert train.own_threshold(table, probabilities, cap=-1.0) == (train.CONFIDENCE_THRESHOLD, False)  # secours
    curve = train.threshold_curve(table, probabilities)
    assert len(curve) == len(train.THRESHOLDS) and curve["false_alarms"].is_monotonic_increasing


def test_tune_picks_the_best_point_of_the_grid():
    # Feuilles d'au moins 60 lignes sur 108 lignes d'entraînement : le modèle ne peut plus séparer les erreurs
    params = train.tune(fake_table(), grid={"min_samples_leaf": (60, 1), "max_features": ("sqrt",)})
    assert params == {"min_samples_leaf": 1, "max_features": "sqrt"}


def test_log_run_writes_the_c8_metrics_tags_and_a_loadable_model(tmp_path):
    mlflow = pytest.importorskip("mlflow")
    table = fake_table()
    model, params = train.fit_final(table, grid=ONE)
    metrics = {**train.summary(table, train.cross_validate(table, grid=ONE).predicted), "rep_count_mae": 0.05}
    uri = "sqlite:///" + (tmp_path / "mlflow.db").as_posix()
    run_id = train.log_run(model, params, metrics, {"importances": train.importances(model).to_frame()}, uri).run_id
    run = mlflow.get_run(run_id)
    assert mlflow.get_experiment(run.info.experiment_id).name == EXPERIMENT[Exercise.SQUAT]
    assert set(REQUIRED_METRICS) | {f"f1_{code}" for code in RULES} <= set(run.data.metrics)
    assert set(REQUIRED_TAGS) <= set(run.data.tags) and run.data.tags["split"] == SPLIT_TAG_VALUE
    assert {"python_version", "numpy_version", "pandas_version", "sklearn_version"} <= set(run.data.tags)
    assert run.data.tags["task"] == "M2.11" and run.data.tags["run_kind"] == "training"
    assert len(run.data.tags["git_commit"]) == 40 and run.data.tags["git_dirty"] in ("true", "false")
    loaded = mlflow.sklearn.load_model(f"runs:/{run_id}/model")
    assert list(loaded.predict(table[list(MODEL_FEATURES)].head(3))) == list(
        model.predict(table[list(MODEL_FEATURES)].head(3))
    )
    assert mlflow.MlflowClient().search_registered_models() == []  # sans --publish : rien dans le registre


def test_default_tracking_uri_reads_the_environment(monkeypatch):
    monkeypatch.setenv("MLFLOW_TRACKING_URI", "http://mlflow:5000")
    assert train.default_tracking_uri() == "http://mlflow:5000"
    monkeypatch.delenv("MLFLOW_TRACKING_URI")
    assert train.default_tracking_uri().startswith("sqlite:///") and train.default_tracking_uri().endswith(
        "mlruns/mlflow.db"
    )


def test_video_repetitions_counts_and_labels_each_squat(monkeypatch):
    world, image = squat_video([60, 150, 240])
    monkeypatch.setattr(analysis, "pose_extractor", lambda: lambda path: {"world": world, "image": image, "fps": 30.0})
    model, _ = train.fit_final(fake_table(), grid=ONE)
    reps = train.video_repetitions(model, "calibration.mp4")
    assert len(reps) == 3 and set(reps["predicted"]) <= set(train.CLASSES)
    assert reps["probability"].between(0, 1).all() and (reps["start_s"] < reps["end_s"]).all()


@pytest.mark.skipif(not HAS_REHAB26, reason="jeu REHAB26 absent")
def test_rehab26_forest_beats_the_rules():
    from ai.training.squat.counting import rules_leave_one_person_out, rules_summary
    from ai.training.squat.dataset import feature_table

    table = feature_table(DATASETS)
    rules = rules_summary(table["errors"], rules_leave_one_person_out(table))
    forest = train.summary(table, train.cross_validate(table, grid=ONE).predicted)
    assert forest["f1_macro"] > rules["f1_macro"] and forest["recall_incorrect"] > rules["recall_incorrect"]
