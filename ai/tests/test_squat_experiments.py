"""Tests du suivi des expériences du squat : tracking.py, candidates.py, compare_models.py, compare_rules.py,
promotion.py (porte champion / challenger).

Table fabriquée (test_squat_train.fake_table), base MLflow temporaire : rien ne part sur DagsHub.
"""

import os

import numpy as np
import pandas as pd
import pytest

from ai.exercises.squat import CLASSES, CORRECT, MODEL_FEATURES
from ai.tests.test_squat_train import ONE, fake_table
from ai.training.squat import candidates, compare_models, compare_rules, promotion, train
from ai.training.squat.tracking import RUN_KINDS, experiment_run, git_state
from coach_contracts.mlflow_conventions import PRODUCTION_ALIAS, REQUIRED_METRICS, REQUIRED_TAGS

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


@pytest.fixture
def command_line(store, tmp_path, monkeypatch):
    """train.main sur une table fabriquée (REHAB26 absent), un seul réglage par candidat, comptage et règles
    simulés."""
    from ai.training.squat import counting, dataset

    table = fake_table()
    table["view_angle"] = table["view_angle"].round()  # angles entiers, comme les caméras de REHAB26 (VIEW_BINS)
    monkeypatch.setattr(train, "PARAM_GRID", ONE)
    one_point = {name: candidates.Candidate(c.name, c.model_type, c.factory,
                                            c.grid and {key: values[:1] for key, values in c.grid.items()},
                                            c.publishable)
                 for name, c in candidates.candidates().items()}
    monkeypatch.setattr(train, "candidates", lambda: one_point)
    monkeypatch.setattr(dataset, "feature_table", lambda datasets: table)
    monkeypatch.setattr(counting, "rules_leave_one_person_out", lambda t: t["errors"])
    monkeypatch.setattr(counting, "sequence_features", lambda datasets: (None, None))
    monkeypatch.setattr(counting, "blocks", lambda reps: None)
    monkeypatch.setattr(counting, "count_grid", lambda features, blocks: None)
    monkeypatch.setattr(counting, "leave_one_person_out", lambda blocks, grid: None)
    monkeypatch.setattr(counting, "count_summary", lambda counts: {"rep_count_mae": 0.05})
    monkeypatch.setattr(promotion, "calibration_false_alarms", lambda model, videos_dir=None: (0, 5))
    return table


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
    model = candidates.EncodedXGBoost(max_depth=3, n_estimators=20).fit(table[list(MODEL_FEATURES)], table["type"])
    assert set(model.classes_) == set(CLASSES)
    assert set(model.predict(table[list(MODEL_FEATURES)])) <= set(CLASSES)
    assert np.allclose(model.predict_proba(table[list(MODEL_FEATURES)]).sum(axis=1), 1)


def test_each_model_is_a_training_run_and_the_comparison_cites_them(command_line, store, tmp_path, capsys):
    import mlflow

    trained = {name: train.main([str(tmp_path), "--model", name]) for name in ("random_forest", "logistic_regression")}
    for name, run_id in trained.items():
        run = store.get_run(run_id)
        assert run.data.tags["run_kind"] == "training" and run.data.tags["candidate"] == name
        assert set(REQUIRED_METRICS) <= set(run.data.metrics)  # métriques obligatoires C8 pour chaque modèle
        assert run.data.metrics["model_size_mb"] > 0
        assert train.importances(mlflow.sklearn.load_model(f"runs:/{run_id}/model")) is not None  # modèle gardé
    comparison_id, summary, set_aside = compare_models.run()
    assert set(summary.index) == set(trained) and set_aside == []
    assert dict(zip(summary.index, summary["run_id"], strict=True)) == trained  # la comparaison cite les entraînements
    comparison = store.get_run(comparison_id)
    assert comparison.data.tags["run_kind"] == "model_comparison"
    assert comparison.data.tags["best_candidate"] in trained and comparison.data.tags["same_commit"] == "true"
    paths = [item.path for item in store.list_artifacts(comparison_id)]
    assert "synthese.csv" in paths and "comparaison.png" in paths
    # Entraînements faits à un autre seuil : pas comparables, écartés et signalés
    experiment = store.get_experiment_by_name("squat-classifier").experiment_id
    summary, set_aside = compare_models.latest_trainings(store, experiment, threshold=0.5)
    assert summary.empty and len(set_aside) == 2 and all("seuil 0.0" in line for line in set_aside)
    with pytest.raises(ValueError, match="aucun entraînement"):
        compare_models.run(names=["gradient_boosting"])


def test_xgboost_is_trained_and_kept_but_never_published(command_line, store, tmp_path):
    pytest.importorskip("xgboost")
    run_id = train.main([str(tmp_path), "--model", "xgboost"])
    assert store.get_run(run_id).data.tags["publishable"] == "false"
    assert "classes.txt" in [item.path for item in store.list_artifacts(run_id)]
    with pytest.raises(SystemExit):  # --publish refusé avant tout entraînement
        train.main([str(tmp_path), "--model", "xgboost", "--publish"])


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
    zero = measured[(measured["rule"] == "actuelle") & (measured["threshold"] == 0)].iloc[0]
    assert zero["f1_macro"] == train.summary(table, compare_rules.classify(probabilities, 0.0))["f1_macro"]


