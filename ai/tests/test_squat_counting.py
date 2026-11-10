"""Tests du comptage et de la baseline par règles du squat (ai/exercises/squat.py, M2.8), jusqu'au résultat C4."""

import numpy as np
import pandas as pd
import pytest

from ai.core import analyze as analysis
from ai.core.analyze import VideoInfo, analyze
from ai.exercises.squat import (
    DEPTH_HIGH,
    DEPTH_LOW,
    FEATURES,
    LATERAL_CODES,
    REQUIRED_POINTS,
    RULES,
    analyze_squat,
    count_repetitions,
    depth_signal,
    estimated_view_angle,
    repetition_features,
    rule_errors,
)
from ai.tests.test_squat_features import DATASETS, HAS_REHAB26, REPO, rotate, skeleton
from coach_contracts.analysis import AnalysisResult
from coach_contracts.catalog import load_catalog
from coach_contracts.conventions import Exercise, RepLabel, Status
from coach_contracts.keypoints import INDEX

FPS = 30.0


def bumps(frames: int, centers: list[int], width: int = 60, height: float = 1.0) -> np.ndarray:
    """Profondeur fabriquée : 0 debout, une bosse en cos² de `width` images centrée sur chaque image de `centers`."""
    depth = np.zeros(frames)
    for center in centers:
        t = np.arange(frames) - center
        depth += np.where(np.abs(t) < width // 2, height * np.cos(np.pi * t / width) ** 2, 0)
    return depth


def squat_video(centers: list[int], frames: int = 300) -> tuple[np.ndarray, np.ndarray]:
    """Points « world » et « image » d'une personne debout dont les hanches descendent à chaque squat."""
    world = skeleton(frames)
    image = world.copy()
    image[..., :2] = 0.5 + 0.4 * image[..., :2]  # coordonnées normalisées de l'image (y vers le bas)
    drop = 0.15 * bumps(frames, centers)
    for side in ("left", "right"):
        image[:, INDEX[f"{side}_hip"], 1] += drop
    return world, image


def test_each_squat_is_counted_once():
    reps = count_repetitions(bumps(300, [50, 130, 210]), FPS)
    assert len(reps) == 3
    assert all(a < b for a, b in reps) and all(reps[k][1] < reps[k + 1][0] for k in range(2))


def test_noise_between_the_two_thresholds_does_not_add_repetitions():
    depth = bumps(300, [60])
    depth[150:] = (DEPTH_LOW + DEPTH_HIGH) / 2 + 0.05 * np.sin(np.arange(150))  # hésitation à mi-hauteur
    assert len(count_repetitions(depth, FPS)) == 1


def test_too_short_movement_is_ignored_and_nothing_gives_nothing():
    assert count_repetitions(bumps(300, [100], width=20), FPS) == []  # 0,7 s : pas un squat
    assert count_repetitions(np.zeros(100), FPS) == []
    assert count_repetitions(np.full(100, np.nan), FPS) == []


def test_depth_uses_the_hips_and_ignores_a_person_standing_still():
    features = pd.DataFrame({"knee_angle": np.full(200, 170.0), "hip_y_image": 0.5 + 0.1 * bumps(200, [100])})
    depth = depth_signal(features)
    assert np.nanmax(depth) > 0.9 and np.nanmin(depth) < 0.1
    still = pd.DataFrame({"knee_angle": np.full(200, 170.0), "hip_y_image": np.full(200, 0.5)})
    assert np.isnan(depth_signal(still)).all()


def test_knee_angle_is_used_when_image_points_are_missing():
    features = pd.DataFrame({"knee_angle": 170.0 - 80 * bumps(200, [100])})
    assert len(count_repetitions(depth_signal(features), FPS)) == 1


def test_rules_follow_the_catalog_and_skip_lateral_errors_in_profile():
    catalog = list(load_catalog(REPO / "data" / "catalogs" / "squat.csv"))
    assert list(RULES) == catalog
    every_error = {column: (threshold + 1 if direction == ">" else threshold - 1)
                   for column, direction, threshold in RULES.values()}
    assert rule_errors(every_error) == catalog
    assert rule_errors(every_error, profile=True) == [c for c in catalog if c not in LATERAL_CODES]
    assert rule_errors({column: np.nan for column in every_error}) == []


def test_reference_posture_can_be_taken_at_the_end_of_a_repetition():
    # Vidéo lancée pendant la descente : la répétition commence au fond du squat, la personne finit debout
    features = pd.DataFrame(0.0, index=range(40), columns=FEATURES)
    features["knee_angle"] = features["hip_angle"] = 170.0 - 60 * bumps(40, [0], width=30)
    from_start = repetition_features(features, 0, 39)["hip_angle_delta"]
    from_end = repetition_features(features, 0, 39, baseline_at_end=True)["hip_angle_delta"]
    assert from_start == pytest.approx(0, abs=10) and from_end == pytest.approx(-60, abs=1)


def test_view_angle_is_estimated_from_the_skeleton():
    assert estimated_view_angle(skeleton()) == pytest.approx(0, abs=1)
    assert estimated_view_angle(rotate(skeleton(), 90)) == pytest.approx(90, abs=1)
    assert estimated_view_angle(rotate(skeleton(), 30)) == pytest.approx(30, abs=1)


def test_module_returns_valid_c4_repetitions():
    world, image = squat_video([60, 150, 240])
    reps = analyze_squat(world, image, FPS)
    catalog = set(load_catalog(REPO / "data" / "catalogs" / "squat.csv"))
    assert [rep.index for rep in reps] == [1, 2, 3]
    assert all(0 <= rep.start_s < rep.end_s <= 300 / FPS for rep in reps)
    assert all(reps[k].end_s <= reps[k + 1].start_s for k in range(2))
    assert all(set(rep.errors) <= catalog and (rep.label == RepLabel.INCORRECT) == bool(rep.errors) for rep in reps)
    with pytest.raises(NotImplementedError):
        analyze_squat(world, image, FPS, model=object())


def test_analyze_returns_a_done_result_for_a_squat_video(monkeypatch):
    world, image = squat_video([60, 150, 240])
    monkeypatch.delenv(analysis.POSE_ENV, raising=False)
    monkeypatch.setattr(analysis, "read_video_info", lambda path: VideoInfo(fps=FPS, frame_count=300, duration_s=10.0))
    monkeypatch.setattr(analysis.pose, "extract", lambda path: {"world": world, "image": image, "fps": FPS})
    result = analyze("squat.mp4", Exercise.SQUAT)
    assert result.status == Status.DONE and result.repetitions == 3
    assert AnalysisResult.model_validate_json(result.model_dump_json()) == result
    assert set(REQUIRED_POINTS) <= set(INDEX)


@pytest.fixture(scope="module")
def rehab26():
    from ai.training.squat.counting import blocks, sequence_features

    features, reps = sequence_features(DATASETS)
    return features, reps, blocks(reps)


@pytest.mark.skipif(not HAS_REHAB26, reason="jeu REHAB26 absent")
def test_rehab26_counting_is_within_one_repetition(rehab26):
    from ai.training.squat.counting import count_grid, count_summary, leave_one_person_out

    features, _, table = rehab26
    summary = count_summary(leave_one_person_out(table, count_grid(features, table)))
    assert summary["within_one"] == 1.0 and summary["rep_count_mae"] <= 0.1


@pytest.mark.skipif(not HAS_REHAB26, reason="jeu REHAB26 absent")
def test_rehab26_rule_thresholds_are_the_ones_in_the_module(rehab26):
    from ai.training.squat.counting import fit_rules
    from ai.training.squat.dataset import feature_table

    assert fit_rules(feature_table(DATASETS)) == RULES
