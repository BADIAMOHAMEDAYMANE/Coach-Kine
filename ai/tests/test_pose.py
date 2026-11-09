"""Tests de l'extraction de pose (ai/core/pose.py, M2.5) : format C8, chemin du modèle, vraie vidéo si possible."""

from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from ai.core import pose
from ai.core.analyze import analyze
from coach_contracts.analysis import FailureCode
from coach_contracts.conventions import Exercise
from coach_contracts.keypoints import NUM_LANDMARKS, validate_keypoints

HAS_MODEL = pose.model_path().is_file()


def landmarks(x=0.5, y=0.5, z=0.0, visibility=0.9):
    return [SimpleNamespace(x=x, y=y, z=z, visibility=visibility) for _ in range(NUM_LANDMARKS)]


def result(person=True, **point):
    """Faux résultat PoseLandmarker d'une image : une personne (33 points identiques) ou aucune."""
    if not person:
        return SimpleNamespace(pose_landmarks=[], pose_world_landmarks=[])
    return SimpleNamespace(pose_landmarks=[landmarks(**point)], pose_world_landmarks=[landmarks(0.1, -0.4, 0.05)])


def test_arrays_follow_c8_and_missing_person_is_nan():
    image, world = pose._to_arrays([result(), result(person=False), result()])
    validate_keypoints(image, "image")
    validate_keypoints(world, "world")
    assert image.shape == world.shape == (3, NUM_LANDMARKS, 4)
    assert image.dtype == world.dtype == np.float32
    assert np.isnan(image[1]).all() and np.isnan(world[1]).all()
    assert world[0, 0].tolist() == pytest.approx([0.1, -0.4, 0.05, 0.9])


def test_image_coordinates_outside_the_frame_are_kept():
    image, _ = pose._to_arrays([result(x=1.3, y=-0.2)])
    assert image[0, 0, 0] == pytest.approx(1.3) and image[0, 0, 1] == pytest.approx(-0.2)


def test_missing_visibility_becomes_nan_not_zero():
    frame = result()
    frame.pose_landmarks[0][0].visibility = None
    image, _ = pose._to_arrays([frame])
    assert np.isnan(image[0, 0, 3]) and image[0, 1, 3] == pytest.approx(0.9)
    assert not np.isnan(image[0, :, :3]).any()
    validate_keypoints(image, "image")


def test_no_frame_gives_empty_arrays():
    image, world = pose._to_arrays([])
    assert image.shape == world.shape == (0, NUM_LANDMARKS, 4)


def test_model_path_comes_from_the_environment(monkeypatch, tmp_path):
    monkeypatch.setenv(pose.MODEL_ENV, str(tmp_path / "modele.task"))
    assert pose.model_path() == tmp_path / "modele.task"
    monkeypatch.setenv(pose.MODEL_ENV, "  ")  # vide : chemin par défaut dans le dossier des jeux de données
    monkeypatch.setenv(pose.DATASETS_ENV, str(tmp_path))
    assert pose.model_path() == tmp_path / "models" / pose.MODEL_FILE


def write_blank_video(path: Path, frames=10, fps=10.0) -> str:
    cv2 = pytest.importorskip("cv2")
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), fps, (64, 48))
    for _ in range(frames):
        writer.write(np.zeros((48, 64, 3), dtype=np.uint8))
    writer.release()
    return str(path)


def test_missing_model_is_reported(monkeypatch, tmp_path):
    pytest.importorskip("mediapipe")
    monkeypatch.setenv(pose.MODEL_ENV, str(tmp_path / "absent.task"))
    with pytest.raises(FileNotFoundError, match="absent.task"):
        pose.extract(write_blank_video(tmp_path / "vide.mp4"))


@pytest.mark.skipif(not HAS_MODEL, reason="modèle MediaPipe absent (docs/INSTALLATION.md)")
def test_real_extraction_of_an_empty_scene(tmp_path):
    pytest.importorskip("mediapipe")
    points = pose.extract(write_blank_video(tmp_path / "vide.mp4", frames=10, fps=10.0))
    assert set(points) == {"image", "world", "fps"}
    assert points["fps"] == pytest.approx(10.0)
    for space in ("image", "world"):
        validate_keypoints(points[space], space)
        assert points[space].shape == (10, NUM_LANDMARKS, 4)
        assert np.isnan(points[space]).all()  # personne dans l'image


@pytest.mark.skipif(not HAS_MODEL, reason="modèle MediaPipe absent (docs/INSTALLATION.md)")
def test_analyze_with_real_extraction_reports_no_person(monkeypatch, tmp_path):
    pytest.importorskip("mediapipe")
    monkeypatch.delenv("AI_POSE", raising=False)
    result = analyze(write_blank_video(tmp_path / "vide.mp4"), Exercise.SQUAT)
    assert result.failure is not None and result.failure.code == FailureCode.NO_PERSON_DETECTED
