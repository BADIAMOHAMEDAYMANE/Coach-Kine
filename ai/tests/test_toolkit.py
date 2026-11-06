"""Tests de la boîte à outils commune (ai/core/toolkit.py, contrat C8).

Deux familles : des données fabriquées dont on connaît le résultat (tournent partout), puis REHAB26
(ignorés si le jeu de données est absent ; KINE_DATASETS, par défaut ../datasets).
"""

import os
from pathlib import Path

import numpy as np
import pytest

from ai.core.toolkit import (
    REPETITION_COLUMNS,
    clean,
    joint_angle,
    load_rehab26,
    normalize,
    participant_split,
)
from coach_contracts.catalog import load_catalog
from coach_contracts.conventions import Exercise
from coach_contracts.keypoints import INDEX, NUM_LANDMARKS, validate_keypoints

REPO = Path(__file__).resolve().parents[2]
DATASETS = Path(os.environ.get("KINE_DATASETS", REPO.parent / "datasets"))
HAS_REHAB26 = (DATASETS / "rehab26" / "Segmentation.csv").exists()
needs_rehab26 = pytest.mark.skipif(not HAS_REHAB26, reason="jeu REHAB26 absent")


def sequence(frames=20, visibility=0.9):
    """Séquence fabriquée au format C8 : points aléatoires, visibilité fixe."""
    points = np.random.default_rng(0).random((frames, NUM_LANDMARKS, 4), dtype=np.float32)
    points[..., 3] = visibility
    return points


# ---------------------------------------------------------------- joint_angle
def test_joint_angle_right_angle_and_straight_leg():
    b = np.zeros(3)
    assert joint_angle(np.array([1.0, 0, 0]), b, np.array([0, 1.0, 0])) == pytest.approx(90)
    hip, knee, ankle = np.array([0, 1.0, 0]), np.array([0, 0.5, 0]), np.array([0, 0, 0])
    assert joint_angle(hip, knee, ankle) == pytest.approx(180)


def test_joint_angle_whole_sequence_and_missing_points():
    a = np.array([[1.0, 0, 0], [np.nan, 0, 0], [1.0, 1.0, 0]])
    b = np.zeros((3, 3))
    c = np.array([[0, 1.0, 0], [0, 1.0, 0], [0, 1.0, 0]])
    angles = joint_angle(a, b, c)
    assert angles[0] == pytest.approx(90) and np.isnan(angles[1]) and angles[2] == pytest.approx(45)
    assert np.isnan(joint_angle(np.zeros(3), np.zeros(3), np.ones(3)))  # segment de longueur nulle


# ---------------------------------------------------------------- clean
def test_clean_masks_low_visibility_points():
    points = sequence()
    points[4, INDEX["left_knee"], 3] = 0.3
    out = clean(points, max_gap=0, window=1)
    assert np.isnan(out[4, INDEX["left_knee"]]).all()
    assert not np.isnan(out[4, INDEX["right_knee"]]).any()


def test_clean_fills_short_gaps_only():
    points = sequence(frames=40)
    knee = INDEX["left_knee"]
    points[:, knee, 0] = np.arange(40, dtype=np.float32)  # x augmente d'une unité par image
    points[10:13, knee] = np.nan  # trou de 3 images : comblé
    points[20:32, knee] = np.nan  # trou de 12 images : reste NaN
    out = clean(points, max_gap=5, window=1)
    assert out[10:13, knee, 0] == pytest.approx([10, 11, 12])
    assert np.isnan(out[20:32, knee]).all()


def test_clean_smooths_and_keeps_contract():
    points = sequence(frames=30)
    points[7] = np.nan  # image sans personne
    out = clean(points, max_gap=0, window=5)
    validate_keypoints(out)
    assert out.dtype == np.float32 and np.isnan(out[7]).all()
    assert np.nanstd(out[..., :3]) < np.nanstd(points[..., :3])  # le lissage réduit les variations


