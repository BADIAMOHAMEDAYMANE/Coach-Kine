"""Tests de l'entraînement du Random Forest du squat (ai/training/squat/train.py, M2.11).

Données fabriquées : chaque erreur décale sa variable de référence (dataset.KEY_VARIABLES), quatre personnes. Le test
REHAB26 (ignoré si le jeu est absent) vérifie que le modèle fait mieux que la baseline par règles.
"""

import os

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
    """Une ligne par répétition : 55 variables de bruit, la variable de référence de l'erreur décalée de +4."""
    rng = np.random.default_rng(seed)
    rows = []
    for person in PEOPLE:
        for label in train.CLASSES:
            for _ in range(per_class):
                row = dict(zip(MODEL_FEATURES, rng.normal(size=len(MODEL_FEATURES)), strict=True))
                if label != train.CORRECT:
                    row[KEY_VARIABLES[label]] += 4.0
                rows.append({"person": person, "type": label, "errors": [] if label == train.CORRECT else [label],
                             "view_angle": rng.uniform(0, 90), **row})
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
    assert list(train.with_threshold(result.probabilities, 0.0)) == list(
        result.probabilities.idxmax(axis=1))  # seuil nul : classe la plus probable
    assert (train.with_threshold(result.probabilities, 1.0) == train.CORRECT).all()  # jamais assez sûr
    flagged = [(train.with_threshold(result.probabilities, t) != train.CORRECT).sum() for t in (0.0, 0.5, 0.9)]
    assert flagged == sorted(flagged, reverse=True)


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
    assert list(loaded.predict(table[list(MODEL_FEATURES)].head(3))) == list(model.predict(
        table[list(MODEL_FEATURES)].head(3)))
    assert mlflow.MlflowClient().search_registered_models() == []  # sans --publish : rien dans le registre


@pytest.fixture
def command_line(tmp_path, monkeypatch):
    """La commande sur une table fabriquée (REHAB26 absent), un seul réglage, comptage et règles simulés, base
    MLflow temporaire désignée par l'environnement."""
    pytest.importorskip("mlflow")
    from ai.training.squat import counting, dataset

    monkeypatch.setenv("MLFLOW_TRACKING_URI", "sqlite:///" + (tmp_path / "mlflow.db").as_posix())
    table = fake_table()
    table["view_angle"] = table["view_angle"].round()  # angles entiers, comme les caméras de REHAB26 (VIEW_BINS)
    monkeypatch.setattr(train, "PARAM_GRID", ONE)  # un seul réglage : la commande va plus vite
    monkeypatch.setattr(dataset, "feature_table", lambda datasets: table)
    monkeypatch.setattr(counting, "rules_leave_one_person_out", lambda t: t["errors"])
    monkeypatch.setattr(counting, "sequence_features", lambda datasets: (None, None))
    monkeypatch.setattr(counting, "blocks", lambda reps: None)
    monkeypatch.setattr(counting, "count_grid", lambda features, blocks: None)
    monkeypatch.setattr(counting, "leave_one_person_out", lambda blocks, grid: None)
    monkeypatch.setattr(counting, "count_summary", lambda counts: {"rep_count_mae": 0.05})
    return table


@pytest.mark.filterwarnings("ignore::DeprecationWarning")  # avertissement interne de MLflow (SQLAlchemy)
def test_publication_goes_to_production_only_if_it_beats_the_champion(command_line, tmp_path, capsys):
    import mlflow

    from coach_contracts.mlflow_conventions import PRODUCTION_ALIAS, REGISTERED_MODEL, model_version_string

    name = REGISTERED_MODEL[Exercise.SQUAT]
    client = mlflow.MlflowClient(tracking_uri=os.environ["MLFLOW_TRACKING_URI"])  # base de ce test, pas la précédente
    first = train.main([str(tmp_path), "--publish"])  # aucun champion : la version 1 passe en production
    assert f"Modèle publié : {model_version_string(Exercise.SQUAT, 1)}" in capsys.readouterr().out
    train.main([str(tmp_path), "--publish"])  # même modèle, mêmes mesures : pas assez meilleur
    out = capsys.readouterr().out
    assert f"Version {model_version_string(Exercise.SQUAT, 2)} enregistrée sans l'alias" in out
    assert "pas assez meilleur" in out
    production = client.get_model_version_by_alias(name, PRODUCTION_ALIAS)
    assert int(production.version) == 1 and production.run_id == first  # le champion reste
    assert client.get_model_version(name, "2").tags["gate"] == "refused"
    forced = train.main([str(tmp_path), "--publish", "--force"])  # passer outre, et le noter
    version = client.get_model_version(name, "3")
    assert version.tags["gate"] == "forced" and version.tags["gate_reason"].startswith("forcé")
    assert client.get_model_version_by_alias(name, PRODUCTION_ALIAS).run_id == forced
    run = client.get_run(forced)
    assert run.data.tags["task"] == "M2.12" and run.data.metrics["rep_count_mae"] == pytest.approx(0.05)
    assert "reglages_par_personne.csv" in [item.path for item in client.list_artifacts(forced)]
    loaded = mlflow.sklearn.load_model(f"models:/{name}@{PRODUCTION_ALIAS}")  # ce que charge analyze() (M3.12)
    final, _ = train.fit_final(command_line)
    rows = command_line[list(MODEL_FEATURES)]
    assert list(loaded.predict(rows)) == list(final.predict(rows))


def test_gate_needs_a_clear_gain_without_more_false_alarms():
    champion = {"f1_macro": 0.43, "false_alarms": 0.37}
    assert train.gate({"f1_macro": 0.40, "false_alarms": 0.50}, None)[0]  # aucun champion : on publie
    assert train.gate({"f1_macro": 0.45, "false_alarms": 0.39}, champion)[0]  # +0,02 et +0,02 : juste assez
    assert not train.gate({"f1_macro": 0.449, "false_alarms": 0.30}, champion)[0]  # gain trop petit
    accepted, reason = train.gate({"f1_macro": 0.60, "false_alarms": 0.40}, champion)  # trop de fausses alertes
    assert not accepted and "fausses alertes +0.030" in reason


def test_default_tracking_uri_reads_the_environment(monkeypatch):
    monkeypatch.setenv("MLFLOW_TRACKING_URI", "http://mlflow:5000")
    assert train.default_tracking_uri() == "http://mlflow:5000"
    monkeypatch.delenv("MLFLOW_TRACKING_URI")
    assert train.default_tracking_uri().startswith("sqlite:///") and train.default_tracking_uri().endswith(
        "mlruns/mlflow.db")


def test_video_repetitions_counts_and_labels_each_squat(monkeypatch):
    world, image = squat_video([60, 150, 240])
    monkeypatch.setattr(analysis, "pose_extractor", lambda: (lambda path: {"world": world, "image": image,
                                                                            "fps": 30.0}))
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
