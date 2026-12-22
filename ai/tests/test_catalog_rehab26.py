"""Correspondance entre les catalogues de messages (C5) et les erreurs annotées de REHAB26.

Le modèle apprend les erreurs de REHAB26 : chaque code du catalogue doit être un code REHAB26 sans le préfixe ERR_,
et inversement. Test ignoré si le jeu de données n'est pas présent (KINE_DATASETS, par défaut ../datasets).
"""

import csv
import os
from pathlib import Path

import pytest

from coach_contracts.catalog import load_catalog
from coach_contracts.conventions import Exercise

REPO = Path(__file__).resolve().parents[2]
CATALOGS = REPO / "data" / "catalogs"
ERROR_TYPES = Path(os.environ.get("KINE_DATASETS", REPO.parent / "datasets")) / "rehab26" / "Error_types.csv"
REHAB26_EXERCISE_ID = {Exercise.SQUAT: "6", Exercise.ARM_ABDUCTION: "1"}


@pytest.mark.skipif(not ERROR_TYPES.exists(), reason="jeu REHAB26 absent")
@pytest.mark.parametrize("exercise", list(REHAB26_EXERCISE_ID))
def test_catalog_codes_match_rehab26(exercise):
    with open(ERROR_TYPES, encoding="utf-8", newline="") as f:
        rehab = {
            row["error_code"].removeprefix("ERR_")
            for row in csv.DictReader(f, delimiter=";")
            if row["exercise_id"] == REHAB26_EXERCISE_ID[exercise]
        }
    assert set(load_catalog(CATALOGS / f"{exercise.value}.csv")) == rehab
