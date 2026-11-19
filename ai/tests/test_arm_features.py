"""Tests des variables du bras (ai/exercises/arm_abduction.py, M3.7) et de leur table sur REHAB26."""

import os
from pathlib import Path

import numpy as np
import pytest

from ai.core import analyze as analysis
from ai.core.analyze import VideoInfo, fake_arm_angle, fake_extract, fake_repetitions
from ai.exercises.arm_abduction import (
    FEATURES,
    REP_STATS,
    REQUIRED_POINTS,
    arm_features,
    body_frame,
    repetition_features,
)
from coach_contracts.keypoints import INDEX, NUM_LANDMARKS

REPO = Path(__file__).resolve().parents[2]
DATASETS = Path(os.environ.get("KINE_DATASETS", REPO.parent / "datasets"))
HAS_REHAB26 = (DATASETS / "rehab26" / "Segmentation.csv").exists()

# Personne debout face à la caméra, espace « world » (mètres ; x vers la gauche de la personne, y vers le bas,
# z négatif = vers la caméra, donc vers l'avant de la personne). Seuls les points du bras sont renseignés.
BODY = {
    "nose": (0.0, -0.62, -0.10), "left_shoulder": (0.18, -0.48, 0.0), "right_shoulder": (-0.18, -0.48, 0.0),
    "left_hip": (0.10, 0.0, 0.0), "right_hip": (-0.10, 0.0, 0.0),
}
LATERAL, UP, FORWARD = np.array([1.0, 0.0, 0.0]), np.array([0.0, -1.0, 0.0]), np.array([0.0, 0.0, -1.0])
IMAGE_FEATURES = ["ear_shoulder_gap", "shoulder_tilt"]  # variables mesurées dans l'image (points « image »)
EARS_CENTER, EAR_HALF_GAP = np.array([0.0, -0.63, -0.02]), 0.075
UPPER_ARM, FOREARM = 0.28, 0.25


def pose(abduction=10.0, forward=0.0, elbow=180.0, shoulder_raise=0.0, head_tilt=0.0) -> np.ndarray:
    """Une image (1, 33, 4) : bras droit écarté du tronc de `abduction` degrés et dévié de `forward` degrés vers
    l'avant, coude à `elbow` degrés ; épaule droite remontée de `shoulder_raise` m ; tête penchée de `head_tilt`
    degrés vers la droite. Les points hors REQUIRED_POINTS restent NaN."""
    joints = {name: np.array(xyz) for name, xyz in BODY.items()}
    joints["right_shoulder"] = joints["right_shoulder"] + shoulder_raise * UP
    tilt = np.radians(head_tilt)
    ear_line = EAR_HALF_GAP * (np.cos(tilt) * LATERAL + np.sin(tilt) * UP)  # tête vers la droite : oreille gauche haute
    joints["left_ear"], joints["right_ear"] = EARS_CENTER + ear_line, EARS_CENTER - ear_line
    a, f, bend = np.radians(abduction), np.radians(forward), np.radians(180.0 - elbow)
    upper = np.cos(a) * -UP + np.sin(a) * (np.cos(f) * -LATERAL + np.sin(f) * FORWARD)
    normal = FORWARD - (FORWARD @ upper) * upper  # le coude se plie vers l'avant
    normal /= np.linalg.norm(normal)
    joints["right_elbow"] = joints["right_shoulder"] + UPPER_ARM * upper
    joints["right_wrist"] = joints["right_elbow"] + FOREARM * (np.cos(bend) * upper + np.sin(bend) * normal)
    points = np.full((1, NUM_LANDMARKS, 4), np.nan, dtype=np.float32)
    for name, xyz in joints.items():
        points[0, INDEX[name]] = (*xyz, 0.9)
    return points


def image_of(world: np.ndarray) -> np.ndarray:
    """Points « image » de la même personne (x, y normalisés, y vers le bas), comme le squelette factice de M3.5."""
    image = world.copy()
    image[..., 0] = 0.5 + 0.45 * world[..., 0]
    image[..., 1] = 0.52 + 0.48 * world[..., 1]
    return image


def features_of(world: np.ndarray):
    return arm_features(world, image_of(world))


def turn(points: np.ndarray, degrees: float, scale: float = 1.0) -> np.ndarray:
    """Même squelette vu d'une caméra tournée de `degrees` autour de la verticale, personne `scale` fois plus grande."""
    a = np.radians(degrees)
    rotation = np.array([[np.cos(a), 0.0, np.sin(a)], [0.0, 1.0, 0.0], [-np.sin(a), 0.0, np.cos(a)]])
    out = points.copy()
    out[..., :3] = scale * points[..., :3] @ rotation.T
    return out


def first(features, name: str) -> float:
    return float(features[name].iloc[0])


