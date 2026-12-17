"""Porte champion / challenger du bras (ai/training/arm_abduction/promotion.py, M3.15).

Base MLflow temporaire, modèles appris sur la table fabriquée des tests du modèle, squelette factice (AI_POSE=fake)
pour la calibration : aucune donnée réelle n'est lue.
"""

import shutil
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from ai.core import analyze as analysis
from ai.exercises.arm_abduction import CLASSES, MODEL_FEATURES, THRESHOLD_ATTRIBUTE
from ai.tests.test_arm_model import synthetic_table
from ai.tests.test_real_videos import GOOD_ROWS, write_truth
from ai.training.arm_abduction import model as m
from ai.training.arm_abduction import promotion as gate
from ai.training.arm_abduction.model import evaluate
from coach_contracts.conventions import Exercise
from coach_contracts.mlflow_conventions import PRODUCTION_ALIAS, REGISTERED_MODEL

mlflow = pytest.importorskip("mlflow")
NAME = REGISTERED_MODEL[Exercise.ARM_ABDUCTION]
PEOPLE = ["p1", "p2", "p3", "p4", "p5"]


class Always:
    """Faux classifieur : annonce toujours la même classe, avec un seuil rangé si on lui en donne un."""

    def __init__(self, kind: str, sure: float = 1.0, threshold: float | None = None):
        self.classes_ = np.array(CLASSES)
        self.feature_names_in_ = np.array(MODEL_FEATURES)
        self._row = np.array([sure if name == kind else 1.0 - sure if name == "CORRECT" else 0.0 for name in CLASSES])
        if threshold is not None:
            setattr(self, THRESHOLD_ATTRIBUTE, threshold)

    def predict_proba(self, rows: pd.DataFrame) -> np.ndarray:
        return np.tile(self._row, (len(rows), 1))


def counts(challenger: list[int], champion: list[int] | None = None) -> pd.DataFrame:
    rows = {"challenger": challenger, **({"champion": champion} if champion else {})}
    return pd.DataFrame(rows, index=gate.COUNT_COLUMNS).T


def test_calibration_compares_missed_errors_and_right_codes():
    assert gate.check_calibration(counts([12, 0, 12], [12, 0, 12])).passed is True
    assert gate.check_calibration(counts([12, 1, 11], [12, 0, 12])).passed is False  # une erreur manquée de plus
    assert gate.check_calibration(counts([12, 0, 10], [12, 0, 11])).passed is False  # un code juste de moins
    assert gate.check_calibration(counts([12, 0, 12], [12, 0, 11])).passed is True  # v1 dans Docker : un code faux
    assert gate.check_calibration(counts([12, 0, 12])).passed is True  # aucun champion
    assert gate.check_calibration(counts([0, 0, 0], [12, 0, 12])).passed is None  # rien compté : impossible
    assert gate.check_calibration(None).passed is None
    assert "manquée" in gate.check_calibration(counts([12, 1, 11], [12, 0, 12])).detail


def test_calibration_counts_each_model_on_the_calibration_videos_only(tmp_path, monkeypatch):
    frames = 300  # 10 s à 30 images/s : 3 levées du squelette factice
    info = analysis.VideoInfo(fps=30.0, frame_count=frames, duration_s=frames / 30.0)
    monkeypatch.setattr(analysis, "read_video_info", lambda path: info)
    monkeypatch.setenv(analysis.POSE_ENV, "fake")
    for row in GOOD_ROWS:
        video = tmp_path / row.split(";")[0]
        video.parent.mkdir(parents=True, exist_ok=True)
        video.touch()
    read, real = [], analysis.pose_extractor()
    monkeypatch.setattr(analysis, "pose_extractor", lambda: lambda path: read.append(Path(path).name) or real(path))
    models = {"challenger": Always("LOW_ABDUCTION"), "champion": Always("CORRECT"),
              "prudent": Always("LOW_ABDUCTION", sure=0.6, threshold=0.7)}  # seuil rangé : rien n'est annoncé
    table = gate.calibration_counts(models, tmp_path, write_truth(tmp_path, GOOD_ROWS))
    assert read == ["pexels_1000001.mp4", "pexels_1000002.mp4"]  # squelette lu une fois ; vidéo de test jamais lue
    # vidéo 1 : 3 correctes attendues ; vidéo 2 : 3 LOW_ABDUCTION attendues
    assert table.loc["challenger"].tolist() == [6, 0, 3] and table.loc["champion"].tolist() == [6, 3, 3]
    assert table.loc["prudent"].tolist() == [6, 3, 3]
    (tmp_path / GOOD_ROWS[1].split(";")[0]).unlink()
    with pytest.raises(FileNotFoundError):
        gate.calibration_counts(models, tmp_path, write_truth(tmp_path, GOOD_ROWS))


