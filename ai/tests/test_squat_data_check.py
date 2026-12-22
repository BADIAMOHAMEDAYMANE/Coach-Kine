"""Tests du contrôle des données du squat (ai/training/squat/data_check.py, M2.6)."""

import os
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from ai.training.squat.data_check import (
    annotation_shift,
    camera_view_angle,
    inventory,
    repetition_checks,
    run,
    view_kind,
)
from coach_contracts.keypoints import INDEX, NUM_LANDMARKS

REPO = Path(__file__).resolve().parents[2]
DATASETS = Path(os.environ.get("KINE_DATASETS", REPO.parent / "datasets"))
HAS_REHAB26 = (DATASETS / "rehab26" / "Segmentation.csv").exists()


def squatting_sequence(frames: int, dips: list[int], width: int = 30) -> np.ndarray:
    """Séquence fabriquée : jambes tendues, avec un creux de l'angle du genou centré sur chaque image de `dips`."""
    points = np.full((frames, NUM_LANDMARKS, 4), 0.5, dtype=np.float32)
    points[..., 3] = 0.9
    bend = np.zeros(frames)
    for center in dips:
        t = np.arange(frames) - center
        bend += np.where(np.abs(t) < width // 2, np.cos(np.pi * t / width) ** 2, 0)
    for side, x in (("left", -0.1), ("right", 0.1)):
        points[:, INDEX[f"{side}_hip"], :3] = (x, 1.0, 0.0)
        points[:, INDEX[f"{side}_ankle"], :3] = (x, 0.0, 0.0)
        points[:, INDEX[f"{side}_knee"], 0] = x
        points[:, INDEX[f"{side}_knee"], 1] = 0.5
        points[:, INDEX[f"{side}_knee"], 2] = 0.4 * bend  # le genou avance : l'angle se ferme
    return points


def test_camera_view_angle_and_kind():
    assert camera_view_angle(1, 0) == 0 and camera_view_angle(3, 0) == 90 and camera_view_angle(2, 45) == 0
    assert view_kind(-10) == "face" and view_kind(45) == "oblique" and view_kind(80) == "profil"


def test_inventory_counts_each_repetition_once():
    reps = pd.DataFrame(
        {
            "cam": [1, 2, 1, 2],
            "person": ["A", "A", "B", "B"],
            "rep": [1, 1, 1, 1],
            "errors": [[], [], ["SHALLOW_SQUAT"], ["SHALLOW_SQUAT"]],
        }
    )
    table = inventory(reps)
    assert table.loc["CORRECT", "total"] == 1 and table.loc["SHALLOW_SQUAT", "total"] == 1


def test_repetition_checks_detect_a_clear_dip():
    points = squatting_sequence(200, dips=[50])
    reps = pd.DataFrame(
        {
            "seq": [0, 0],
            "person": ["A", "A"],
            "cam": [1, 1],
            "view": [0, 0],
            "rep": [1, 2],
            "start": [30, 120],
            "end": [70, 160],
            "label": ["correct", "correct"],
            "errors": [[], []],
        }
    )
    checks = repetition_checks([points], reps)
    assert checks.loc[0, "clear_dip"] and checks.loc[0, "dip"] > 30
    assert not checks.loc[1, "clear_dip"]  # aucun mouvement dans la deuxième fenêtre
    assert checks.loc[0, "duration_s"] == pytest.approx(41 / 30)


def test_annotation_shift_finds_a_known_offset():
    dips = [60, 160, 260, 360]
    points = squatting_sequence(450, dips=dips)
    late = 12  # annotations en retard de 12 images sur le vrai mouvement
    reps = pd.DataFrame(
        {
            "seq": 0,
            "person": "A",
            "cam": 1,
            "start": [d - 15 + late for d in dips],
            "end": [d + 15 + late for d in dips],
        }
    )
    assert abs(annotation_shift([points], reps).loc[0, "best_shift_frames"] + late) <= 1


@pytest.mark.skipif(not HAS_REHAB26, reason="jeu REHAB26 absent")
def test_rehab26_squat_annotations_are_usable():
    results = run(DATASETS)
    reps = results["repetitions"]
    assert len(reps) == 554 * 3
    assert results["shift"]["best_shift_frames"].abs().max() <= 15  # annotations alignées (moins de 0,5 s)
    assert reps["clear_dip"].mean() > 0.95