@pytest.mark.parametrize("angle", [0.0, 30.0, 90.0, 150.0, 175.0])
def test_arm_trunk_angle_follows_the_arm_raised_on_the_side(angle):
    features = features_of(pose(abduction=angle))
    assert first(features, "arm_trunk_angle") == pytest.approx(angle, abs=0.1)
    assert first(features, "elbow_angle") == pytest.approx(180.0, abs=0.1)
    assert first(features, "arm_forward") == pytest.approx(0.0, abs=0.1)
    assert first(features, "ear_shoulder_gap") == pytest.approx(0.15 / 0.48)  # oreille 15 cm au-dessus, tronc 48 cm
    assert first(features, "head_tilt") == pytest.approx(0.0, abs=0.1)
    assert first(features, "shoulder_tilt") == pytest.approx(0.0)
    assert first(features, "head_offset") == pytest.approx(0.0)


def test_the_module_lists_every_variable_it_computes():
    assert list(features_of(pose()).columns) == FEATURES  # FEATURES sert au résumé des répétitions et au modèle


def test_each_error_moves_its_own_variable():
    assert first(features_of(pose(abduction=90.0, elbow=120.0)), "elbow_angle") == pytest.approx(120.0, abs=0.1)
    assert first(features_of(pose(abduction=90.0, elbow=120.0)), "arm_trunk_angle") == pytest.approx(90.0, abs=0.1)
    assert first(features_of(pose(abduction=90.0, forward=40.0)), "arm_forward") == pytest.approx(40.0, abs=0.1)
    assert first(features_of(pose(abduction=90.0, forward=-20.0)), "arm_forward") == pytest.approx(-20.0, abs=0.1)
    assert first(features_of(pose(abduction=90.0, forward=40.0)), "arm_trunk_angle") == pytest.approx(90.0, abs=0.1)
    # Épaule droite remontée de 5 cm : l'oreille n'est plus que 10 cm au-dessus, le tronc mesure 0,505 m
    assert first(features_of(pose(shoulder_raise=0.05)), "ear_shoulder_gap") == pytest.approx(0.10 / 0.505)
    # … et l'épaule droite dépasse la gauche de 5 cm : inclinaison des épaules, en troncs ; la tête n'a pas bougé
    assert first(features_of(pose(shoulder_raise=0.05)), "shoulder_tilt") == pytest.approx(0.05 / 0.505)
    assert first(features_of(pose(shoulder_raise=0.05)), "head_offset") == pytest.approx(0.0)
    # Tête décalée de 3,6 cm vers la droite (un dixième de la largeur des épaules) ; les épaules n'ont pas bougé
    shifted = pose()
    shifted[:, INDEX["nose"], 0] -= 0.036
    assert first(features_of(shifted), "head_offset") == pytest.approx(0.1)
    assert first(features_of(shifted), "shoulder_tilt") == pytest.approx(0.0)
    assert first(features_of(pose(head_tilt=15.0)), "head_tilt") == pytest.approx(15.0, abs=0.1)
    assert first(features_of(pose(head_tilt=-15.0)), "head_tilt") == pytest.approx(-15.0, abs=0.1)
    # La tête penchée vers la droite rapproche aussi l'oreille droite de l'épaule : les deux erreurs se recoupent
    lower_ear = (0.15 - EAR_HALF_GAP * np.sin(np.radians(15.0))) / 0.48
    assert first(features_of(pose(head_tilt=15.0)), "ear_shoulder_gap") == pytest.approx(lower_ear)


@pytest.mark.parametrize("view", [0.0, 45.0, 90.0, 180.0])
def test_variables_do_not_depend_on_the_camera_or_the_size_of_the_person(view):
    points = pose(abduction=120.0, forward=25.0, elbow=160.0, shoulder_raise=0.03, head_tilt=8.0)
    expected = features_of(points).iloc[0].to_numpy()
    np.testing.assert_allclose(features_of(turn(points, view, scale=1.3)).iloc[0].to_numpy(), expected, atol=1e-3)


def test_variables_follow_the_trunk_when_it_leans_to_the_side():
    points = pose(abduction=100.0, forward=40.0, elbow=150.0, head_tilt=10.0)
    expected = features_of(points).drop(columns=IMAGE_FEATURES).iloc[0].to_numpy()
    a = np.radians(15.0)  # le haut du corps penche de 15° sur le côté, autour du milieu des hanches ; hanches fixes
    rotation = np.array([[np.cos(a), -np.sin(a), 0.0], [np.sin(a), np.cos(a), 0.0], [0.0, 0.0, 1.0]])
    leaning = points.copy()
    upper_body = [INDEX[name] for name in REQUIRED_POINTS if not name.endswith("_hip")]
    leaning[:, upper_body, :3] = points[:, upper_body, :3] @ rotation.T
    actual = features_of(leaning).drop(columns=IMAGE_FEATURES).iloc[0].to_numpy()  # mesurées dans l'image
    np.testing.assert_allclose(actual, expected, atol=1e-3)


def test_forward_axis_stays_on_the_side_of_the_nose_in_a_mirrored_video():
    points = pose(abduction=90.0, forward=30.0)
    mirrored = points.copy()
    mirrored[..., 0] *= -1  # gauche et droite inversées : le produit vectoriel pointe vers l'arrière
    for skeleton in (points, mirrored):
        _, _, forward = body_frame(skeleton)
        assert (skeleton[0, INDEX["nose"], :3] - skeleton[0, INDEX["left_ear"], :3]) @ forward[0] > 0
    assert first(features_of(mirrored), "arm_forward") == pytest.approx(30.0, abs=0.1)


