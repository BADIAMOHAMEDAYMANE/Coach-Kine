"""Tests des vidéos réelles du bras (ai/training/arm_abduction/real_videos.py, M3.9) : vérité terrain et contrôle
des vidéos de calibration et de test.

Sans vraie vidéo : la lecture du fichier est simulée et le squelette factice de M3.5 (AI_POSE=fake) remplace
l'extraction de pose. Le test REHAB26 vérifie que l'angle de vue signé trouve le côté de la caméra.
"""

import os
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from ai.core import analyze as analysis
from ai.core.analyze import POSE_ENV, AnalysisFailed, VideoInfo, fake_extract, fake_repetitions
from ai.exercises.arm_abduction import estimated_view_angle
from ai.tests.test_arm_features import image_of, pose, turn
from ai.training.arm_abduction import real_videos
from ai.training.arm_abduction.real_videos import (
    COLUMNS,
    GROUND_TRUTH,
    check_video,
    load_ground_truth,
    main,
    quality_checks,
    signed_view_angle,
)
from coach_contracts.analysis import FailureCode
from coach_contracts.keypoints import INDEX

REPO = Path(__file__).resolve().parents[2]
DATASETS = Path(os.environ.get("KINE_DATASETS", REPO.parent / "datasets"))
HAS_REHAB26 = (DATASETS / "rehab26" / "Segmentation.csv").exists()
FPS, SECONDS = 30.0, 10.0  # squelette factice : 3 répétitions en 10 s
PAGE = "https://www.pexels.com/video/"
GOOD_ROWS = [
    f"bras/calibration/p1/pexels_1000001.mp4;p1;calibration;3;;{PAGE}homme-bras-1000001/;;",
    f"bras/calibration/p1/pexels_1000002.mp4;p1;calibration;3;LOW_ABDUCTION;{PAGE}homme-bras-1000002/;2.1-18.2;",
    f"bras/test/p2/pexels_1000003.mp4;p2;test;3;BENT_ARM;{PAGE}femme-bras-1000003/;0,5-12;coude plié vers 90°",
]


def write_truth(folder: Path, rows: list[str]) -> Path:
    path = folder / "arm_abduction.csv"
    path.write_text("\n".join([";".join(COLUMNS), *rows]) + "\n", encoding="utf-8")
    return path


@pytest.fixture
def fake_video(monkeypatch):
    """Toute vidéo lue dure 10 s à 30 images/s et donne le squelette factice (AI_POSE=fake)."""
    frames = round(SECONDS * FPS)
    info = VideoInfo(fps=FPS, frame_count=frames, duration_s=frames / FPS)
    monkeypatch.setattr(analysis, "read_video_info", lambda path: info)
    monkeypatch.setenv(POSE_ENV, "fake")
    return info


# ------------------------------------------------------------------------------------------------- vérité terrain


def test_ground_truth_in_the_repo_is_valid():
    truth = load_ground_truth(GROUND_TRUTH)  # chaque ligne ajoutée passe par ce contrôle
    assert tuple(truth.columns) == COLUMNS


def test_a_valid_ground_truth_is_read(tmp_path):
    truth = load_ground_truth(write_truth(tmp_path, [row.replace(";p1;", " ; p1 ;") for row in GOOD_ROWS]))
    assert list(truth["person"]) == ["p1", "p1", "p2"]  # espaces autour des valeurs retirés
    assert list(truth["repetitions"]) == [3, 3, 3]
    assert list(truth["error"]) == ["", "LOW_ABDUCTION", "BENT_ARM"]


