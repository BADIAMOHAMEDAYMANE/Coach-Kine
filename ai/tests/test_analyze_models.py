"""Tests des modèles chargés par analyze() (ai/core/analyze.py, fin de M3.12).

Registre MLflow temporaire (base SQLite) où l'on publie de petits modèles, comme M3.11 et M2.11 ; vidéo de 10 s et
squelette factice de M3.5 (AI_POSE=fake) : aucun serveur à lancer, aucune vraie vidéo.
"""

import os
import time

import numpy as np
import pandas as pd
import pytest
from sklearn.ensemble import RandomForestClassifier

from ai.core import analyze as analysis
from ai.core.analyze import POSE_ENV, VideoInfo, analyze, fake_repetitions
from ai.exercises import arm_abduction, squat
from ai.training.squat.train import TRUSTED_TYPES
from coach_contracts.conventions import Exercise, RepLabel, Status
from coach_contracts.mlflow_conventions import PRODUCTION_ALIAS, REGISTERED_MODEL

mlflow = pytest.importorskip("mlflow")
pytestmark = pytest.mark.filterwarnings("ignore::DeprecationWarning")  # interne à MLflow (SQLAlchemy)
SECONDS, FPS = 10.0, 30.0


@pytest.fixture
def fake_video(monkeypatch):
    """Toute vidéo dure 10 s à 30 images/s et donne le squelette factice (bras levé toutes les 3 s)."""
    frames = round(SECONDS * FPS)
    monkeypatch.setattr(analysis, "read_video_info", lambda path: VideoInfo(fps=FPS, frame_count=frames,
                                                                             duration_s=frames / FPS))
    monkeypatch.setenv(POSE_ENV, "fake")
    return "video.mp4"


@pytest.fixture
def registry(tmp_path, monkeypatch) -> str:
    """Registre MLflow vide (base SQLite temporaire), désigné par MLFLOW_TRACKING_URI comme sur le serveur."""
    uri = "sqlite:///" + (tmp_path / "mlflow.db").as_posix()
    monkeypatch.setenv("MLFLOW_TRACKING_URI", uri)
    mlflow.set_tracking_uri(uri)
    return mlflow.create_experiment("tests", artifact_location=(tmp_path / "artifacts").as_uri())


def publish(experiment_id: str, exercise: Exercise, label: str) -> int:
    """Publie avec l'alias production un petit modèle de l'exercice qui annonce toujours `label` ; rend sa version."""
    features = list(arm_abduction.MODEL_FEATURES if exercise == Exercise.ARM_ABDUCTION else squat.MODEL_FEATURES)
    rows = pd.DataFrame(np.zeros((4, len(features))), columns=features)
    model = RandomForestClassifier(n_estimators=2, min_samples_leaf=1, max_features="sqrt", random_state=0)
    model.fit(rows, [label] * len(rows))
    with mlflow.start_run(experiment_id=experiment_id):
        logged = mlflow.sklearn.log_model(model, name="model", skops_trusted_types=TRUSTED_TYPES,
                                          registered_model_name=REGISTERED_MODEL[exercise],
                                          pip_requirements=["scikit-learn"])  # sans inventaire du poste : plus rapide
    version = int(logged.registered_model_version)
    mlflow.MlflowClient().set_registered_model_alias(REGISTERED_MODEL[exercise], PRODUCTION_ALIAS, version)
    return version


def test_without_a_server_the_rules_label_and_no_model_is_named(fake_video):
    result = analyze(fake_video, Exercise.ARM_ABDUCTION)
    assert result.status == Status.DONE and result.model_version is None
    assert result.repetitions == fake_repetitions(SECONDS) and result.correct == result.repetitions  # bras parfait


def test_the_published_model_labels_the_repetitions_and_gives_its_version(fake_video, registry):
    version = publish(registry, Exercise.ARM_ABDUCTION, "LOW_ABDUCTION")
    result = analyze(fake_video, Exercise.ARM_ABDUCTION)
    assert result.status == Status.DONE and result.model_version == f"arm-abduction-classifier@{version}"
    assert result.repetitions == fake_repetitions(SECONDS) and result.correct == 0
    assert all(rep.errors == ["LOW_ABDUCTION"] and rep.label == RepLabel.INCORRECT for rep in result.reps)


def test_each_exercise_gets_its_own_model(fake_video, registry):
    publish(registry, Exercise.SQUAT, "SHALLOW_SQUAT")
    arm = analyze(fake_video, Exercise.ARM_ABDUCTION)  # aucun modèle du bras publié : règles
    squat_result = analyze(fake_video, Exercise.SQUAT)
    assert arm.model_version is None and arm.correct == arm.repetitions
    assert squat_result.model_version == "squat-classifier@1"


