"""Tests du suivi des expériences du squat : tracking.py, compare_models.py, compare_rules.py.

Table fabriquée (test_squat_train.fake_table), base MLflow temporaire : rien ne part sur DagsHub.
"""

import numpy as np
import pandas as pd
import pytest

from ai.exercises.squat import CLASSES, CORRECT, MODEL_FEATURES
from ai.tests.test_squat_train import ONE, fake_table
from ai.training.squat import compare_models, compare_rules, train
from ai.training.squat.tracking import RUN_KINDS, experiment_run, git_state
from coach_contracts.mlflow_conventions import REQUIRED_METRICS, REQUIRED_TAGS

pytestmark = pytest.mark.filterwarnings("ignore::DeprecationWarning")  # avertissement interne de MLflow (SQLAlchemy)


@pytest.fixture(autouse=True)
def few_trees(monkeypatch):
    """20 arbres au lieu de 300 : même code, tests rapides."""
    monkeypatch.setattr(train, "N_TREES", 20)


@pytest.fixture
def store(tmp_path, monkeypatch):
    """Base MLflow temporaire désignée par l'environnement, comme DagsHub le serait."""
    mlflow = pytest.importorskip("mlflow")
    uri = "sqlite:///" + (tmp_path / "mlflow.db").as_posix()
    monkeypatch.setenv("MLFLOW_TRACKING_URI", uri)
    return mlflow.MlflowClient(tracking_uri=uri)


def test_every_run_gets_the_common_tags_and_only_known_kinds(store):
    with experiment_run("model_comparison", "M2.11", "essai") as run:
        pass
    tags = store.get_run(run.info.run_id).data.tags
    assert set(REQUIRED_TAGS) <= set(tags) and tags["run_kind"] == "model_comparison"
    assert {"task", "git_commit", "git_dirty", "sklearn_version"} <= set(tags)
    with pytest.raises(ValueError, match="type d'essai inconnu"):
        with experiment_run("notebook", "M2.11", "essai"):
            pass
    assert "training" in RUN_KINDS


def test_git_state_names_the_commit_or_says_it_does_not_know(tmp_path):
    assert len(git_state()["git_commit"]) == 40
    assert git_state(tmp_path) == {"git_commit": "inconnu", "git_dirty": "inconnu"}  # hors d'un dépôt Git


def test_xgboost_wrapper_speaks_with_the_class_names():
    pytest.importorskip("xgboost")
    table = fake_table(per_class=3)
    model = compare_models.EncodedXGBoost(max_depth=3, n_estimators=20).fit(table[list(MODEL_FEATURES)],
                                                                             table["type"])
    assert set(model.classes_) == set(CLASSES)
    assert set(model.predict(table[list(MODEL_FEATURES)])) <= set(CLASSES)
    assert np.allclose(model.predict_proba(table[list(MODEL_FEATURES)]).sum(axis=1), 1)


def test_model_comparison_logs_one_child_run_per_candidate(store, monkeypatch):
    one_point = {name: compare_models.Candidate(c.name, c.model_type, c.factory,
                                                {key: values[:1] for key, values in c.grid.items()})
                 for name, c in compare_models.candidates().items()}
    monkeypatch.setattr(compare_models, "candidates", lambda: one_point)
    names = ["random_forest", "logistic_regression"]
    run_id, summary = compare_models.run(fake_table(), rep_count_mae=0.05, names=names)
    assert list(summary.index) == names and summary["f1_macro"].between(0, 1).all()
    parent = store.get_run(run_id)
    assert parent.data.tags["run_kind"] == "model_comparison" and parent.data.tags["best_candidate"] in names
    paths = [item.path for item in store.list_artifacts(run_id)]
    assert "synthese.csv" in paths and "comparaison.png" in paths
    children = store.search_runs([parent.info.experiment_id], f"tags.mlflow.parentRunId = '{run_id}'")
    assert sorted(child.data.tags["candidate"] for child in children) == sorted(names)
    for child in children:
        assert set(REQUIRED_METRICS) <= set(child.data.metrics)  # métriques obligatoires C8 pour chaque candidat
    with pytest.raises(ValueError, match="candidat inconnu"):
        compare_models.run(fake_table(), rep_count_mae=0.05, names=["svm"])


def test_rule_p_correct_flags_an_error_only_below_its_threshold():
    probabilities = pd.DataFrame([[0.6, 0.3, 0.1, 0, 0, 0], [0.2, 0.1, 0.7, 0, 0, 0]], columns=list(CLASSES))
    assert list(compare_rules.on_correct(probabilities, 0.5)) == [CORRECT, CLASSES[2]]
    assert list(compare_rules.on_correct(probabilities, 0.7)) == [CLASSES[1], CLASSES[2]]


def test_rule_comparison_logs_both_curves_against_the_threshold(store):
    table = fake_table()
    probabilities = train.cross_validate(table, grid=ONE).probabilities
    run_id, measured = compare_rules.run(table, probabilities)
    assert len(measured) == sum(len(t) for t in compare_rules.THRESHOLDS.values())
    run = store.get_run(run_id)
    assert run.data.tags["run_kind"] == "rule_comparison" and run.data.tags["task"] == "M3.14"
    history = store.get_metric_history(run_id, "actuelle_false_alarms")
    steps = [int(round(t * 100)) for t in compare_rules.THRESHOLDS["actuelle"]]
    assert sorted(point.step for point in history) == steps  # une valeur par seuil, le seuil × 100 en étape
    paths = [item.path for item in store.list_artifacts(run_id)]
    assert {"courbes.csv", "a_fausses_alertes_egales.csv", "regles.png"} <= set(paths)
    # Seuil 0 de la règle actuelle : la classe la plus probable, comme le module sans seuil
    zero = measured[(measured["rule"] == "actuelle") & (measured["threshold"] == 0)].iloc[0]
    assert zero["f1_macro"] == train.summary(table, compare_rules.classify(probabilities, 0.0))["f1_macro"]