def test_every_ground_truth_mistake_is_reported(tmp_path):
    rows = [
        GOOD_ROWS[0],
        GOOD_ROWS[0],  # en double
        "bras/test/p2/pexels_2.mp4;Achraf;test;5;;équipe;;",  # un nom au lieu d'un code
        "bras/essai/p3/pexels_3.mp4;p3;essai;5;;équipe;;",  # groupe inconnu
        "bras/test/p2/pexels_4.avi;p2;test;0;BENT_ARM;équipe;;",  # format refusé, 0 répétition
        "bras/test/p2/pexels_5.mp4;p2;test;5;HEAD_TILT;équipe;;",  # code absent du catalogue
        "bras/calibration/p2/pexels_6.mp4;p2;calibration;5;LOW_ABDUCTION;équipe;;",  # p2 dans deux groupes
        "bras/test/p4/pexels_7.mp4;p3;test;5;ARM_FORWARD;équipe;;",  # dossier d'une autre personne
        "bras/test/p3/pexels_8.mp4;p3;test;5;;;;",  # source oubliée
        "bras/test/p3/pexels_9.mp4;p3;test;5;;une vidéo YouTube;;",  # source qui n'est pas une page
        "bras/test/p3/pexels_10.mp4;p3;test;5;;équipe;18-2;",  # fin avant le début
        "bras/test/p3/pexels_11.mp4;p3;test;5;;équipe;0-75;",  # extrait trop long
        "bras/test/p3/pexels_12.mp4;p3;test;5;;équipe;de 2 à 18 s;",  # extrait mal écrit
        "bras/test/p3/..\\..\\..\\pexels_13.mp4;p3;test;5;;équipe;;",  # nom qui sortirait du dossier (sous Windows)
        "bras/test/p3/pexels 14.mp4;p3;test;5;;équipe;;",  # espace dans le nom
    ]
    with pytest.raises(ValueError) as error:
        load_ground_truth(write_truth(tmp_path, rows))
    message = str(error.value)
    for expected in (
        "vidéo en double",
        "« Achraf »",
        "« essai »",
        "MP4 ou MOV",
        "répétitions « 0 »",
        "« HEAD_TILT »",
        "p2 est dans plusieurs groupes",
        "une seule personne en calibration, trouvé : p1, p2",
        "ligne 9 : vidéo « bras/test/p4/pexels_7.mp4 » : à ranger dans bras/test/p3/",
        "ligne 10 : source vide",
        "« une vidéo YouTube »",
        "extrait « 18-2 » : la fin après le début",
        "extrait « 0-75 »",
        "extrait « de 2 à 18 s »",
        "ligne 15 : vidéo « bras/test/p3/..\\..\\..\\pexels_13.mp4 » : à ranger",
        "ligne 16 : vidéo « bras/test/p3/pexels 14.mp4 » : à ranger dans bras/test/p3/ sous un nom",
    ):
        assert expected in message


def test_source_file_and_clip_bounds():
    assert real_videos.source_file(f"{PAGE}a-man-working-out-using-dumbbell-5319084/") == "pexels_5319084.mp4"
    assert real_videos.source_file("https://pixabay.com/videos/arm-raise-12345/") == "pixabay_12345.mp4"
    others = [
        "équipe",
        "youtube 5319084",
        "https://[pexels/a-1/",  # pas une page, adresse mal formée
        "//www.pexels.com/video/a-1/",
        "https://www.pexels.com:8080/video/a-1/",
        "https://videos.pexels.com/a-1/",
        f"{PAGE}a-1/?utm_source=x",
        f"{PAGE}a-1/#top",
        f"{PAGE}a 1/",
        f"{PAGE}{'1' * 5000}a",
    ]
    assert [real_videos.source_file(other) for other in others] == [None] * len(others)
    assert real_videos.clip_bounds("2.1-18.2") == (2.1, 18.2) == real_videos.clip_bounds("2,1 - 18,2")
    with pytest.raises(ValueError):
        real_videos.clip_bounds("2.1 à 18.2")


def test_wrong_columns_are_rejected(tmp_path):
    path = tmp_path / "arm_abduction.csv"
    path.write_text("video;reps;error\n", encoding="utf-8")
    with pytest.raises(ValueError, match="colonnes attendues"):
        load_ground_truth(path)


# ------------------------------------------------------------------------------------------------- angle de vue


@pytest.mark.parametrize("view", [-60.0, -30.0, 0.0, 30.0, 60.0])
def test_signed_view_angle_tells_on_which_side_the_camera_is(view):
    world = turn(pose(), -view)
    right, left = (float(world[0, INDEX[f"{side}_shoulder"], 2]) for side in ("right", "left"))
    assert (right < left) == (view > 0)  # caméra à droite de la personne : son épaule droite est plus proche (z < 0)
    assert signed_view_angle(world) == pytest.approx(view, abs=0.5)
    assert abs(signed_view_angle(world)) == pytest.approx(estimated_view_angle(world), abs=1e-6)


# ------------------------------------------------------------------------------------------------- qualité des vidéos


def test_a_good_video_has_no_problem(fake_video):
    points = fake_extract("video.mp4")
    measures, problems = quality_checks(points["world"], points["image"], FPS, SECONDS)
    assert problems == []
    assert measures == pytest.approx(
        {"person_ratio": 1.0, "visible_ratio": 1.0, "inside_ratio": 1.0, "view_deg": 0.0}, abs=0.5
    )