def test_a_model_is_loaded_once_and_a_new_publication_needs_a_restart(fake_video, registry):
    publish(registry, Exercise.ARM_ABDUCTION, "LOW_ABDUCTION")
    first = analyze(fake_video, Exercise.ARM_ABDUCTION)
    publish(registry, Exercise.ARM_ABDUCTION, "BENT_ARM")  # version 2, qui prend l'alias production
    second = analyze(fake_video, Exercise.ARM_ABDUCTION)
    assert first.model_version == second.model_version == "arm-abduction-classifier@1"
    analysis._load_production_model.cache_clear()  # comme un redémarrage du backend
    third = analyze(fake_video, Exercise.ARM_ABDUCTION)
    assert third.model_version == "arm-abduction-classifier@2" and third.reps[0].errors == ["BENT_ARM"]


def test_an_unpublished_model_or_an_unreachable_server_gives_way_to_the_rules(fake_video, registry, monkeypatch):
    assert analyze(fake_video, Exercise.ARM_ABDUCTION).model_version is None  # registre vide
    monkeypatch.setenv("MLFLOW_TRACKING_URI", "http://127.0.0.1:9")  # aucun serveur sur ce port
    monkeypatch.setenv("MLFLOW_HTTP_REQUEST_MAX_RETRIES", "0")
    monkeypatch.setenv("MLFLOW_HTTP_REQUEST_TIMEOUT", "5")
    start = time.perf_counter()
    result = analyze(fake_video, Exercise.ARM_ABDUCTION)
    assert result.status == Status.DONE and result.model_version is None and result.correct == result.repetitions
    assert time.perf_counter() - start < 30  # la première analyse ne reste pas bloquée
    assert os.environ["MLFLOW_HTTP_REQUEST_MAX_RETRIES"] == "0" and os.environ["MLFLOW_HTTP_REQUEST_TIMEOUT"] == "5"


def test_a_failed_load_is_tried_again_later_but_not_for_every_video(fake_video, registry, monkeypatch):
    assert analyze(fake_video, Exercise.ARM_ABDUCTION).model_version is None  # registre encore vide : échec retenu
    publish(registry, Exercise.ARM_ABDUCTION, "LOW_ABDUCTION")
    real, loads = analysis._load_production_model, []

    def counted(uri, exercise):
        loads.append(exercise)
        return real(uri, exercise)

    monkeypatch.setattr(analysis, "_load_production_model", counted)
    assert analyze(fake_video, Exercise.ARM_ABDUCTION).model_version is None and loads == []  # échec récent : rien
    monkeypatch.setattr(analysis, "RETRY_AFTER_S", 0.0)  # le délai est passé
    assert analyze(fake_video, Exercise.ARM_ABDUCTION).model_version == "arm-abduction-classifier@1"
    assert loads == [Exercise.ARM_ABDUCTION]  # un nouvel essai, réussi : plus besoin de redémarrer


def test_a_slow_registry_gets_a_minute_per_request_by_default(fake_video, registry, monkeypatch):
    for variable in analysis.MLFLOW_HTTP_DEFAULTS:  # rien dans l'environnement : les valeurs par défaut s'appliquent
        monkeypatch.setenv(variable, "")
        monkeypatch.delenv(variable)
    publish(registry, Exercise.ARM_ABDUCTION, "LOW_ABDUCTION")
    assert analyze(fake_video, Exercise.ARM_ABDUCTION).model_version == "arm-abduction-classifier@1"
    assert os.environ["MLFLOW_HTTP_REQUEST_TIMEOUT"] == "60"  # DagsHub dépasse parfois 10 s (M3.11)
    assert os.environ["MLFLOW_HTTP_REQUEST_MAX_RETRIES"] == "1"


def test_a_model_that_fails_on_a_video_gives_way_to_the_rules(fake_video, monkeypatch):
    class Broken:  # modèle publié qui ne sait pas lire ces variables
        classes_ = np.array(arm_abduction.CLASSES)

        def predict_proba(self, rows):
            raise ValueError(f"variables inattendues : {len(rows.columns)}")

    monkeypatch.setattr(analysis, "production_model", lambda exercise: (Broken(), "arm-abduction-classifier@9"))
    result = analyze(fake_video, Exercise.ARM_ABDUCTION)
    assert result.status == Status.DONE and result.model_version is None
    assert result.repetitions == fake_repetitions(SECONDS) and result.correct == result.repetitions
