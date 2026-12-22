"""Tests de la suite d'analyze() (M3.4) : présence, visibilité, appel du module et résultat du contrat C4.

La vidéo, le squelette et le module d'exercice sont simulés : ces tests ne dépendent ni d'OpenCV ni de MediaPipe.
"""

import numpy as np
import pytest

from ai.core import analyze as analysis
from ai.core.analyze import AnalysisFailed, VideoInfo, analyze
from coach_contracts.analysis import AnalysisResult, FailureCode, Repetition
from coach_contracts.conventions import Exercise, RepLabel, Status
from coach_contracts.keypoints import INDEX, NUM_LANDMARKS

FRAMES, FPS = 90, 30.0  # vidéo simulée de 3 s
POINTS = ("left_shoulder", "right_shoulder", "right_elbow", "right_wrist")  # points utiles du module simulé


def skeleton(missing=0, hidden=0, hidden_point="right_wrist"):
    """Squelette simulé au format C8 : `missing` images sans personne (NaN), puis `hidden` images où
    `hidden_point` est peu visible (0,2) ; ailleurs, tous les points ont une visibilité de 0,9."""
    points = np.random.default_rng(0).random((FRAMES, NUM_LANDMARKS, 4), dtype=np.float32)
    points[..., 3] = 0.9
    points[:missing] = np.nan
    points[missing : missing + hidden, INDEX[hidden_point], 3] = 0.2
    return points


class FakeModule:
    """Module d'exercice simulé : garde les arguments reçus et renvoie des répétitions fixées."""

    def __init__(self, reps=None, error=None):
        self.calls = []
        self.error = error
        self.reps = (
            reps
            if reps is not None
            else [
                Repetition(index=1, start_s=0.2, end_s=1.2, label=RepLabel.CORRECT, key_angle_deg=158.0),
                Repetition(
                    index=2,
                    start_s=1.5,
                    end_s=2.6,
                    label=RepLabel.INCORRECT,
                    errors=["LOW_ABDUCTION"],
                    key_angle_deg=112.0,
                ),
            ]
        )

    def __call__(self, world, image, fps, model=None):
        self.calls.append((world, image, fps, model))
        if self.error:
            raise self.error
        return self.reps


@pytest.fixture
def pipeline(monkeypatch):
    """Simule la vidéo, pose.extract() et le module de l'exercice ; le test modifie l'état à sa guise."""
    state = {"world": skeleton(), "image": skeleton(), "module": FakeModule()}
    monkeypatch.delenv(analysis.POSE_ENV, raising=False)  # chemin normal : pose.extract(), simulé ci-dessous
    monkeypatch.setattr(
        analysis, "read_video_info", lambda path: VideoInfo(fps=FPS, frame_count=FRAMES, duration_s=FRAMES / FPS)
    )
    monkeypatch.setattr(
        analysis.pose, "extract", lambda path: {"world": state["world"], "image": state["image"], "fps": FPS}
    )
    monkeypatch.setattr(analysis, "exercise_module", lambda exercise: (state["module"], POINTS))
    return state


@pytest.mark.parametrize("exercise", list(Exercise))
def test_done_result_is_built_from_the_module_reps(pipeline, exercise):
    result = analyze("video.mp4", exercise)
    assert isinstance(result, AnalysisResult)
    assert result.status == Status.DONE and result.exercise == exercise and result.failure is None
    assert result.repetitions == 2 and result.correct == 1
    assert result.fps == FPS and result.duration_s == pytest.approx(3.0)
    assert result.model_version is None and result.annotated_video is None


def test_module_receives_the_raw_arrays_and_no_model_yet(pipeline):
    analyze("video.mp4", Exercise.ARM_ABDUCTION)
    ((world, image, fps, model),) = pipeline["module"].calls
    assert world is pipeline["world"] and image is pipeline["image"]  # bruts : le module les nettoie lui-même
    assert fps == FPS and model is None


def test_person_missing_on_most_frames_is_no_person_detected(pipeline):
    pipeline["world"] = skeleton(missing=54)  # 60 % des images
    result = analyze("video.mp4", Exercise.ARM_ABDUCTION)
    assert result.failure.code == FailureCode.NO_PERSON_DETECTED
    assert result.failure.detail == "Aucune personne détectée sur 60 % des images."
    assert result.fps == FPS and result.duration_s == pytest.approx(3.0)
    assert pipeline["module"].calls == []


def test_person_missing_on_less_than_half_is_accepted(pipeline):
    pipeline["world"] = skeleton(missing=36)  # 40 % des images
    assert analyze("video.mp4", Exercise.ARM_ABDUCTION).status == Status.DONE


def test_hidden_required_point_is_low_visibility(pipeline):
    pipeline["world"] = skeleton(hidden=63)  # poignet droit caché sur 70 % des images
    result = analyze("video.mp4", Exercise.ARM_ABDUCTION)
    assert result.failure.code == FailureCode.LOW_VISIBILITY
    assert "70 %" in result.failure.detail and "right_wrist" in result.failure.detail
    assert pipeline["module"].calls == []


def test_required_point_hidden_on_less_than_half_is_accepted(pipeline):
    pipeline["world"] = skeleton(hidden=36)  # poignet droit caché sur 40 % des images
    assert analyze("video.mp4", Exercise.ARM_ABDUCTION).status == Status.DONE


def test_only_the_required_points_count_for_visibility(pipeline):
    pipeline["world"] = skeleton(hidden=FRAMES, hidden_point="left_ankle")  # point inutile à cet exercice
    assert analyze("video.mp4", Exercise.ARM_ABDUCTION).status == Status.DONE


def test_video_failure_comes_first(pipeline, monkeypatch):
    def too_long(path):
        raise AnalysisFailed(FailureCode.VIDEO_TOO_LONG, "Vidéo de 75,0 s : 60 s au maximum.", fps=FPS, duration_s=75.0)

    extracted = []
    monkeypatch.setattr(analysis, "read_video_info", too_long)
    monkeypatch.setattr(analysis.pose, "extract", lambda path: extracted.append(path))
    result = analyze("video.mp4", Exercise.SQUAT)
    assert result.failure.code == FailureCode.VIDEO_TOO_LONG
    assert extracted == []  # pas d'extraction de pose sur une vidéo refusée


def test_unexpected_error_in_the_module_is_internal_error(pipeline):
    pipeline["module"] = FakeModule(error=RuntimeError("bug"))
    result = analyze("video.mp4", Exercise.ARM_ABDUCTION)  # aucune exception ne doit sortir
    assert result.status == Status.FAILED and result.failure.code == FailureCode.INTERNAL_ERROR
    assert "RuntimeError" in result.failure.detail
    assert result.fps == FPS and result.duration_s == pytest.approx(3.0)


def test_pose_outside_contract_c8_is_internal_error(pipeline):
    pipeline["world"] = skeleton().astype(np.float64)  # C8 exige du float32
    assert analyze("video.mp4", Exercise.ARM_ABDUCTION).failure.code == FailureCode.INTERNAL_ERROR


def test_module_output_outside_contract_c4_is_internal_error(pipeline):
    pipeline["module"] = FakeModule(reps=["pas une répétition"])
    assert analyze("video.mp4", Exercise.ARM_ABDUCTION).failure.code == FailureCode.INTERNAL_ERROR