def _still_arm(world: np.ndarray) -> np.ndarray:
    """Même squelette, bras droit immobile le long du corps (position de la première image)."""
    still = world.copy()
    arm = [INDEX[name] for name in ("right_elbow", "right_wrist", "right_pinky", "right_index", "right_thumb")]
    still[:, arm] = world[0, arm]
    return still


def test_bad_videos_are_explained(fake_video):
    points = fake_extract("video.mp4")
    world, image = points["world"], points["image"]
    shifted = image.copy()
    shifted[..., 1] -= 0.25  # personne trop haut dans l'image : la tête et la main levée sortent du cadre
    absent_world, absent_image = world.copy(), image.copy()
    absent_world[:200], absent_image[:200] = np.nan, np.nan  # personne absente des deux tiers des images
    cases = {
        "Corps hors du cadre": (world, shifted),
        "Caméra du côté gauche de la personne (-40°)": (turn(world, 40.0), image),
        "Presque de profil (+75°)": (turn(world, -75.0), image),
        "Bras déjà levé au début": (np.roll(world, -45, axis=0), np.roll(image, -45, axis=0)),
        "Bras encore levé à la fin": (world[:-45], image[:-45]),
        "Le bras bouge de moins de 30°": (_still_arm(world), image),
        "Aucune personne détectée sur 67 % des images": (absent_world, absent_image),
    }
    for expected, (w, i) in cases.items():
        _, problems = quality_checks(w, i, FPS, len(w) / FPS)
        assert any(problem.startswith(expected) for problem in problems), (expected, problems)


def test_a_hidden_body_gives_the_low_visibility_rule_of_analyze(fake_video):
    points = fake_extract("video.mp4")
    world = points["world"].copy()
    world[:, INDEX["right_wrist"], 3] = 0.2  # poignet droit jamais visible
    _, problems = quality_checks(world, points["image"], FPS, SECONDS)
    assert any(problem.startswith("Corps mal visible") and "right_wrist" in problem for problem in problems)


# ------------------------------------------------------------------------------------------------- calibration et test


def _row(line: str) -> dict:
    return dict(zip(COLUMNS, line.split(";"), strict=True))


def test_a_calibration_video_shows_the_module_result(fake_video, tmp_path):
    check = check_video(_row(GOOD_ROWS[0]), tmp_path)
    assert check.problems == [] and check.duration_s == pytest.approx(SECONDS)
    assert check.counted == fake_repetitions(SECONDS) and check.errors == {}  # bras factice : répétitions correctes


