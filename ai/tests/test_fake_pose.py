"""Tests de l'extraction de pose factice (M3.5) : format C8, répétitions connues, activée seulement par AI_POSE=fake.

La vidéo est simulée (cadence et nombre d'images), sauf dans le dernier test qui écrit un vrai petit fichier mp4.
"""

import logging

import numpy as np
import pytest

from ai.core import analyze as analysis
from ai.core.analyze import (
    FAKE_ARM_DEG,
    POSE_ENV,
    VideoInfo,
    analyze,
    exercise_module,
    fake_extract,
    fake_repetitions,
    pose_extractor,
)
from coach_contracts.conventions import Exercise, Status
from coach_contracts.keypoints import INDEX, LANDMARKS, validate_keypoints


@pytest.fixture
def video(monkeypatch):
    """Simule une vidéo de `seconds` secondes : read_video_info renvoie sa cadence et son nombre d'images."""

    def make(seconds, fps=30.0):
        frames = round(seconds * fps)
        info = VideoInfo(fps=fps, frame_count=frames, duration_s=frames / fps)
        monkeypatch.setattr(analysis, "read_video_info", lambda path: info)
        return "video.mp4"

    return make


@pytest.fixture
def arm_module(monkeypatch):
    """Module du bras simulé, pour voir ce qu'il reçoit d'analyze(), avec les vrais REQUIRED_POINTS du bras."""
    _, points = exercise_module(Exercise.ARM_ABDUCTION)
    received = []

    def module(world, image, fps, model=None):
        received.append((world.shape, image.shape, fps, model))
        return []

    monkeypatch.setattr(analysis, "exercise_module", lambda exercise: (module, points))
    return received


def arm_angle(world):
    """Angle du bras droit avec l'axe du tronc (vertical dans le squelette factice), en degrés, image par image."""
    arm = world[:, INDEX["right_elbow"], :3] - world[:, INDEX["right_shoulder"], :3]
    down = np.array([0.0, 1.0, 0.0])  # y vers le bas dans l'espace « world »
    return np.degrees(np.arccos(arm @ down / np.linalg.norm(arm, axis=1)))


def test_fake_skeleton_follows_contract_c8(video):
    points = fake_extract(video(4.0))
    for space in ("image", "world"):
        validate_keypoints(points[space], space)
        assert points[space].shape == (120, 33, 4)
        assert not np.isnan(points[space]).any()  # la personne est là sur toutes les images
    assert points["fps"] == 30.0
    assert set(analysis._FAKE_BODY) | set(analysis._FAKE_RIGHT_ARM) == set(LANDMARKS)  # aucun point oublié


@pytest.mark.parametrize(("seconds", "expected"), [(2.0, 0), (3.0, 1), (10.0, 3), (12.5, 4), (60.0, 20)])
def test_fake_arm_does_a_known_number_of_reps(video, seconds, expected):
    raised = arm_angle(fake_extract(video(seconds))["world"]) > sum(FAKE_ARM_DEG) / 2
    assert np.count_nonzero(raised[1:] & ~raised[:-1]) == expected == fake_repetitions(seconds)


def test_fake_arm_goes_from_rest_to_almost_vertical(video):
    angle = arm_angle(fake_extract(video(3.0))["world"])
    assert angle.min() == pytest.approx(10.0, abs=0.5)  # bras le long du corps
    assert angle.max() == pytest.approx(160.0, abs=0.5)  # abduction complète (pic correct dans REHAB26 : 157°)


@pytest.mark.parametrize(("value", "fake"), [(None, False), ("", False), ("mediapipe", False), ("fake", True),
                                             (" FAKE ", True)])
def test_fake_pose_only_with_ai_pose_fake(monkeypatch, value, fake):
    if value is None:
        monkeypatch.delenv(POSE_ENV, raising=False)
    else:
        monkeypatch.setenv(POSE_ENV, value)
    assert pose_extractor() is (fake_extract if fake else analysis.pose.extract)


def test_analyze_runs_end_to_end_with_the_fake_pose(video, arm_module, monkeypatch, caplog):
    monkeypatch.setenv(POSE_ENV, "fake")
    with caplog.at_level(logging.WARNING, logger=analysis.logger.name):
        result = analyze(video(10.0), Exercise.ARM_ABDUCTION)
    assert result.status == Status.DONE and result.failure is None
    assert result.fps == 30.0 and result.duration_s == pytest.approx(10.0)
    assert arm_module == [((300, 33, 4), (300, 33, 4), 30.0, None)]  # le module a reçu le squelette factice
    assert "AI_POSE=fake" in caplog.text  # le remplacement se voit dans les journaux


def test_real_video_file_with_the_fake_pose(tmp_path, arm_module, monkeypatch):
    cv2 = pytest.importorskip("cv2")  # OpenCV : cd ai ; pip install -r requirements.txt
    path = str(tmp_path / "bras.mp4")
    writer = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"mp4v"), 5.0, (64, 48))
    for i in range(30):  # 6 s à 5 images par seconde
        writer.write(np.full((48, 64, 3), i, dtype=np.uint8))
    writer.release()
    monkeypatch.setenv(POSE_ENV, "fake")
    result = analyze(path, Exercise.ARM_ABDUCTION)
    assert result.status == Status.DONE and result.duration_s == pytest.approx(6.0)
    assert arm_module == [((30, 33, 4), (30, 33, 4), 5.0, None)]
