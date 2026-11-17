"""Tests des vidéos réelles du squat (ai/training/squat/real_videos.py, M2.9) : vérité terrain et contrôle des vidéos
de calibration et de test. La partie commune au bras (ai/core/real_videos.py) est testée en détail par
test_real_videos.py ; ici : ce qui change pour le squat.

Sans vraie vidéo : la lecture du fichier est simulée et un squelette fabriqué (hanches qui descendent à chaque squat,
test_squat_counting.squat_video) remplace l'extraction de pose.
"""

from pathlib import Path

import numpy as np
import pytest

from ai.core import analyze as analysis
from ai.core.analyze import VideoInfo
from ai.core.real_videos import COLUMNS
from ai.tests.test_squat_counting import squat_video
from ai.tests.test_squat_features import rotate
from ai.training.squat import real_videos
from ai.training.squat.real_videos import (
    GROUND_TRUTH,
    check_video,
    load_ground_truth,
    main,
    quality_checks,
)
from coach_contracts.keypoints import INDEX

FPS, FRAMES = 30.0, 300  # 10 s, trois squats
PAGE = "https://www.pexels.com/video/"
GOOD_ROWS = [
    f"squat/calibration/p1/pexels_1000001.mp4;p1;calibration;3;;{PAGE}femme-squat-1000001/;;",
    f"squat/test/p2/pexels_1000002.mp4;p2;test;3;KNEES_INSIDE;{PAGE}homme-squat-1000002/;1.5-11;genoux rentrés",
]
HIPS = [INDEX["left_hip"], INDEX["right_hip"]]


def write_truth(folder: Path, rows: list[str]) -> Path:
    path = folder / "squat.csv"
    path.write_text("\n".join([";".join(COLUMNS), *rows]) + "\n", encoding="utf-8")
    return path


def three_squats() -> tuple[np.ndarray, np.ndarray]:
    return squat_video([60, 150, 240], frames=FRAMES)


@pytest.fixture
def fake_video(monkeypatch):
    """Toute vidéo lue dure 10 s à 30 images/s et donne trois squats fabriqués."""
    world, image = three_squats()
    monkeypatch.setattr(analysis, "read_video_info",
                        lambda path: VideoInfo(fps=FPS, frame_count=FRAMES, duration_s=FRAMES / FPS))
    monkeypatch.setattr(analysis, "pose_extractor",
                        lambda: (lambda path: {"world": world, "image": image, "fps": FPS}))


def _row(line: str) -> dict:
    return dict(zip(COLUMNS, line.split(";"), strict=True))


# ------------------------------------------------------------------------------------------------- vérité terrain


def test_ground_truth_in_the_repo_is_valid():
    truth = load_ground_truth(GROUND_TRUTH)  # chaque ligne ajoutée passe par ce contrôle
    assert tuple(truth.columns) == COLUMNS
    assert (truth["group"] == "calibration").any() and (truth["group"] == "test").any()


def test_squat_videos_have_their_own_folder_and_catalog(tmp_path):
    truth = load_ground_truth(write_truth(tmp_path, GOOD_ROWS))
    assert list(truth["error"]) == ["", "KNEES_INSIDE"] and list(truth["repetitions"]) == [3, 3]
    rows = [
        "bras/test/p2/pexels_2.mp4;p2;test;3;;équipe;;",  # rangée avec les vidéos du bras
        "squat/test/p3/pexels_3.mp4;p3;test;3;LOW_ABDUCTION;équipe;;",  # code du bras, absent du catalogue squat
    ]
    with pytest.raises(ValueError) as error:
        load_ground_truth(write_truth(tmp_path, rows))
    message = str(error.value)
    assert message.startswith("vérité terrain du squat invalide")
    assert "« bras/test/p2/pexels_2.mp4 » : à ranger dans squat/test/p2/" in message
    assert "erreur « LOW_ABDUCTION » : vide, ou un code de data/catalogs/squat.csv" in message


# ------------------------------------------------------------------------------------------------- qualité des vidéos


