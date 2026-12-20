"""Tests de contrat : les exemples et les catalogues respectent les schémas C1–C8.

Si un de ces tests échoue, un format partagé a changé : il faut une pull request « contrat »
validée par tous les consommateurs (docs/contrats/README.md).
"""

import json
from pathlib import Path

import numpy as np
import pytest
from pydantic import ValidationError

from coach_contracts.analysis import AnalysisResult
from coach_contracts.api import VideoDetail
from coach_contracts.catalog import load_catalog
from coach_contracts.conventions import Exercise
from coach_contracts.keypoints import NUM_LANDMARKS, validate_keypoints
from coach_contracts.mlflow_conventions import REGISTERED_MODEL
from coach_contracts.seed import SeedData
from coach_contracts.webhook import AnalysisCompleted, WeeklyUsageReport

CONTRACTS = Path(__file__).resolve().parents[1]
EXAMPLES = CONTRACTS / "examples"
CATALOGS = CONTRACTS.parent / "data" / "catalogs"
DONE_EXAMPLES = sorted(p.name for p in EXAMPLES.glob("analysis_result_done*.json"))


def load(name):
    return json.loads((EXAMPLES / name).read_text(encoding="utf-8"))


@pytest.mark.parametrize(
    "name, model",
    [
        ("analysis_result_done.json", AnalysisResult),
        ("analysis_result_done_arm_abduction.json", AnalysisResult),
        ("analysis_result_failed.json", AnalysisResult),
        ("video_detail.json", VideoDetail),
        ("webhook_analysis_completed.json", AnalysisCompleted),
        ("webhook_weekly_report.json", WeeklyUsageReport),
        ("seed.json", SeedData),
    ],
)
def test_examples_match_schema(name, model):
    model.model_validate(load(name))


@pytest.mark.parametrize("exercise", list(Exercise))
def test_one_catalog_per_exercise(exercise):
    catalog = load_catalog(CATALOGS / f"{exercise.value}.csv")
    assert catalog, "catalogue vide"
    assert all(entry.exercise == exercise for entry in catalog.values())


# Erreurs annotées pour l'exercice 1 de REHAB26 (abduction du bras), sans le préfixe ERR_ (C5, M3.2)
REHAB26_ARM_CODES = {"LOW_ABDUCTION", "ARM_FORWARD", "BENT_ARM", "ELEVATED_SHOULDER", "HEAD_TO_SIDE"}


def test_arm_catalog_matches_rehab26():
    # Le modèle apprend ces codes sur REHAB26 : chacun doit garder son message. Même règle que
    # ai/tests/test_catalog_rehab26.py, mais sans le jeu de données, donc vérifiée aussi dans la CI.
    assert set(load_catalog(CATALOGS / "arm_abduction.csv")) == REHAB26_ARM_CODES


def test_example_error_codes_exist_in_catalog():
    result = AnalysisResult.model_validate(load("analysis_result_done.json"))
    catalog = load_catalog(CATALOGS / f"{result.exercise.value}.csv")
    used = {code for rep in result.reps for code in rep.errors}
    assert used <= catalog.keys()

    detail = VideoDetail.model_validate(load("video_detail.json"))
    assert {f.code for f in detail.feedback} <= catalog.keys()


def test_done_example_for_each_exercise():
    # Le stub (ai/stub.py) renvoie, pour chaque exercice, son exemple d'analyse réussie
    exercises = {AnalysisResult.model_validate(load(name)).exercise for name in DONE_EXAMPLES}
    assert exercises == set(Exercise)


@pytest.mark.parametrize("name", DONE_EXAMPLES)
def test_done_example_matches_its_exercise(name):
    # Codes du catalogue de l'exercice, modèle MLflow de l'exercice (C5, C8)
    result = AnalysisResult.model_validate(load(name))
    catalog = load_catalog(CATALOGS / f"{result.exercise.value}.csv")
    assert {code for rep in result.reps for code in rep.errors} <= catalog.keys()
    assert result.model_version.startswith(f"{REGISTERED_MODEL[result.exercise]}@")


def test_incorrect_rep_requires_error_code():
    data = load("analysis_result_done.json")
    data["reps"][1]["errors"] = []
    with pytest.raises(ValidationError):
        AnalysisResult.model_validate(data)


def test_counts_must_match_reps():
    data = load("analysis_result_done.json")
    data["correct"] = 3
    with pytest.raises(ValidationError):
        AnalysisResult.model_validate(data)


def test_failed_result_has_no_reps():
    data = load("analysis_result_failed.json")
    data["repetitions"] = 2
    with pytest.raises(ValidationError):
        AnalysisResult.model_validate(data)


def test_json_schema_is_up_to_date():
    # Le frontend (TypeScript) génère ses types depuis ce fichier : il doit suivre les modèles Pydantic
    from coach_contracts.export_schema import OUTPUT, build

    assert OUTPUT.read_text(encoding="utf-8") == build(), "lancer : python -m coach_contracts.export_schema"


def test_keypoints_contract():
    good = np.random.default_rng(0).random((10, NUM_LANDMARKS, 4), dtype=np.float32)
    good[3] = np.nan  # image sans personne détectée : NaN
    validate_keypoints(good)

    zeros = good.copy()
    zeros[5] = 0  # interdit : une image non détectée ne doit pas valoir 0
    with pytest.raises(ValueError):
        validate_keypoints(zeros)
    with pytest.raises(ValueError):
        validate_keypoints(good[:, :17])
    with pytest.raises(ValueError):
        validate_keypoints(good.astype(np.float64))


def test_keypoints_contract_real_data_cases():
    # Cas rencontrés dans les vraies données (M2.2) : REHAB26 et MediaPipe
    points = np.random.default_rng(1).random((10, NUM_LANDMARKS, 4), dtype=np.float32)

    off_frame = points.copy()
    off_frame[2, 15, :2] = (-0.4, 1.8)  # poignet hors du cadre : coordonnées image hors de [0, 1], autorisé
    validate_keypoints(off_frame, space="image")

    all_missing = np.full((5, NUM_LANDMARKS, 4), np.nan, dtype=np.float32)  # personne jamais détectée
    validate_keypoints(all_missing)

    bad_visibility = points.copy()
    bad_visibility[0, 0, 3] = 1.5  # la visibilité est une probabilité
    with pytest.raises(ValueError):
        validate_keypoints(bad_visibility)
    with pytest.raises(ValueError):
        validate_keypoints(points, space="pixels")  # seuls "image" et "world" existent