@pytest.fixture(scope="module")
def empty_store(tmp_path_factory) -> Path:
    """Base MLflow vide, créée une fois : la copier est bien plus rapide que la recréer pour chaque test."""
    path = tmp_path_factory.mktemp("mlflow") / "mlflow.db"
    mlflow.MlflowClient(tracking_uri="sqlite:///" + path.as_posix()).search_registered_models()
    return path


@pytest.fixture
def registry(tmp_path, monkeypatch, empty_store):
    """Base MLflow temporaire (copie de la base vide), désignée par l'environnement, et modèles rapides."""
    shutil.copy(empty_store, tmp_path / "mlflow.db")
    uri = "sqlite:///" + (tmp_path / "mlflow.db").as_posix()
    monkeypatch.setenv("MLFLOW_TRACKING_URI", uri)
    mlflow.set_tracking_uri(uri)
    monkeypatch.setattr(m, "N_TREES", 20)
    monkeypatch.setattr(m, "SELECTION_TREES", 20)
    monkeypatch.setattr(m, "GB_SETTINGS", m.GB_SETTINGS | {"max_iter": 20, "min_samples_leaf": 5})
    return mlflow.MlflowClient()


def trained(candidate: str) -> tuple[object, dict]:
    """Modèle appris sur la table fabriquée, avec son seuil rangé, sans validation croisée (tests rapides)."""
    table = synthetic_table(per_type=3)
    params = dict(m.GB_GRID[0] if candidate == "gradient_boosting" else m.PARAM_GRID[0])
    model = m.make_model(params, candidate=candidate).fit(table[MODEL_FEATURES], table["type"])
    setattr(model, THRESHOLD_ATTRIBUTE, 0.2 if candidate == "gradient_boosting" else m.CONFIDENCE_THRESHOLD)
    return model, params


def publish(candidate: str, f1: float, false_alarms: float, people_f1: list[float] | None = None) -> str:
    """Publie un modèle appris sur la table fabriquée (seuil rangé : 0,2 pour le gradient boosting), avec des mesures
    choisies ; rend sa version."""
    model, params = trained(candidate)
    table = synthetic_table(per_type=3)
    scores = evaluate(table, table["type"]) | {"f1_macro": f1, "false_alarms": false_alarms}
    people = pd.DataFrame({"f1_macro": people_f1 or [f1] * 5}, index=pd.Index(PEOPLE, name="person"))
    logged = m.log_run(scores, 0.0, model, params, pd.DataFrame([params]), len(table), publish=True,
                       candidate=candidate, people=people)
    return str(logged.registered_model_version)


def aliases(client) -> dict[str, str]:
    """Alias du modèle enregistré du bras -> version (texte : la base locale de MLflow rend des entiers)."""
    return {alias: str(version) for alias, version in client.get_registered_model(NAME).aliases.items()}