# ---------------------------------------------------------------- normalize
def test_normalize_centers_hips_and_scales_torso():
    points = sequence()
    # hanches : milieu (2, 2, 3) ; épaules : 0,5 au-dessus, donc tronc de 0,5
    points[:, [INDEX["left_hip"], INDEX["right_hip"]], :3] = [[1.0, 2.0, 3.0], [3.0, 2.0, 3.0]]
    points[:, [INDEX["left_shoulder"], INDEX["right_shoulder"]], :3] = [[1.0, 2.5, 3.0], [3.0, 2.5, 3.0]]
    out = normalize(points)
    hips = out[:, [INDEX["left_hip"], INDEX["right_hip"]], :3].mean(axis=1)
    assert hips == pytest.approx(np.zeros_like(hips), abs=1e-6)
    shoulders = out[:, [INDEX["left_shoulder"], INDEX["right_shoulder"]], :3].mean(axis=1)
    assert np.linalg.norm(shoulders, axis=1) == pytest.approx(np.ones(len(out)))  # tronc de longueur 1
    assert out[..., 3] == pytest.approx(points[..., 3])  # visibilité inchangée


def test_normalize_without_torso_fails():
    with pytest.raises(ValueError):
        normalize(np.full((5, NUM_LANDMARKS, 4), np.nan, dtype=np.float32))


# ---------------------------------------------------------------- participant_split
def test_participant_split_never_mixes_people():
    groups = np.repeat(["A", "B", "C", "D", "E"], 6)
    folds = participant_split(groups)
    assert len(folds) == 5
    tested = []
    for train, test in folds:
        assert not set(groups[train]) & set(groups[test])
        tested += list(np.unique(groups[test]))
    assert sorted(tested) == ["A", "B", "C", "D", "E"]  # chaque personne en test une seule fois


def test_participant_split_limits_folds_and_needs_two_people():
    assert len(participant_split(np.array(["A", "A", "B", "B"]), n_splits=5)) == 2
    with pytest.raises(ValueError):
        participant_split(np.array(["A", "A", "A"]))


# ---------------------------------------------------------------- load_rehab26 (vraies données)
@pytest.fixture(scope="module")
def squat():
    return load_rehab26("squat", DATASETS)


@needs_rehab26
def test_load_rehab26_squat_follows_contract(squat):
    sequences, reps = squat
    assert len(sequences) == 15  # 5 personnes x 3 caméras
    for points in sequences:
        validate_keypoints(points)  # float32, NaN et jamais 0
    assert list(reps.columns) == REPETITION_COLUMNS
    assert len(reps) == 554 * 3 and reps["person"].nunique() == 5
    assert set(reps["label"]) == {"correct", "incorrect"}


@needs_rehab26
def test_load_rehab26_squat_repetitions_are_consistent(squat):
    sequences, reps = squat
    catalog = load_catalog(REPO / "data" / "catalogs" / "squat.csv")
    lengths = reps["seq"].map(lambda s: len(sequences[s]))
    assert (reps["start"] < reps["end"]).all() and (reps["end"] < lengths).all()
    incorrect = reps["label"] == "incorrect"
    assert reps.loc[incorrect, "errors"].map(len).gt(0).all()
    assert reps.loc[~incorrect, "errors"].map(len).eq(0).all()
    assert {code for codes in reps["errors"] for code in codes} <= catalog.keys()


@needs_rehab26
def test_load_rehab26_arm_and_image_space():
    sequences, reps = load_rehab26(Exercise.ARM_ABDUCTION, DATASETS, space="image")
    assert len(sequences) == 15 and len(reps) > 0
    validate_keypoints(sequences[0], space="image")
    catalog = load_catalog(REPO / "data" / "catalogs" / "arm_abduction.csv")
    assert {code for codes in reps["errors"] for code in codes} <= catalog.keys()
    with pytest.raises(ValueError):
        load_rehab26("squat", DATASETS, space="pixels")
