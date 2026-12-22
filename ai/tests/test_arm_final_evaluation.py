"""Tests de l'évaluation finale du bras (ai/training/arm_abduction/final_evaluation.py, Sprint 4).

La vraie analyse tourne sur le squelette factice de M3.5 (AI_POSE=fake, bras parfait levé toutes les 3 s) et des
vidéos de 10 s à 30 images/s, sans vidéo ni MediaPipe ; vérité terrain fabriquée comme dans les tests de M3.9.
"""

from pathlib import Path

import pandas as pd
import pytest

from ai.core import analyze as analysis
from ai.core.analyze import POSE_ENV, VideoInfo, fake_repetitions
from ai.tests.test_real_videos import GOOD_ROWS, write_truth
from ai.training.arm_abduction import final_evaluation as fe
from ai.training.arm_abduction.real_videos import load_ground_truth

SECONDS, FPS = 10.0, 30.0
REPS = fake_repetitions(SECONDS)  # répétitions du squelette factice dans une vidéo de 10 s


@pytest.fixture
def fake_videos(monkeypatch):
    """Toute vidéo dure 10 s à 30 images/s et donne le squelette factice."""
    frames = round(SECONDS * FPS)
    monkeypatch.setattr(
        analysis, "read_video_info", lambda path: VideoInfo(fps=FPS, frame_count=frames, duration_s=frames / FPS)
    )
    monkeypatch.setenv(POSE_ENV, "fake")


@pytest.fixture
def truth_file(tmp_path) -> Path:
    """Vérité terrain de M3.9 : deux vidéos de calibration (correcte, LOW_ABDUCTION), une de test (BENT_ARM)."""
    return write_truth(tmp_path, GOOD_ROWS)


def test_only_the_test_videos_go_through_the_analysis_by_default(fake_videos, truth_file, tmp_path, monkeypatch):
    read, real = [], analysis.analyze

    def spy(path, exercise):
        read.append(Path(path).name)
        return real(path, exercise)

    monkeypatch.setattr(analysis, "analyze", spy)
    truth = load_ground_truth(truth_file)
    table = fe.evaluate_videos(truth, tmp_path)
    assert read == ["pexels_1000003.mp4"] and table["vidéo"].tolist() == read  # la seule vidéo de test
    fe.evaluate_videos(truth, tmp_path, group="calibration")
    assert read[1:] == ["pexels_1000001.mp4", "pexels_1000002.mp4"]


def test_each_video_is_compared_with_its_ground_truth(fake_videos, truth_file, tmp_path):
    table = fe.evaluate_videos(load_ground_truth(truth_file), tmp_path, group="calibration").set_index("vidéo")
    correct, low = table.loc["pexels_1000001.mp4"], table.loc["pexels_1000002.mp4"]
    assert correct["attendu"] == "CORRECT" and correct["bien typées"] == REPS  # bras parfait : aucune erreur, juste
    assert low["attendu"] == "LOW_ABDUCTION" and low["bien typées"] == 0  # l'erreur attendue n'est pas vue
    assert table["statut"].tolist() == ["done"] * 2 and table["comptées"].tolist() == [REPS] * 2
    assert table["attendues"].tolist() == [3, 3] and table["écart"].tolist() == [REPS - 3] * 2
    assert table["modèle"].tolist() == ["règles"] * 2  # sans serveur MLflow (conftest) : les règles
    assert table["autres types"].tolist() == ["—"] * 2
    assert table["vidéo (s)"].tolist() == pytest.approx([SECONDS] * 2)
    assert (table["analyse (s)"] > 0).all()


def test_other_announced_types_are_listed(fake_videos, truth_file, tmp_path, monkeypatch):
    real = analysis.analyze

    def bent_then_low(path, exercise):  # module qui annonce BENT_ARM sur la 1re répétition, LOW_ABDUCTION ensuite
        result = real(path, exercise)
        codes = ["BENT_ARM", "LOW_ABDUCTION", "LOW_ABDUCTION"]
        reps = [rep.model_copy(update={"errors": [code]}) for rep, code in zip(result.reps, codes, strict=True)]
        return result.model_copy(update={"reps": reps})

    monkeypatch.setattr(analysis, "analyze", bent_then_low)
    row = fe.evaluate_videos(load_ground_truth(truth_file), tmp_path).iloc[0]  # vidéo de test : BENT_ARM attendu
    assert row["bien typées"] == 1 and row["autres types"] == "LOW_ABDUCTION ×2"


def test_a_missing_video_is_a_failure_that_counts_nothing(truth_file, tmp_path, monkeypatch):
    monkeypatch.setenv(POSE_ENV, "fake")  # aucune vidéo dans tmp_path : le contrôle d'analyze() échoue
    row = fe.evaluate_videos(load_ground_truth(truth_file), tmp_path).iloc[0]
    assert row["statut"].startswith("échec (") and row["comptées"] == 0 and row["écart"] == -3
    assert row["bien typées"] == 0 and row["modèle"] == "règles"
    assert fe.main(["--ground-truth", str(truth_file), "--videos-dir", str(tmp_path)]) == 1  # code de sortie 1


def test_the_summary_gives_the_count_error_and_the_share_of_well_typed_repetitions():
    table = pd.DataFrame(
        {
            "vidéo": ["a.mp4", "b.mp4"],
            "personne": ["p2", "p3"],
            "statut": ["done", "done"],
            "attendues": [3, 5],
            "comptées": [3, 6],
            "écart": [0, 1],
            "bien typées": [2, 6],
            "modèle": ["arm-abduction-classifier@1"] * 2,
            "vidéo (s)": [15.0, 25.0],
            "analyse (s)": [20.0, 30.0],
        }
    )
    text = fe.summary(table)
    assert "2 vidéos, 2 personnes ; analyses réussies : 2 sur 2" in text
    assert "9 répétitions comptées pour 8 attendues ; écart moyen 0.5 par vidéo, au plus 1" in text
    assert "Type attendu : 7 répétitions sur 8 (88 %)" in text  # 2 + 5 : la répétition en trop ne compte pas
    assert "Modèle : arm-abduction-classifier@1" in text
    assert "Analyse : 25.0 s en moyenne pour 20.0 s de vidéo" in text
    assert fe.summary(table.iloc[0:0]) == "Aucune vidéo dans ce groupe."


def test_the_command_prints_the_table_then_the_summary(fake_videos, truth_file, tmp_path, capsys):
    common = ["--ground-truth", str(truth_file), "--videos-dir", str(tmp_path)]
    assert fe.main(common) == 0
    out = capsys.readouterr().out
    assert "Vidéos de test" in out and "pexels_1000003.mp4" in out and "pexels_1000001.mp4" not in out
    assert f"{REPS} répétitions comptées pour 3 attendues" in out
    assert fe.main([*common, "--group", "calibration"]) == 0
    out = capsys.readouterr().out
    assert "Vidéos de calibration" in out and "pexels_1000001.mp4" in out and "pexels_1000003.mp4" not in out