def test_metrics_check_needs_a_clear_gain_without_more_false_alarms():
    champion = {"f1_macro": 0.43, "false_alarms": 0.37}
    assert promotion.check_metrics({"f1_macro": 0.40, "false_alarms": 0.50}, None).passed  # aucun champion
    assert promotion.check_metrics({"f1_macro": 0.45, "false_alarms": 0.39}, champion).passed  # juste assez
    assert not promotion.check_metrics({"f1_macro": 0.449, "false_alarms": 0.30}, champion).passed  # gain trop petit
    check = promotion.check_metrics({"f1_macro": 0.60, "false_alarms": 0.40}, champion)  # trop de fausses alertes
    assert not check.passed and "fausses alertes +0.030" in check.detail


def test_people_check_refuses_a_model_much_worse_for_two_people():
    champion = pd.DataFrame({"f1_macro": [0.5, 0.5, 0.5, 0.5, 0.5]}, index=["p1", "p2", "p3", "p4", "p5"])
    one_down = champion.assign(f1_macro=[0.40, 0.6, 0.6, 0.6, 0.6])
    two_down = champion.assign(f1_macro=[0.40, 0.44, 0.7, 0.7, 0.7])
    assert promotion.check_people(one_down, champion).passed  # une personne sur cinq peut reculer
    check = promotion.check_people(two_down, champion)
    assert not check.passed and "p1" in check.detail and "p2" in check.detail
    assert promotion.check_people(two_down.assign(f1_macro=[0.46, 0.46, 0.5, 0.5, 0.5]), champion).passed  # -0,04


def test_calibration_check_compares_false_alarms_and_says_when_it_cannot():
    counts = {"champion": (1, 5), "challenger": (2, 5)}
    assert not promotion.check_calibration("challenger", "champion", lambda model: counts[model]).passed
    assert promotion.check_calibration("champion", "champion", lambda model: counts[model]).passed  # égalité

    def missing(model):
        raise FileNotFoundError("modèle MediaPipe absent")

    check = promotion.check_calibration("challenger", "champion", missing)
    assert check.passed is None and check.status == "impossible" and "MediaPipe" in check.detail


def test_publication_passes_the_four_checks_or_stays_challenger(command_line, store, tmp_path, monkeypatch, capsys):
    import mlflow

    name = promotion.NAME
    client = mlflow.MlflowClient(tracking_uri=os.environ["MLFLOW_TRACKING_URI"])  # base de ce test
    first = train.main([str(tmp_path), "--publish"])  # aucun champion : la version 1 passe en production
    assert "Modèle publié : squat-classifier@1" in capsys.readouterr().out
    version = client.get_model_version(name, "1")
    assert version.tags["gate"] == "accepted" and all(version.tags[f"check_{c}"] == "pass" for c in promotion.CHECKS)

    train.main([str(tmp_path), "--publish"])  # même modèle : pas assez meilleur, reste challenger
    out = capsys.readouterr().out
    assert "contrôle metrics : fail" in out and "Version squat-classifier@2 refusée" in out
    assert client.get_model_version_by_alias(name, PRODUCTION_ALIAS).run_id == first  # le champion reste
    assert str(client.get_model_version_by_alias(name, promotion.CHALLENGER_ALIAS).version) == "2"

    def missing(model, videos_dir=None):
        raise FileNotFoundError("vidéo de calibration absente")

    monkeypatch.setattr(promotion, "calibration_false_alarms", missing)
    forced = train.main([str(tmp_path), "--publish", "--force"])  # contrôles 1 et 3 en échec, passés outre
    version = client.get_model_version(name, "3")
    assert version.tags["gate"] == "forced" and version.tags["check_calibration"] == "impossible"
    assert client.get_model_version_by_alias(name, PRODUCTION_ALIAS).run_id == forced
    assert str(client.get_model_version_by_alias(name, promotion.PREVIOUS_ALIAS).version) == "1"  # retour arrière
    assert not any(alias == promotion.CHALLENGER_ALIAS for alias in client.get_registered_model(name).aliases)
    loaded = mlflow.sklearn.load_model(f"models:/{name}@{PRODUCTION_ALIAS}")  # ce que charge analyze() (M3.12)
    assert list(loaded.classes_) == sorted(CLASSES)


def test_compatibility_check_reloads_the_version_like_analyze(command_line, store, tmp_path, monkeypatch):
    run_id = train.main([str(tmp_path), "--model", "logistic_regression", "--publish"])
    assert store.get_model_version(promotion.NAME, "1").tags["check_compatibility"] == "pass"  # pipeline relu
    assert promotion.check_compatibility("1", False, 1.0).passed is False  # non publiable
    assert "Mo" in promotion.check_compatibility("1", True, promotion.MAX_MODEL_MB + 1).detail  # trop lourd
    assert 0 < store.get_run(run_id).data.metrics["model_size_mb"] < promotion.MAX_MODEL_MB
