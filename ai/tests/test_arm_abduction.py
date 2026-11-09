"""Tests du module abduction du bras (ai/exercises/arm_abduction.py) : l'interface attendue par analyze()."""

import inspect

from ai.core.analyze import exercise_module
from ai.exercises.arm_abduction import REQUIRED_POINTS, analyze_arm_abduction
from coach_contracts.conventions import Exercise
from coach_contracts.keypoints import INDEX


def test_module_signature_matches_analyze():
    params = inspect.signature(analyze_arm_abduction).parameters
    assert list(params) == ["world", "image", "fps", "model"]
    assert params["model"].default is None


def test_required_points_are_c8_landmarks():
    assert REQUIRED_POINTS and set(REQUIRED_POINTS) <= set(INDEX)
    assert len(set(REQUIRED_POINTS)) == len(REQUIRED_POINTS)


def test_analyze_finds_the_arm_module_and_its_points():
    fn, points = exercise_module(Exercise.ARM_ABDUCTION)
    assert fn is analyze_arm_abduction and points == REQUIRED_POINTS
