"""Tests du comptage et de la baseline par règles du bras (ai/exercises/arm_abduction.py, M3.8), mesurés sur REHAB26."""

import logging
import os
from pathlib import Path

import numpy as np
import pytest

from ai.core import analyze as analysis
from ai.core.analyze import POSE_ENV, VideoInfo, analyze, fake_extract, fake_repetitions
from ai.exercises.arm_abduction import (
    MIN_REP_S,
    RULES,
    SIDE_CODES,
    analyze_arm_abduction,
    count_repetitions,
    estimated_view_angle,
    rule_errors,
)
from ai.tests.test_arm_features import image_of, pose, turn
from coach_contracts.analysis import AnalysisResult, Repetition
from coach_contracts.conventions import Exercise, RepLabel, Status

REPO = Path(__file__).resolve().parents[2]
DATASETS = Path(os.environ.get("KINE_DATASETS", REPO.parent / "datasets"))
HAS_REHAB26 = (DATASETS / "rehab26" / "Segmentation.csv").exists()
FPS = 30.0


def lifts(peaks, seconds=None, rest=10.0, lift_s=3.0, gap_s=1.0):
    """Angle bras / tronc (degrés) d'une vidéo : une levée de `lift_s` secondes par valeur de `peaks` (angle au
    sommet), séparées par `gap_s` secondes de repos ; rend (angle, centres des levées en images)."""
    lift, gap = round(lift_s * FPS), round(gap_s * FPS)
    angle, centers = [np.full(gap, rest)], []
    for peak in peaks:
        centers.append(sum(map(len, angle)) + lift // 2)
        angle.append(rest + (peak - rest) * (1 - np.cos(np.linspace(0, 2 * np.pi, lift))) / 2)
        angle.append(np.full(gap, rest))
    angle = np.concatenate(angle)
    if seconds is not None:
        angle = np.concatenate([angle, np.full(round(seconds * FPS) - len(angle), rest)])
    return angle, centers


def test_each_lift_is_counted_once_and_contains_its_top():
    angle, centers = lifts([150, 155, 148, 160])
    reps = count_repetitions(angle, FPS)
    assert len(reps) == 4
    for (start, end), center in zip(reps, centers, strict=True):
        assert start < center < end and (end - start + 1) / FPS == pytest.approx(3.0, abs=0.4)
    assert all(a > b for (a, _), (_, b) in zip(reps[1:], reps[:-1], strict=True))  # sans chevauchement


def test_small_wiggles_at_the_top_do_not_add_repetitions():
    angle, _ = lifts([150, 150, 150])
    noisy = angle + np.where(angle > 120, 8 * np.sin(np.arange(len(angle)) * 1.3), 0)  # tremblement au sommet
    assert len(count_repetitions(noisy, FPS)) == 3


def test_a_dip_near_the_top_is_still_one_repetition():
    # Le bras monte à 150°, redescend à 120° pendant le maintien, remonte, puis revient au repos : une répétition
    seconds = [0, 1, 2, 3.5, 4, 4.5, 6, 7, 8]
    angle = np.interp(np.arange(8 * FPS) / FPS, seconds, [10, 10, 150, 150, 120, 150, 150, 10, 10])
    assert len(count_repetitions(angle, FPS)) == 1


def test_low_lifts_count_in_a_video_with_full_lifts():
    # LOW_ABDUCTION : un bras qui ne monte qu'à 85° est une répétition, même entre deux levées complètes
    angle, _ = lifts([150, 85, 150, 90])
    assert len(count_repetitions(angle, FPS)) == 4


def test_still_arm_too_short_movement_and_missing_arm_give_nothing():
    still, _ = lifts([30, 32])  # le bras bouge de 20° : moins que MIN_ARM_AMPLITUDE
    assert count_repetitions(still, FPS) == []
    flick, _ = lifts([150], lift_s=MIN_REP_S / 2)  # levée trop brève
    assert count_repetitions(flick, FPS) == []
    assert count_repetitions(np.full(300, np.nan), FPS) == []


def test_hidden_arm_frames_are_interpolated_or_counted_as_rest():
    angle, _ = lifts([150, 150, 150])
    angle[100:106] = np.nan  # bras caché quelques images en pleine levée : trou interpolé
    angle[:45] = np.nan  # bras caché au début de la vidéo, pendant la première montée : compté comme au repos
    assert len(count_repetitions(angle, FPS)) == 3


def test_very_long_repetition_is_kept_and_logged(caplog):
    angle, _ = lifts([150], lift_s=9.0)
    with caplog.at_level(logging.WARNING, logger="ai.exercises.arm_abduction"):
        assert len(count_repetitions(angle, FPS)) == 1
    assert "répétition du bras" in caplog.text


@pytest.mark.parametrize("view", [0.0, 30.0, 60.0, 90.0])
def test_view_angle_is_estimated_from_the_skeleton(view):
    assert estimated_view_angle(turn(pose(), view)) == pytest.approx(view, abs=0.5)


def test_rules_follow_the_catalog_and_skip_side_errors_in_profile():
    everything = {"arm_trunk_angle_peak": 90.0, "arm_forward_max": 60.0, "elbow_angle_min": 40.0,
                  "ear_shoulder_gap_min": 0.1, "head_tilt_peak": 20.0}
    assert rule_errors(everything) == list(RULES)
    assert rule_errors(everything, profile=True) == [code for code in RULES if code not in SIDE_CODES]
    good = {"arm_trunk_angle_peak": 155.0, "arm_forward_max": 10.0, "elbow_angle_min": 150.0,
            "ear_shoulder_gap_min": 0.3, "head_tilt_peak": 1.0}
    assert rule_errors(good) == [] and rule_errors({}) == []  # valeur manquante : aucune règle
    assert rule_errors(good, rules={"LOW_ABDUCTION": ("arm_trunk_angle_peak", "<", 160.0)}) == ["LOW_ABDUCTION"]


@pytest.fixture
def fake_points(monkeypatch):
    """Squelette factice de M3.5 (bras droit levé de 10 à 160° toutes les 3 s) pour une vidéo de `seconds` secondes."""
    def make(seconds):
        frames = round(seconds * FPS)
        info = VideoInfo(fps=FPS, frame_count=frames, duration_s=frames / FPS)
        monkeypatch.setattr(analysis, "read_video_info", lambda path: info)
        return "video.mp4"
    return make


@pytest.mark.parametrize("seconds", [2.0, 10.0, 31.0])
def test_module_counts_and_labels_the_fake_arm(fake_points, seconds):
    points = fake_extract(fake_points(seconds))
    reps = analyze_arm_abduction(points["world"], points["image"], FPS)
    assert len(reps) == fake_repetitions(seconds)
    for i, rep in enumerate(reps, start=1):
        assert isinstance(rep, Repetition) and rep.index == i
        assert rep.label == RepLabel.CORRECT and rep.errors == []  # bras tendu, sur le côté, épaule et tête droites
        assert rep.key_angle_deg == pytest.approx(160.0, abs=1.0)
        assert 3.0 * (i - 1) - 0.2 <= rep.start_s < rep.end_s <= 3.0 * i + 0.2


def test_module_flags_an_arm_that_does_not_rise_enough():
    angle, _ = lifts([100, 95, 100])  # sommets sous le seuil de LOW_ABDUCTION (115°)
    world = np.concatenate([pose(abduction=a) for a in angle])
    reps = analyze_arm_abduction(world, image_of(world), FPS)
    assert len(reps) == 3
    assert all(r.label == RepLabel.INCORRECT and r.errors == ["LOW_ABDUCTION"] for r in reps)
    assert [r.key_angle_deg for r in reps] == pytest.approx([100.0, 95.0, 100.0], abs=1.0)


def test_head_tilt_is_flagged_from_the_front_but_not_in_profile():
    angle, _ = lifts([150, 150])
    frames = [pose(abduction=a, head_tilt=15.0 * (a - 10.0) / 140.0) for a in angle]  # tête penchée en haut
    front = np.concatenate(frames)
    for world, expected in ((front, ["HEAD_TO_SIDE"]), (turn(front, 90.0), [])):  # de profil : erreur invisible
        reps = analyze_arm_abduction(world, image_of(world), FPS)
        assert len(reps) == 2 and all(r.errors == expected for r in reps)


def test_model_is_for_sprint_3():
    points = pose()
    with pytest.raises(NotImplementedError):
        analyze_arm_abduction(points, points, FPS, model=object())


def test_analyze_counts_the_fake_arm_end_to_end(fake_points, monkeypatch):
    monkeypatch.setenv(POSE_ENV, "fake")
    result = analyze(fake_points(10.0), Exercise.ARM_ABDUCTION)
    assert isinstance(result, AnalysisResult) and result.status == Status.DONE
    assert result.repetitions == 3 and result.correct == 3 and result.failure is None


@pytest.fixture(scope="module")
def rehab26():
    from ai.training.arm_abduction.counting import arm_blocks, sequence_features
    from ai.training.arm_abduction.dataset import feature_table

    features, visible, reps = sequence_features(DATASETS)
    return features, arm_blocks(reps, visible), feature_table(DATASETS)


@pytest.mark.skipif(not HAS_REHAB26, reason="jeu REHAB26 absent")
def test_rehab26_counting_is_within_one_repetition(rehab26):
    from ai.training.arm_abduction.counting import block_counts

    features, table, _ = rehab26
    usable = table[table["analysable"]]
    assert len(table) == 165 and len(usable) >= 130  # 5 personnes × 11 orientations × 3 caméras
    error = (block_counts(features, usable) - usable["true"]).abs()
    assert error.max() <= 1 and error.mean() < 0.05


@pytest.mark.skipif(not HAS_REHAB26, reason="jeu REHAB26 absent")
def test_rehab26_rule_thresholds_are_the_ones_in_the_module(rehab26):
    from ai.training.arm_abduction.counting import fit_rules

    assert fit_rules(rehab26[2]) == RULES