def test_a_good_squat_video_has_no_problem():
    world, image = three_squats()
    measures, problems = quality_checks(world, image, FPS, FRAMES / FPS)
    assert problems == []
    assert measures == pytest.approx({"person_ratio": 1.0, "visible_ratio": 1.0, "inside_ratio": 1.0,
                                      "view_deg": 0.0}, abs=0.5)


def test_a_profile_video_is_measured_but_kept():
    # Le module squat juge un squat de profil (sans les erreurs latérales) : l'angle de vue n'écarte pas la vidéo
    world, image = three_squats()
    measures, problems = quality_checks(rotate(world, 90), image, FPS, FRAMES / FPS)
    assert problems == [] and measures["view_deg"] == pytest.approx(90, abs=1)


def test_standing_within_the_first_and_last_second_is_enough():
    # Vidéo lancée en fin de remontée (0,5 s) puis debout avant le premier squat : la première répétition se borne.
    # À la fin, debout un peu plus bas qu'au départ (10 % de l'amplitude, sous DEPTH_LOW) : c'est encore debout
    world, image = three_squats()
    image[:15, HIPS, 1] += 0.15
    image[-45:, HIPS, 1] += 0.015
    image[-15:, HIPS, 1] += 0.135
    assert quality_checks(world, image, FPS, FRAMES / FPS)[1] == []


def test_bad_squat_videos_are_explained():
    world, image = three_squats()
    low_start, low_end, shifted = image.copy(), image.copy(), image.copy()
    low_start[:45, HIPS, 1] += 0.15  # vidéo lancée en bas du squat (1,5 s)
    low_end[-45:, HIPS, 1] += 0.15  # vidéo arrêtée en bas du squat
    shifted[..., 1] += 0.3  # personne trop bas dans l'image : les pieds sortent du cadre
    still_world, still_image = squat_video([], frames=FRAMES)
    absent_world, absent_image = world.copy(), image.copy()
    absent_world[:200], absent_image[:200] = np.nan, np.nan  # personne absente des deux tiers des images
    cases = {
        "Déjà en flexion au début": (world, low_start),
        "Encore en flexion à la fin": (world, low_end),
        "Corps hors du cadre": (world, shifted),
        "La personne ne descend presque pas": (still_world, still_image),
        "Aucune personne détectée sur 67 % des images": (absent_world, absent_image),
    }
    for expected, (w, i) in cases.items():
        _, problems = quality_checks(w, i, FPS, len(w) / FPS)
        assert any(problem.startswith(expected) for problem in problems), (expected, problems)
    _, problems = quality_checks(world, shifted, FPS, FRAMES / FPS)
    assert any("de la tête aux pieds" in problem for problem in problems)  # conseil propre au squat


# ------------------------------------------------------------------------------------------------- calibration et test


def test_a_calibration_video_shows_the_squat_module_result(fake_video, tmp_path):
    check = check_video(_row(GOOD_ROWS[0]), tmp_path)
    assert check.problems == [] and check.counted == 3 and check.errors is not None


def test_a_test_video_never_runs_the_squat_module(fake_video, tmp_path, monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("module du squat lancé sur une vidéo de test")

    monkeypatch.setattr(real_videos, "analyze_squat", forbidden)
    check = check_video(_row(GOOD_ROWS[1]), tmp_path)
    assert check.problems == [] and check.counted is None and check.errors is None


def test_main_checks_every_squat_video_and_hides_test_results(fake_video, tmp_path, capsys):
    truth = write_truth(tmp_path, GOOD_ROWS)
    assert main(["--ground-truth", str(truth), "--videos-dir", str(tmp_path)]) == 0
    out = capsys.readouterr().out
    assert "3/3 rép." in out  # calibration : trois squats comptés
    test_row = next(line for line in out.splitlines() if "pexels_1000002.mp4" in line and "[2/2]" not in line)
    assert "caché (test)" in test_row and "rép." not in test_row
    assert "2 vidéos : 2 exploitables, 0 à écarter." in out
