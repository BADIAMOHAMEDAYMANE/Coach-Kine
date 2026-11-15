"""Tests de bout en bout d'analyze() (M3.6) : chaque exercice du registre, avec son vrai module.

Le squelette vient de l'extraction factice (AI_POSE=fake, M3.5) : ces tests tournent sans MediaPipe. L'extraction
réelle d'une vidéo est vérifiée par ai/tests/test_pose.py (M2.5) quand le modèle MediaPipe est installé.
"""

import inspect

import pytest

from ai.core import analyze as analysis
from ai.core.analyze import EXERCISE_MODULES, POSE_ENV, VideoInfo, analyze, exercise_module
from coach_contracts.analysis import AnalysisResult, FailureCode
from coach_contracts.conventions import Exercise, Status
from coach_contracts.keypoints import INDEX

FPS, SECONDS = 30.0, 10.0


@pytest.fixture
def fake_video(monkeypatch):
    """Vidéo simulée de 10 s à 30 images/s, analysée avec le squelette factice (AI_POSE=fake)."""
    frames = round(SECONDS * FPS)
    info = VideoInfo(fps=FPS, frame_count=frames, duration_s=frames / FPS)
    monkeypatch.setattr(analysis, "read_video_info", lambda path: info)
    monkeypatch.setenv(POSE_ENV, "fake")
    return "video.mp4"


@pytest.mark.parametrize("exercise", list(Exercise))
def test_every_exercise_has_a_module_that_follows_decision_0008(exercise):
    assert exercise in EXERCISE_MODULES
    fn, points = exercise_module(exercise)
    params = inspect.signature(fn).parameters
    assert list(params) == ["world", "image", "fps", "model"] and params["model"].default is None
    assert points and len(set(points)) == len(points) and set(points) <= set(INDEX)


@pytest.mark.parametrize("exercise", list(Exercise))
def test_every_exercise_goes_through_analyze_without_exception(fake_video, exercise):
    result = analyze(fake_video, exercise)  # aucune exception, même si le module n'est pas encore fini
    assert isinstance(result, AnalysisResult) and result.exercise == exercise
    assert AnalysisResult.model_validate_json(result.model_dump_json()) == result
    assert result.fps == FPS and result.duration_s == pytest.approx(SECONDS)
    if result.status == Status.FAILED:
        assert result.failure.code in set(FailureCode) and result.failure.detail
    else:
        assert result.status == Status.DONE and result.failure is None


def test_squat_counts_nothing_when_only_the_arm_moves(fake_video):
    # Le squelette factice lève le bras toutes les 3 s, les jambes ne bougent pas : aucun squat à compter
    result = analyze(fake_video, Exercise.SQUAT)
    assert result.status == Status.DONE and result.repetitions == 0 and result.reps == []
