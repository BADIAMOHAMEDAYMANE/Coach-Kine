"""Vidéo annotée produite par analyze() (M3.13) et overlay.render() généralisé au bras.

Petite vidéo fabriquée (test_overlay.write_video, 10 images/s) et squelette factice d'analyze (AI_POSE=fake), qui lève
le bras droit toutes les 3 s : la vidéo annotée est écrite à côté de la vidéo, son nom est dans annotated_video, et un
rendu impossible ne fait jamais échouer l'analyse.
"""

import inspect

import numpy as np
import pytest

from ai import overlay
from ai.core import analyze as analysis
from ai.core.analyze import (
    ANNOTATED_ENV,
    POSE_ENV,
    analyze,
    annotated_video_path,
    fake_extract,
    fake_repetitions,
)
from ai.exercises.arm_abduction import RULES as ARM_RULES
from ai.tests.test_overlay import FPS, read, write_video
from coach_contracts.analysis import Repetition
from coach_contracts.conventions import Exercise, RepLabel, Status
from coach_contracts.keypoints import INDEX

cv2 = pytest.importorskip("cv2")
pytest.importorskip("imageio_ffmpeg")

FRAMES = 70  # 7 s à 10 images/s : 2 répétitions du squelette factice


@pytest.fixture
def video(tmp_path, monkeypatch):
    """Vidéo de patient fabriquée, analysée avec le squelette factice ; vidéo annotée activée (réglage par défaut)."""
    monkeypatch.setenv(POSE_ENV, "fake")
    monkeypatch.delenv(ANNOTATED_ENV, raising=False)
    return write_video(tmp_path / "patient.mp4", frames=FRAMES)


@pytest.mark.parametrize("exercise", list(Exercise))
def test_the_annotated_video_is_written_next_to_the_video_and_named_in_the_result(video, exercise):
    result = analyze(str(video), exercise)
    assert result.status == Status.DONE
    assert result.annotated_video == "patient_annotee.mp4"
    frames, fps, fourcc = read(str(video.with_name(result.annotated_video)))
    assert len(frames) == FRAMES and fps == pytest.approx(FPS) and fourcc in ("avc1", "h264")  # H.264


def test_the_arm_video_counts_the_arm_repetitions(video):
    result = analyze(str(video), Exercise.ARM_ABDUCTION)
    assert result.repetitions == fake_repetitions(FRAMES / FPS) == 2


def test_no_annotated_video_when_it_is_switched_off(video, monkeypatch):
    monkeypatch.setenv(ANNOTATED_ENV, "0")
    result = analyze(str(video), Exercise.ARM_ABDUCTION)
    assert result.status == Status.DONE and result.annotated_video is None
    assert not annotated_video_path(str(video)).exists()


def test_a_failed_rendering_never_fails_the_analysis(video, monkeypatch, caplog):
    def broken(video_path, image_points, reps, out_path, exercise):
        with open(out_path, "wb") as file:  # fichier commencé, puis ffmpeg qui échoue
            file.write(b"\0")
        raise RuntimeError("ffmpeg absent")

    monkeypatch.setattr(analysis.overlay, "render", broken)
    result = analyze(str(video), Exercise.ARM_ABDUCTION)
    assert result.status == Status.DONE and result.repetitions == 2 and result.annotated_video is None
    assert not annotated_video_path(str(video)).exists()  # le fichier commencé est effacé
    assert "Vidéo annotée impossible" in caplog.text


def test_a_failed_analysis_has_no_annotated_video(tmp_path, monkeypatch):
    monkeypatch.delenv(ANNOTATED_ENV, raising=False)
    path = tmp_path / "patient.avi"
    path.write_bytes(b"pas une video")
    result = analyze(str(path), Exercise.ARM_ABDUCTION)
    assert result.status == Status.FAILED and result.annotated_video is None
    assert not annotated_video_path(str(path)).exists()


def test_the_annotated_video_path_sits_next_to_the_video():
    assert annotated_video_path("/stockage/videos/abc.mov").as_posix() == "/stockage/videos/abc_annotee.mp4"


