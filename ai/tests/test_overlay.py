"""Tests de la vidéo annotée (ai/overlay.py, M2.14) : format de sortie, couleurs au bon moment, cas limites.

Petite vidéo fabriquée (fond uni) et squelette debout fabriqué (test_squat_counting.squat_video) : on relit la vidéo
produite et on regarde la couleur d'un pixel du squelette (milieu de la cuisse gauche).
"""

from pathlib import Path

import numpy as np
import pytest

from ai import overlay
from ai.tests.test_squat_counting import squat_video
from coach_contracts.analysis import Repetition
from coach_contracts.conventions import RepLabel
from coach_contracts.keypoints import INDEX

cv2 = pytest.importorskip("cv2")
pytest.importorskip("imageio_ffmpeg")

FPS, FRAMES, SIZE = 10.0, 30, (160, 120)  # 3 s
REPS = [
    Repetition(index=1, start_s=0.5, end_s=1.5, label=RepLabel.CORRECT, errors=[], key_angle_deg=95.0),
    Repetition(index=2, start_s=1.5, end_s=2.5, label=RepLabel.INCORRECT, errors=["KNEES_INSIDE"],
               key_angle_deg=100.0),
]


def write_video(path: Path, size: tuple[int, int] = SIZE, frames: int = FRAMES) -> Path:
    """Vidéo grise unie, écrite par ffmpeg en yuv444p : ce format garde les dimensions impaires (OpenCV les
    arrondirait), pour tester qu'elles sont bien rendues paires à la sortie."""
    import imageio_ffmpeg

    writer = imageio_ffmpeg.write_frames(str(path), size, fps=FPS, codec="libx264", pix_fmt_out="yuv444p",
                                         macro_block_size=1)
    writer.send(None)
    for _ in range(frames):
        writer.send(np.full((size[1], size[0], 3), 60, dtype=np.uint8).tobytes())
    writer.close()
    return path


def standing(frames: int = FRAMES) -> np.ndarray:
    """Points « image » d'une personne debout, immobile, au milieu de l'image."""
    _, image = squat_video([], frames=frames)
    return image


def read(path: str) -> tuple[list[np.ndarray], float, str]:
    capture = cv2.VideoCapture(path)
    fps, fourcc = capture.get(cv2.CAP_PROP_FPS), int(capture.get(cv2.CAP_PROP_FOURCC)).to_bytes(4, "little")
    frames = []
    while True:
        ok, frame = capture.read()
        if not ok:
            break
        frames.append(frame)
    capture.release()
    return frames, fps, fourcc.decode(errors="replace").lower()


def thigh_pixel(frame: np.ndarray, image: np.ndarray, index: int) -> np.ndarray:
    """Couleur (R, V, B) au milieu de la cuisse gauche, à l'image `index`."""
    height, width = frame.shape[:2]
    middle = (image[index, INDEX["left_hip"], :2] + image[index, INDEX["left_knee"], :2]) / 2
    x, y = int(round(middle[0] * width)), int(round(middle[1] * height))
    return frame[y, x, ::-1].astype(int)  # BGR -> RVB


def test_points_of_the_test_skeleton_are_inside_the_image():
    image = standing()
    assert np.nanmin(image[..., :2]) > 0 and np.nanmax(image[..., :2]) < 1


def test_output_is_h264_with_the_same_frames_and_rate(tmp_path):
    out = overlay.render(str(write_video(tmp_path / "in.mp4")), standing(), REPS, str(tmp_path / "out" / "a.mp4"))
    assert out == str(tmp_path / "out" / "a.mp4")  # dossier créé au besoin
    frames, fps, codec = read(out)
    assert len(frames) == FRAMES and fps == pytest.approx(FPS) and codec in ("h264", "avc1")
    assert frames[0].shape[:2] == (SIZE[1], SIZE[0])


def test_each_repetition_gets_its_colour_at_the_right_time(tmp_path):
    image = standing()
    frames, _, _ = read(overlay.render(str(write_video(tmp_path / "in.mp4")), image, REPS, str(tmp_path / "o.mp4")))
    red, green, blue = thigh_pixel(frames[10], image, 10)  # 1,0 s : répétition 1, correcte
    assert green > 120 and green > red + 40 and green > blue + 40
    red, green, blue = thigh_pixel(frames[20], image, 20)  # 2,0 s : répétition 2, incorrecte
    assert red > 160 and red > green + 30 and red > blue + 80
    gray = thigh_pixel(frames[27], image, 27)  # 2,7 s : entre deux répétitions
    assert gray.min() > 140 and gray.max() - gray.min() < 30
    assert thigh_pixel(frames[27], image, 27).mean() > frames[27][-2, -2].mean() + 60  # dessiné sur le fond (60)


def test_banner_text_follows_the_repetitions():
    assert overlay.label(0.2, REPS) == ("Squats : 0 / 2", overlay.IDLE_COLOR)
    assert overlay.label(1.0, REPS) == ("Squat 1 / 2 : correct", overlay.CORRECT_COLOR)
    assert overlay.label(1.5, REPS) == ("Squat 2 / 2 : genoux qui rentrent", overlay.INCORRECT_COLOR)  # fin exclue
    assert overlay.label(2.7, REPS) == ("Squats : 2 / 2", overlay.IDLE_COLOR)
    assert overlay.active_repetition(2.5, REPS) is None


def test_the_banner_names_each_error_without_accents():
    from ai.exercises.squat import RULES

    assert set(overlay.ERROR_LABELS) == set(RULES)  # un libellé par code du catalogue squat
    assert all(text.isascii() for text in overlay.ERROR_LABELS.values())  # la police intégrée n'a pas d'accents
    two = Repetition(index=1, start_s=0.0, end_s=1.0, label=RepLabel.INCORRECT,
                     errors=["LIFTED_HEELS", "NEW_CODE"], key_angle_deg=None)
    assert overlay.label(0.5, [two])[0] == "Squat 1 / 1 : talons qui montent + NEW_CODE"  # code inconnu : tel quel


def test_missing_points_and_points_outside_the_image_are_not_drawn(tmp_path):
    image = standing()
    image[15:25] = np.nan  # personne absente pendant 1 s
    image[:, INDEX["left_knee"], 0] = 1.5  # genou gauche hors du cadre : la cuisse gauche n'est pas tracée
    frames, _, _ = read(overlay.render(str(write_video(tmp_path / "in.mp4")), image, REPS, str(tmp_path / "o.mp4")))
    assert len(frames) == FRAMES
    pure = standing()
    for index in (10, 20):  # rien à l'endroit de la cuisse gauche (fond gris uni, à la compression près)
        assert np.abs(thigh_pixel(frames[index], pure, index) - 60).max() < 25


def test_fewer_points_than_frames_and_odd_sizes_are_accepted(tmp_path):
    video = write_video(tmp_path / "in.mp4", size=(161, 121))
    assert read(str(video))[0][0].shape[:2] == (121, 161)  # l'entrée est vraiment impaire
    frames, _, _ = read(overlay.render(str(video), standing()[:10], REPS, str(tmp_path / "o.mp4")))
    assert len(frames) == FRAMES and frames[0].shape[:2] == (120, 160)  # dimensions paires pour H.264


def test_an_unreadable_video_is_reported(tmp_path):
    with pytest.raises(FileNotFoundError):
        overlay.render(str(tmp_path / "absente.mp4"), standing(), REPS, str(tmp_path / "o.mp4"))
    assert not (tmp_path / "o.mp4").exists()
