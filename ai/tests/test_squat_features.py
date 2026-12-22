"""Tests des variables du squat (ai/exercises/squat.py, M2.7), de leur table sur REHAB26 et de l'interface du module."""

import inspect
import os
from pathlib import Path

import numpy as np
import pytest

from ai.exercises.squat import (
    FEATURES,
    REP_STATS,
    REQUIRED_POINTS,
    analyze_squat,
    repetition_features,
    squat_features,
)
from coach_contracts.keypoints import INDEX, NUM_LANDMARKS

REPO = Path(__file__).resolve().parents[2]
DATASETS = Path(os.environ.get("KINE_DATASETS", REPO.parent / "datasets"))
HAS_REHAB26 = (DATASETS / "rehab26" / "Segmentation.csv").exists()

# Squelette debout, espace « world » (mètres, y vers le bas), face à la caméra : l'avant est −z
STANDING = {
    "shoulder": (0.18, -0.5, 0.0),
    "hip": (0.1, 0.0, 0.0),
    "knee": (0.1, 0.45, 0.0),
    "ankle": (0.1, 0.9, 0.0),
    "heel": (0.1, 0.95, 0.03),
    "foot_index": (0.1, 0.95, -0.12),
}


def skeleton(frames: int = 10, **changes) -> np.ndarray:
    """Séquence immobile ; `changes` remplace une articulation des deux côtés : {nom: (x_gauche, y, z)}."""
    points = np.full((frames, NUM_LANDMARKS, 4), np.nan, dtype=np.float32)
    for joint, (x, y, z) in {**STANDING, **changes}.items():
        points[:, INDEX[f"left_{joint}"], :3] = (x, y, z)
        points[:, INDEX[f"right_{joint}"], :3] = (-x, y, z)
    points[..., 3] = 0.9
    return points


def rotate(points: np.ndarray, degrees: float) -> np.ndarray:
    """Tourne tout le squelette autour de l'axe vertical (la personne se tourne face à la caméra)."""
    a = np.radians(degrees)
    rotation = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])
    out = points.copy()
    out[..., :3] = points[..., :3] @ rotation.T
    return out


def test_standing_reference_values():
    f = squat_features(skeleton()).iloc[0]
    assert f["knee_angle"] == pytest.approx(180, abs=0.1)
    assert f["knee_ankle_ratio"] == pytest.approx(1)
    assert f["trunk_side_tilt"] == pytest.approx(0, abs=0.1) and f["shoulder_tilt"] == pytest.approx(0, abs=0.1)
    assert f["heel_lift"] == pytest.approx(0, abs=1e-6)
    assert f["knee_forward"] < 0  # debout, le genou est en arrière de la pointe du pied


def test_each_error_moves_its_variable():
    standing = squat_features(skeleton()).iloc[0]
    assert squat_features(skeleton(knee=(0.05, 0.45, 0.0))).iloc[0]["knee_ankle_ratio"] == pytest.approx(0.5)
    assert squat_features(skeleton(heel=(0.1, 0.90, 0.03))).iloc[0]["heel_lift"] > standing["heel_lift"] + 0.05
    assert squat_features(skeleton(knee=(0.1, 0.45, -0.3))).iloc[0]["knee_forward"] > 0  # genou devant le pied
    tilt = np.radians(20)  # épaules décalées sur le côté : tronc penché de 20°
    leaned = skeleton(shoulder=(0.18 + 0.5 * np.sin(tilt), -0.5 * np.cos(tilt), 0.0))
    leaned[:, INDEX["right_shoulder"], 0] = -0.18 + 0.5 * np.sin(tilt)
    assert abs(squat_features(leaned).iloc[0]["trunk_side_tilt"]) == pytest.approx(20, abs=0.5)


@pytest.mark.parametrize("degrees", [30, 45, 90])
def test_features_do_not_depend_on_camera_position(degrees):
    pose = skeleton(knee=(0.06, 0.4, -0.2), heel=(0.1, 0.92, 0.03))
    before = squat_features(pose).iloc[0]
    after = squat_features(rotate(pose, degrees)).iloc[0]
    assert after[FEATURES].to_numpy(float) == pytest.approx(before[FEATURES].to_numpy(float), abs=1e-4)


def test_repetition_features_measure_change_from_start():
    pose = skeleton(frames=30)
    bend = np.r_[np.zeros(10), np.linspace(0, 0.3, 10), np.linspace(0.3, 0, 10)]
    for side, x in (("left", 0.1), ("right", -0.1)):
        pose[:, INDEX[f"{side}_knee"], 2] = -bend  # le genou avance : l'angle se ferme
        pose[:, INDEX[f"{side}_knee"], 0] = x
    summary = repetition_features(squat_features(pose), 0, 29)
    assert len(summary) == len(FEATURES) * len(REP_STATS)
    assert summary["knee_angle_delta"] < -30 and summary["knee_angle_maxdev"] > 30
    assert summary["knee_angle_bottom"] == pytest.approx(summary["knee_angle_min"])


@pytest.mark.skipif(not HAS_REHAB26, reason="jeu REHAB26 absent")
def test_rehab26_feature_table_separates_the_clear_errors():
    from sklearn.metrics import roc_auc_score

    from ai.training.squat.dataset import feature_table

    table = feature_table(DATASETS)
    assert len(table) == 554 * 3

    def auc(error, column):
        rows = table[table["type"].isin(["CORRECT", error])].dropna(subset=[column])
        score = roc_auc_score(rows["type"] == error, rows[column])
        return max(score, 1 - score)

    assert auc("SHALLOW_SQUAT", "hip_angle_bottom") > 0.9
    assert auc("KNEES_FORWARD", "knee_forward_bottom") > 0.9
    assert auc("LIFTED_HEELS", "heel_lift_max") > 0.85


def test_required_points_are_the_points_used_by_the_features():
    # Les variables n'utilisent que les articulations de STANDING : REQUIRED_POINTS doit être exactement celles-là
    assert set(REQUIRED_POINTS) <= set(INDEX) and len(set(REQUIRED_POINTS)) == len(REQUIRED_POINTS)
    assert set(REQUIRED_POINTS) == {f"{side}_{joint}" for joint in STANDING for side in ("left", "right")}


def test_module_signature_matches_analyze():
    params = inspect.signature(analyze_squat).parameters
    assert list(params) == ["world", "image", "fps", "model"]
    assert params["model"].default is None