def test_arm_labels_name_the_arm_errors_and_the_squat_labels_do_not_change():
    reps = [
        Repetition(index=1, start_s=0.0, end_s=1.0, label=RepLabel.CORRECT, errors=[], key_angle_deg=150.0),
        Repetition(
            index=2,
            start_s=1.0,
            end_s=2.0,
            label=RepLabel.INCORRECT,
            errors=["BENT_ARM", "HEAD_TO_SIDE"],
            key_angle_deg=120.0,
        ),
    ]
    arm = Exercise.ARM_ABDUCTION
    assert overlay.label(0.5, reps, arm) == ("Bras 1 / 2 : correct", overlay.CORRECT_COLOR)
    assert overlay.label(1.5, reps, arm) == ("Bras 2 / 2 : coude qui plie + tete qui penche", overlay.INCORRECT_COLOR)
    assert overlay.label(2.5, reps, arm) == ("Bras : 2 / 2", overlay.IDLE_COLOR)
    assert (
        overlay.label(0.5, reps)
        == overlay.label(0.5, reps, Exercise.SQUAT)
        == ("Squat 1 / 2 : correct", overlay.CORRECT_COLOR)
    )


def test_every_arm_error_has_a_short_label_without_accents():
    assert set(overlay.ARM_ERROR_LABELS) == set(ARM_RULES)  # un libellé par code du catalogue du bras
    assert all(text.isascii() for text in overlay.ARM_ERROR_LABELS.values())  # la police intégrée n'a pas d'accents
    assert set(overlay.LABELS) == set(overlay.NAMES) == set(overlay.SKELETONS) == set(Exercise)


def test_the_squat_stays_the_default_and_a_plain_string_is_accepted():
    for function in (overlay.render, overlay.label):  # condition de M2 : exercise vaut « squat » par défaut
        assert inspect.signature(function).parameters["exercise"].default == "squat"
    assert overlay.label(0.0, [], "arm_abduction") == overlay.label(0.0, [], Exercise.ARM_ABDUCTION)


def test_the_arm_skeleton_draws_the_moving_arm_and_the_squat_skeleton_does_not():
    from PIL import Image

    points = np.full((len(INDEX), 2), np.nan, dtype=np.float32)
    points[INDEX["right_shoulder"]] = (100.0, 40.0)
    points[INDEX["right_elbow"]] = (60.0, 40.0)
    points[INDEX["right_wrist"]] = (20.0, 40.0)
    middle_of_forearm = (40, 40)
    for skeleton, drawn in ((overlay.SKELETONS[Exercise.ARM_ABDUCTION], True), (overlay.SKELETON, False)):
        frame = Image.new("RGB", (160, 120), (0, 0, 0))
        overlay.draw(frame, points, (255, 0, 0), 3, skeleton)
        assert (frame.getpixel(middle_of_forearm) == (255, 0, 0)) is drawn
    assert overlay.SKELETONS[Exercise.SQUAT] == overlay.SKELETON  # le squat garde son squelette


def test_analyze_renders_with_the_exercise_of_the_video(video, monkeypatch):
    calls = []

    def spy(video_path, image_points, reps, out_path, exercise):
        calls.append((video_path, image_points, len(reps), out_path, exercise))
        return out_path

    monkeypatch.setattr(analysis.overlay, "render", spy)
    result = analyze(str(video), Exercise.ARM_ABDUCTION)
    [(video_path, image_points, count, out_path, exercise)] = calls
    assert (video_path, count, out_path, exercise) == (
        str(video),
        2,
        str(annotated_video_path(str(video))),
        Exercise.ARM_ABDUCTION,
    )
    np.testing.assert_array_equal(image_points, fake_extract(str(video))["image"])  # points « image », pas « world »
    assert result.annotated_video == "patient_annotee.mp4"


@pytest.mark.parametrize(("exercise", "drawn"), [(Exercise.ARM_ABDUCTION, True), (Exercise.SQUAT, False)])
def test_the_rendered_arm_video_shows_the_forearm(tmp_path, exercise, drawn):
    points = np.full((10, len(INDEX), 4), np.nan, dtype=np.float32)
    for name, (x, y) in {
        "right_shoulder": (0.40, 0.40),
        "right_elbow": (0.25, 0.40),
        "right_wrist": (0.10, 0.40),
        "left_shoulder": (0.60, 0.40),
        "right_hip": (0.42, 0.75),
        "left_hip": (0.58, 0.75),
    }.items():
        points[:, INDEX[name]] = (x, y, 0.0, 1.0)
    out = overlay.render(
        str(write_video(tmp_path / "in.mp4", frames=10)), points, [], str(tmp_path / "o.mp4"), exercise=exercise
    )
    frames, _, _ = read(out)
    forearm = frames[5][48, 28]  # milieu de l'avant-bras droit (x 0,175 × 160, y 0,40 × 120), en BGR
    assert bool(forearm.mean() > 150) is drawn  # squelette gris clair entre deux répétitions ; fond gris foncé (60)
