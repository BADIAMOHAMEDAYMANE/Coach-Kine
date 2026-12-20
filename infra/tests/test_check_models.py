"""Tests de infra/ci/check_models.py (M1.35) : aucun registre MLflow n'est appelé."""

import importlib.util
from pathlib import Path

import pytest

from coach_contracts.conventions import Exercise

_SPEC = importlib.util.spec_from_file_location("check_models", Path(__file__).parents[1] / "ci" / "check_models.py")
check_models = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(check_models)


def loaded(exercise):
    return object(), f"modele@{exercise.value}"


def not_loaded(_exercise):
    return None, None


def test_model_loaded_above_floor_passes():
    assert check_models.check_exercise(Exercise.SQUAT, load=loaded, read_f1=lambda _: 0.9) == []


def test_model_that_does_not_load_fails():
    problems = check_models.check_exercise(Exercise.SQUAT, load=not_loaded, read_f1=lambda _: 0.9)
    assert len(problems) == 1 and "règles" in problems[0]


def test_f1_under_floor_fails():
    floor = check_models.MIN_F1_MACRO[Exercise.ARM_ABDUCTION]
    problems = check_models.check_exercise(Exercise.ARM_ABDUCTION, load=loaded, read_f1=lambda _: floor - 0.01)
    assert len(problems) == 1 and "plancher" in problems[0]


def test_missing_f1_fails():
    problems = check_models.check_exercise(Exercise.SQUAT, load=loaded, read_f1=lambda _: None)
    assert len(problems) == 1 and "absente" in problems[0]


def test_every_exercise_has_a_floor():
    assert set(check_models.MIN_F1_MACRO) == set(Exercise)


def test_empty_tracking_uri_fails(monkeypatch, capsys):
    monkeypatch.setenv(check_models.TRACKING_ENV, "")
    assert check_models.main() == 1
    assert "vide" in capsys.readouterr().err


@pytest.mark.parametrize(("load", "expected"), [(loaded, 0), (not_loaded, 1)])
def test_main_checks_every_exercise(monkeypatch, capsys, load, expected):
    monkeypatch.setenv(check_models.TRACKING_ENV, "http://registre-de-test")
    monkeypatch.setattr(check_models, "production_model", load)
    monkeypatch.setattr(check_models, "production_f1", lambda _: 0.9)
    assert check_models.main() == expected
    out = capsys.readouterr().out
    assert all(exercise.value in out for exercise in Exercise)
