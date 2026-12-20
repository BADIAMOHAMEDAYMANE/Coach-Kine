"""C5 — Catalogue des codes d'erreur et des messages de correction.

Un fichier CSV par exercice (séparateur « ; », UTF-8), dans data/catalogs/ :
    code;exercise;message_fr;advice_fr;validated_by_kine
Le module IA ne renvoie que des codes ; le backend les traduit en messages avec ce catalogue.
"""

import csv
from pathlib import Path

from pydantic import BaseModel, Field

from .conventions import CODE_PATTERN, Exercise

CSV_COLUMNS = ("code", "exercise", "message_fr", "advice_fr", "validated_by_kine")
CSV_SEPARATOR = ";"


class CatalogEntry(BaseModel):
    code: str = Field(pattern=CODE_PATTERN)
    exercise: Exercise
    message_fr: str = Field(min_length=1, description="Ce qui ne va pas, en une phrase")
    advice_fr: str = Field(min_length=1, description="Comment corriger, en une phrase")
    validated_by_kine: bool = False


def load_catalog(path: str | Path) -> dict[str, CatalogEntry]:
    """Charge un catalogue CSV et le renvoie indexé par code."""
    with open(path, encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f, delimiter=CSV_SEPARATOR)
        if tuple(reader.fieldnames or ()) != CSV_COLUMNS:
            raise ValueError(f"colonnes attendues {CSV_COLUMNS}, reçues {reader.fieldnames}")
        entries = [
            CatalogEntry(**{**row, "validated_by_kine": row["validated_by_kine"].strip().lower() == "true"})
            for row in reader
        ]
    codes = [e.code for e in entries]
    if len(codes) != len(set(codes)):
        raise ValueError(f"codes en double dans {path}")
    return {e.code: e for e in entries}