def test_fake_skeleton_of_m35_is_measured_back(monkeypatch):
    # Le squelette factice (M3.5) lève le bras droit de 10° à 160° : arm_features() doit retrouver cet angle
    fps, frames = 30.0, 300
    monkeypatch.setattr(analysis, "read_video_info", lambda path: VideoInfo(fps=fps, frame_count=frames,
                                                                             duration_s=frames / fps))
    points = fake_extract("video.mp4")
    features = arm_features(points["world"], points["image"])
    expected = fake_arm_angle(np.arange(frames) / fps, fake_repetitions(frames / fps))
    np.testing.assert_allclose(features["arm_trunk_angle"], expected, atol=0.1)
    assert features["elbow_angle"].min() > 179.9 and features["arm_forward"].abs().max() < 0.1
    assert features["ear_shoulder_gap"].max() - features["ear_shoulder_gap"].min() < 1e-6
    assert features["head_tilt"].abs().max() < 0.1


def test_frame_without_person_gives_a_row_of_nan():
    empty = np.full((1, NUM_LANDMARKS, 4), np.nan, dtype=np.float32)
    features = features_of(np.concatenate([pose(abduction=60.0), empty, pose(abduction=80.0)]))
    assert len(features) == 3 and features.iloc[1].isna().all()
    assert features["arm_trunk_angle"].iloc[[0, 2]].tolist() == pytest.approx([60.0, 80.0], abs=0.1)


def test_missing_image_points_only_hide_the_image_variable():
    world = pose(abduction=90.0)
    features = arm_features(world, np.full_like(world, np.nan))
    assert features[IMAGE_FEATURES].isna().to_numpy().all()
    assert features.drop(columns=IMAGE_FEATURES).notna().to_numpy().all()


def test_required_points_are_the_points_read_by_the_variables():
    points = pose(abduction=90.0, forward=20.0, elbow=150.0, head_tilt=5.0)
    assert {name for name, i in INDEX.items() if np.isfinite(points[0, i, 0])} == set(REQUIRED_POINTS)
    assert features_of(points).notna().to_numpy().all()
    for name in REQUIRED_POINTS:  # le nez oriente l'axe avant et donne le décalage de la tête
        missing = points.copy()
        missing[:, INDEX[name]] = np.nan
        assert features_of(missing).isna().to_numpy().any(), name


def test_repetition_summary_is_read_at_the_top_of_the_movement():
    angles = np.r_[np.full(5, 10.0), np.linspace(10.0, 150.0, 20), np.linspace(150.0, 30.0, 20)]  # finit à 30°
    elbows = np.where(angles > 120.0, 150.0, 180.0)  # coude plié en haut du mouvement
    features = features_of(np.concatenate([pose(abduction=a, elbow=e) for a, e in zip(angles, elbows, strict=True)]))
    summary = repetition_features(features, 0, len(angles) - 1)
    assert set(summary) == {f"{name}_{stat}" for name in FEATURES for stat in REP_STATS}
    assert summary["arm_trunk_angle_peak"] == pytest.approx(150.0, abs=0.1)
    assert summary["arm_trunk_angle_max"] == pytest.approx(150.0, abs=0.1)
    assert summary["arm_trunk_angle_delta"] == pytest.approx(140.0, abs=0.1)
    assert summary["elbow_angle_peak"] == pytest.approx(150.0, abs=0.1)
    assert summary["elbow_angle_min"] == pytest.approx(150.0, abs=0.1)
    assert summary["elbow_angle_maxdev"] == pytest.approx(30.0, abs=0.1)
    nothing = repetition_features(features.iloc[:0], 0, 0)  # répétition vide : NaN, pas d'exception
    assert all(np.isnan(value) for value in nothing.values())


@pytest.mark.skipif(not HAS_REHAB26, reason="jeu REHAB26 absent")
def test_rehab26_each_error_is_seen_by_its_key_variable():
    from ai.training.arm_abduction.dataset import KEY_VARIABLES, feature_table
    from ai.training.squat.dataset import separation

    table = feature_table(DATASETS)
    assert len(table) == 556 * 3 and (table["view_angle_signed"].abs() == table["view_angle"]).all()
    assert list(KEY_VARIABLES) == ["LOW_ABDUCTION", "ARM_FORWARD", "BENT_ARM", "ELEVATED_SHOULDER", "HEAD_TO_SIDE"]
    filmable = table[table["view_kind"] != "profil"]  # de face ou de biais : les vues où le bras reste visible
    minimum = {"LOW_ABDUCTION": 0.95, "ARM_FORWARD": 0.75, "BENT_ARM": 0.85, "ELEVATED_SHOULDER": 0.8,
               "HEAD_TO_SIDE": 0.85}
    for error, column in KEY_VARIABLES.items():
        assert separation(filmable, error, column) > minimum[error], error