def test_a_test_video_never_runs_the_arm_module(fake_video, tmp_path, monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("module du bras lancé sur une vidéo de test")

    monkeypatch.setattr(real_videos, "analyze_arm_abduction", forbidden)
    check = check_video(_row(GOOD_ROWS[2]), tmp_path)
    assert check.problems == [] and check.counted is None and check.errors is None


def test_an_unreadable_video_is_reported_without_stopping(tmp_path, monkeypatch):
    def unreadable(path):
        raise AnalysisFailed(FailureCode.UNSUPPORTED_FORMAT, "Vidéo illisible : aucune image n'a pu être lue.")

    monkeypatch.setattr(analysis, "read_video_info", unreadable)
    row = _row(GOOD_ROWS[0])
    (tmp_path / row["video"]).parent.mkdir(parents=True)
    (tmp_path / row["video"]).write_bytes(b"pas une video")
    check = check_video(row, tmp_path)
    assert check.problems == ["Vidéo illisible : aucune image n'a pu être lue."] and check.counted is None
    assert not check.missing


def test_a_missing_video_asks_to_prepare_it(tmp_path):
    pytest.importorskip("cv2")  # lecture réelle de la vidéo, comme analyze()
    online = check_video(_row(GOOD_ROWS[0]), tmp_path)
    assert online.missing and online.problems == ["Vidéo absente : lancer d'abord --prepare."]
    team = check_video(_row("bras/test/p2/equipe_1.mp4;p2;test;3;;équipe;;"), tmp_path)
    assert team.missing and team.problems == ["Vidéo absente : à copier dans videos_test/."]


def test_main_checks_every_video_and_hides_test_results(fake_video, tmp_path, capsys):
    truth = write_truth(tmp_path, GOOD_ROWS)
    assert main(["--ground-truth", str(truth), "--videos-dir", str(tmp_path)]) == 0
    out = capsys.readouterr().out
    assert "[3/3] bras/test/p2/pexels_1000003.mp4" in out
    assert "3/3 rép. · aucune erreur" in out  # calibration, vidéo correcte
    assert "3/3 rép. · LOW_ABDUCTION 0/3" in out  # calibration : le bras factice monte bien, rien à signaler
    test_row = next(line for line in out.splitlines() if "pexels_1000003.mp4" in line and "[3/3]" not in line)
    assert "caché (test)" in test_row and "rép." not in test_row  # vidéo de test : aucun résultat du module
    assert "3 vidéos : 3 exploitables, 0 à écarter." in out


def test_main_checks_only_the_named_videos(fake_video, tmp_path, capsys):
    truth = write_truth(tmp_path, GOOD_ROWS)
    args = ["--ground-truth", str(truth), "--videos-dir", str(tmp_path)]
    assert main([GOOD_ROWS[2].split(";")[0], *args]) == 0
    assert "1 vidéo : 1 exploitable, 0 à écarter." in capsys.readouterr().out
    assert main(["bras/test/p2/absente.mp4", *args]) == 2
    assert "Absentes de la vérité terrain : bras/test/p2/absente.mp4" in capsys.readouterr().err


def test_main_lists_missing_videos_apart(tmp_path, capsys):
    pytest.importorskip("cv2")
    truth = write_truth(tmp_path, GOOD_ROWS)
    assert main(["--ground-truth", str(truth), "--videos-dir", str(tmp_path)]) == 1
    out = capsys.readouterr().out
    rows = [line for line in out.splitlines() if line.lstrip().startswith("pexels_")]  # lignes du tableau
    assert len(rows) == 3 and all("absente" in row for row in rows)
    assert "Absentes :" in out and "À écarter" not in out
    assert "3 vidéos : 0 exploitable, 0 à écarter, 3 absentes." in out


def test_main_says_which_videos_to_set_aside(fake_video, tmp_path, capsys, monkeypatch):
    still = _still_arm(fake_extract("video.mp4")["world"])
    monkeypatch.setattr(analysis, "fake_extract", lambda path: {"world": still, "image": image_of(still), "fps": FPS})
    truth = write_truth(tmp_path, GOOD_ROWS[2:])
    assert main(["--ground-truth", str(truth), "--videos-dir", str(tmp_path)]) == 1
    out = capsys.readouterr().out
    assert "- pexels_1000003.mp4 : Le bras bouge de moins de 30°" in out and "1 à écarter" in out


# ------------------------------------------------------------------------------------------------- extraits


def write_video(path: Path, frames: int, fps: float = 10.0) -> None:
    """Petite vidéo dont chaque image a son propre niveau de gris (10, 18, 26…) : on retrouve laquelle a été copiée."""
    cv2 = pytest.importorskip("cv2")
    path.parent.mkdir(parents=True, exist_ok=True)
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), fps, (64, 48))
    for k in range(frames):
        writer.write(np.full((48, 64, 3), 10 + 8 * k, dtype=np.uint8))
    writer.release()


def read_grays(path: Path) -> list[int]:
    cv2 = pytest.importorskip("cv2")
    capture, grays = cv2.VideoCapture(str(path)), []
    while True:
        ok, frame = capture.read()
        if not ok:
            break
        grays.append(int(round(frame.mean())))
    capture.release()
    return grays


def test_cut_clip_keeps_the_frames_between_start_and_end(tmp_path):
    write_video(tmp_path / "source.mp4", frames=20)
    assert real_videos.cut_clip(tmp_path / "source.mp4", tmp_path / "a" / "clip.mp4", 0.5, 1.2) == 7
    source, clip = read_grays(tmp_path / "source.mp4"), read_grays(tmp_path / "a" / "clip.mp4")
    nearest = [min(range(len(source)), key=lambda k, g=g: abs(source[k] - g)) for g in clip]
    assert nearest == list(range(5, 12))  # images 5 à 11 : de 0,5 s (incluse) à 1,2 s (exclue), à 10 images/s
    assert real_videos.cut_clip(tmp_path / "source.mp4", tmp_path / "c" / "vide.mp4", 5.0, 6.0) == 0
    assert not (tmp_path / "c").exists()  # extrait hors de la vidéo : ni fichier ni dossier créés
    with pytest.raises(FileNotFoundError):
        real_videos.cut_clip(tmp_path / "absente.mp4", tmp_path / "b.mp4")