def crown(client, version: str) -> None:
    """Met une version en production à la main, comme la version 1 publiée avant la porte."""
    client.set_registered_model_alias(NAME, PRODUCTION_ALIAS, version)
    client.delete_registered_model_alias(NAME, m.CHALLENGER_ALIAS)


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
def test_a_better_challenger_takes_production_and_the_champion_becomes_previous(registry, monkeypatch):
    crown(registry, publish("random_forest", f1=0.44, false_alarms=0.31))
    version = publish("gradient_boosting", f1=0.49, false_alarms=0.30)
    monkeypatch.setattr(gate, "calibration_counts", lambda models, videos_dir=None: counts([12, 0, 12], [12, 0, 11]))
    promoted, decision, checks = gate.run_gate(version)
    assert promoted and decision == "accepted" and [check.passed for check in checks] == [True] * 4
    assert aliases(registry) == {PRODUCTION_ALIAS: version, gate.PREVIOUS_ALIAS: "1"}  # challenger retiré
    tags = registry.get_model_version(NAME, version).tags
    assert tags["gate"] == "accepted" and tags["check_calibration"] == "pass" and "seuil de confiance 0.2" in \
        tags["gate_reason"]


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
def test_a_challenger_that_fails_a_check_changes_nothing(registry, monkeypatch):
    crown(registry, publish("random_forest", f1=0.44, false_alarms=0.31))
    monkeypatch.setattr(gate, "calibration_counts", lambda models, videos_dir=None: counts([12, 0, 12], [12, 0, 12]))
    noisy = publish("gradient_boosting", f1=0.49, false_alarms=0.35)  # +0,04 de fausses alertes
    promoted, decision, checks = gate.run_gate(noisy)
    assert not promoted and decision == "refused" and checks[0].passed is False
    assert aliases(registry) == {PRODUCTION_ALIAS: "1", m.CHALLENGER_ALIAS: noisy}
    assert registry.get_model_version(NAME, noisy).tags["gate"] == "refused"
    unfair = publish("gradient_boosting", f1=0.49, false_alarms=0.30, people_f1=[0.49, 0.49, 0.49, 0.3, 0.3])
    assert gate.run_gate(unfair)[2][1].passed is False  # deux personnes en net recul (champion : 0,44 partout)
    monkeypatch.setattr(gate, "calibration_counts", lambda models, videos_dir=None: counts([12, 2, 10], [12, 0, 12]))
    missing = publish("gradient_boosting", f1=0.49, false_alarms=0.30)
    assert gate.run_gate(missing)[2][2].passed is False  # erreurs manquées sur la calibration
    promoted, decision, _ = gate.run_gate(missing, force=True)
    assert promoted and decision == "forced"  # --force passe les contrôles 1 à 3...
    assert aliases(registry)[PRODUCTION_ALIAS] == missing


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
def test_an_older_champion_run_needs_a_m315_reference(registry, monkeypatch):
    crown(registry, publish("random_forest", f1=0.44, false_alarms=0.31))
    old_run = registry.get_model_version(NAME, "1").run_id
    registry.set_tag(old_run, "task", "M3.11")  # comme l'essai de la version 1, publié avant M3.15
    monkeypatch.setattr(gate, "calibration_counts", lambda models, videos_dir=None: counts([12, 0, 12], [12, 0, 12]))
    version = publish("gradient_boosting", f1=0.49, false_alarms=0.30)
    promoted, _, checks = gate.run_gate(version, dry_run=True)
    assert not promoted and checks[0].passed is None and "--champion-run" in checks[0].detail
    reference = m.log_run(evaluate(synthetic_table(per_type=3), synthetic_table(per_type=3)["type"])
                          | {"f1_macro": 0.44, "false_alarms": 0.31}, 0.0,
                          *trained("random_forest"), pd.DataFrame(), 90,
                          people=pd.DataFrame({"f1_macro": [0.44] * 5}, index=pd.Index(PEOPLE, name="person")))
    promoted, decision, checks = gate.run_gate(version, champion_run=reference.run_id, dry_run=True)
    assert decision == "dry-run" and not promoted and [check.passed for check in checks] == [True] * 4
    assert aliases(registry) == {PRODUCTION_ALIAS: "1", m.CHALLENGER_ALIAS: version}
    assert "gate" not in registry.get_model_version(NAME, version).tags  # --dry-run ne note rien


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
def test_compatibility_reads_the_version_like_analyze(registry):
    version = publish("gradient_boosting", f1=0.49, false_alarms=0.30)
    check = gate.check_compatibility(version, 0.8)
    assert check.passed is True and "seuil de confiance 0.2" in check.detail
    assert gate.check_compatibility(version, 500.0).passed is False  # mémoire de la VM
    table = synthetic_table(per_type=2)
    partial = m.make_model(n_trees=5).fit(table[MODEL_FEATURES[:-1]], table["type"])
    mlflow.sklearn.log_model(partial, name="model", registered_model_name=NAME,
                             skops_trusted_types=["sklearn.tree._tree.Tree"])
    check = gate.check_compatibility("2", 0.1)
    assert check.passed is False and "view_angle_estimated" in check.detail  # variable du module absente
    bad = m.make_model(candidate="gradient_boosting").fit(table[MODEL_FEATURES], table["type"])
    setattr(bad, THRESHOLD_ATTRIBUTE, 1.5)  # seuil hors de [0, 1)
    mlflow.sklearn.log_model(bad, name="model", registered_model_name=NAME, skops_trusted_types=m.trusted_types(bad))
    check = gate.check_compatibility("3", 0.1)
    assert check.passed is False and "illisible" in check.detail
    crown(registry, version)
    promoted, decision, checks = gate.run_gate("3", force=True)
    assert not promoted and decision == "refused" and checks[3].passed is False  # --force ne passe jamais le 4
    with pytest.raises(ValueError, match="déjà en production"):
        gate.run_gate(version)


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
def test_command_line_prints_each_check_and_the_decision(registry, monkeypatch, capsys):
    crown(registry, publish("random_forest", f1=0.44, false_alarms=0.31))
    version = publish("gradient_boosting", f1=0.49, false_alarms=0.30)
    monkeypatch.setattr(gate, "calibration_counts", lambda models, videos_dir=None: counts([12, 0, 12], [12, 0, 12]))
    assert gate.main([version, "--dry-run"]) == 0
    out = capsys.readouterr().out
    assert all(name in out for name in ("metrics", "people", "calibration", "compatibility"))
    assert "Décision : dry-run" in out
    assert gate.main([version]) == 0 and "passe en production" in capsys.readouterr().out
