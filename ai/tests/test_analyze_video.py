"""Tests du contrôle de la vidéo dans analyze() (M3.3) : format, durée et codes d'échec du contrat C4."""

import numpy as np
import pytest

from ai.core.analyze import AnalysisFailed, analyze, read_video_info
from coach_contracts.analysis import AnalysisResult, FailureCode
from coach_contracts.conventions import FPS, Exercise, Status

cv2 = pytest.importorskip("cv2")  # OpenCV : cd ai ; pip install -r requirements.txt


def write_video(path, seconds, fps=5.0, fourcc="mp4v"):
    """Écrit une petite vidéo de la durée voulue (64 × 48 pixels, cadence basse pour aller vite)."""
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*fourcc), fps, (64, 48))
    assert writer.isOpened(), "OpenCV ne sait pas écrire cette vidéo"
    for i in range(round(seconds * fps)):
        writer.write(np.full((48, 64, 3), i % 256, dtype=np.uint8))
    writer.release()
    return str(path)


def test_short_mp4_is_accepted(tmp_path):
    info = read_video_info(write_video(tmp_path / "ok.mp4", seconds=2))
    assert info.fps == pytest.approx(5.0)
    assert info.frame_count == 10
    assert info.duration_s == pytest.approx(2.0)


def test_mov_is_accepted_whatever_the_case_of_the_extension(tmp_path):
    assert read_video_info(write_video(tmp_path / "telephone.MOV", seconds=1)).duration_s == pytest.approx(1.0)


def test_60_seconds_is_accepted(tmp_path):
    assert read_video_info(write_video(tmp_path / "limite.mp4", seconds=60)).duration_s == pytest.approx(60.0)


def test_a_few_hundredths_over_60_seconds_are_tolerated(tmp_path):
    # Durée arrondie au dixième : 60,04 s passe (sinon le message dirait « 60,0 s : 60 s au maximum »)
    info = read_video_info(write_video(tmp_path / "presque.mp4", seconds=60.04, fps=25.0))
    assert info.duration_s == pytest.approx(60.04)


@pytest.mark.parametrize("exercise", list(Exercise))
def test_too_long_video_fails_with_its_real_duration(tmp_path, exercise):
    result = analyze(write_video(tmp_path / "longue.mp4", seconds=61), exercise)
    assert isinstance(result, AnalysisResult)
    assert result.status == Status.FAILED
    assert result.exercise == exercise
    assert result.failure.code == FailureCode.VIDEO_TOO_LONG
    assert result.failure.detail == "Vidéo de 61,0 s : 60 s au maximum."
    assert result.fps == pytest.approx(5.0)
    assert result.duration_s == pytest.approx(61.0)
    assert result.reps == [] and result.model_version is None and result.annotated_video is None


def test_other_extension_is_unsupported_even_if_readable(tmp_path):
    result = analyze(write_video(tmp_path / "video.avi", seconds=1, fourcc="MJPG"), Exercise.SQUAT)
    assert result.failure.code == FailureCode.UNSUPPORTED_FORMAT


def test_unreadable_file_is_unsupported(tmp_path):
    fake = tmp_path / "pas_une_video.mp4"
    fake.write_text("ceci n'est pas une vidéo", encoding="utf-8")
    result = analyze(str(fake), Exercise.ARM_ABDUCTION)
    assert result.failure.code == FailureCode.UNSUPPORTED_FORMAT
    assert result.fps == FPS  # vidéo illisible : cadence de la convention C1 (le schéma exige fps > 0)
    assert result.duration_s == 0


def test_missing_file_is_an_internal_error(tmp_path):
    result = analyze(str(tmp_path / "absente.mp4"), Exercise.SQUAT)
    assert result.failure.code == FailureCode.INTERNAL_ERROR


def test_check_raises_and_analyze_returns(tmp_path):
    # Le contrôle lève l'échec ; analyze() le renvoie comme résultat, sans exception
    with pytest.raises(AnalysisFailed) as raised:
        read_video_info(str(tmp_path / "absente.mp4"))
    assert raised.value.failure.code == FailureCode.INTERNAL_ERROR