def test_prepare_cuts_only_the_missing_online_videos(tmp_path, capsys):
    write_video(tmp_path / "sources" / "pexels_1000001.mp4", frames=20)
    write_video(tmp_path / "sources" / "pexels_1000002.mp4", frames=30)
    rows = [GOOD_ROWS[0], GOOD_ROWS[1].replace("2.1-18.2", "1-2"), "bras/test/p2/equipe_1.mp4;p2;test;3;;équipe;;"]
    truth = write_truth(tmp_path, rows)
    args = ["--ground-truth", str(truth), "--videos-dir", str(tmp_path), "--prepare"]
    assert main(args) == 0
    assert "2 vidéos préparées" in capsys.readouterr().out  # la vidéo de l'équipe n'a rien à couper
    assert len(read_grays(tmp_path / "bras" / "calibration" / "p1" / "pexels_1000001.mp4")) == 20  # toute la vidéo
    assert len(read_grays(tmp_path / "bras" / "calibration" / "p1" / "pexels_1000002.mp4")) == 10  # de 1 à 2 s
    assert main(args) == 0 and "0 vidéo préparée" in capsys.readouterr().out  # déjà faites : rien à refaire


def test_prepare_reports_missing_sources_and_empty_clips_and_goes_on(tmp_path, capsys):
    write_video(tmp_path / "sources" / "pexels_1000002.mp4", frames=10)  # 1 s : rien entre 5 et 6 s
    write_video(tmp_path / "sources" / "pexels_1000003.mp4", frames=10)  # pexels_1000001 : jamais téléchargée
    rows = [GOOD_ROWS[0], GOOD_ROWS[1].replace("2.1-18.2", "5-6"), GOOD_ROWS[2].replace("0,5-12", "")]
    truth = write_truth(tmp_path, rows)
    assert main(["--ground-truth", str(truth), "--videos-dir", str(tmp_path), "--prepare"]) == 1
    out = capsys.readouterr().out
    assert "1 vidéo préparée\n- bras/test/p2/pexels_1000003.mp4" in out  # les problèmes n'arrêtent pas les autres
    assert "vidéo d'origine absente, à télécharger dans sources/pexels_1000001.mp4" in out
    assert "aucune image entre 5 et 6 s dans sources/pexels_1000002.mp4" in out
    assert not (tmp_path / "bras" / "calibration" / "p1" / "pexels_1000002.mp4").exists()


def test_video_paths_never_leave_the_videos_folder(tmp_path):
    assert real_videos.video_path(tmp_path, "bras/test/p2/a.mp4") == (tmp_path / "bras/test/p2/a.mp4").resolve()
    for video in ("../a.mp4", "bras/test/p2/../../../../a.mp4", str(tmp_path.parent / "a.mp4")):
        with pytest.raises(ValueError, match="hors du dossier des vidéos"):
            real_videos.video_path(tmp_path, video)
    row = {"video": "bras/test/p2/../../../../a.mp4", "group": "test", "source": f"{PAGE}a-1/", "clip": ""}
    with pytest.raises(ValueError, match="hors du dossier des vidéos"):  # ligne qui n'est pas passée par le contrôle
        real_videos.prepare_clips(pd.DataFrame([row]), tmp_path)
    with pytest.raises(ValueError, match="hors du dossier des vidéos"):
        check_video(row, tmp_path)


# ------------------------------------------------------------------------------------------------- REHAB26


@pytest.mark.skipif(not HAS_REHAB26, reason="jeu REHAB26 absent")
def test_rehab26_camera_side_is_found_from_the_skeleton():
    from ai.core.toolkit import clean, load_rehab26
    from ai.training.squat.counting import blocks
    from ai.training.squat.data_check import camera_view_angle, with_views

    sequences, reps = load_rehab26("arm_abduction", DATASETS, space="world")
    table = blocks(with_views(reps))  # 165 blocs : une personne, une orientation, une caméra
    truth = np.array([camera_view_angle(b.cam, b.view) for b in table.itertuples()])
    found = np.array([signed_view_angle(clean(sequences[b.seq][b.first : b.last + 1])) for b in table.itertuples()])
    side = (np.abs(truth) >= 20) & (np.abs(truth) <= 70)  # de biais : le côté de la caméra se voit
    assert side.sum() >= 40 and (np.sign(found[side]) == np.sign(truth[side])).mean() >= 0.95  # mesuré : 100 %
    assert np.median(np.abs(found - truth)[np.abs(truth) <= 60]) < 8  # mesuré : 5,7°
