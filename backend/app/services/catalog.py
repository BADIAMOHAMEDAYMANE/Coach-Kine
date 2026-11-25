"""Messages de correction (contrat C5, tâche M4.10) : l'IA ne renvoie que des codes d'erreur,
le backend les traduit en Feedback en français avec data/catalogs/<exercice>.csv.

Les catalogues sont lus une fois au démarrage, dans le dossier data/catalogs/ à côté de backend/.
S'ils manquent (image Docker sans data/), l'API reste en ligne et un message générique remplace
chaque message du catalogue.
"""

import logging
from pathlib import Path

from coach_contracts.analysis import AnalysisResult
from coach_contracts.api import Feedback
from coach_contracts.catalog import CatalogEntry, load_catalog
from coach_contracts.conventions import Exercise

logger = logging.getLogger(__name__)

CATALOG_DIR = Path(__file__).resolve().parents[3] / "data" / "catalogs"

# Code absent du catalogue (code ajouté par l'IA mais pas encore au catalogue, ou catalogue introuvable)
UNKNOWN_MESSAGE = "Un point du mouvement est à corriger."
UNKNOWN_ADVICE = "Montrez cette répétition à votre kinésithérapeute pour savoir comment la corriger."


class Catalogs:
    def __init__(self, entries: dict[Exercise, dict[str, CatalogEntry]]) -> None:
        self.entries = entries

    @classmethod
    def load(cls, folder: Path | None = None) -> "Catalogs":
        """Un catalogue par exercice ; un catalogue absent ou invalide est signalé, sans arrêter l'API."""
        folder = folder or CATALOG_DIR
        entries: dict[Exercise, dict[str, CatalogEntry]] = {}
        for exercise in Exercise:
            path = folder / f"{exercise.value}.csv"
            try:
                entries[exercise] = load_catalog(path)
            except (OSError, ValueError) as exc:
                logger.error("Catalogue C5 illisible (%s) : %s ; messages génériques à la place", path, exc)
        return cls(entries)

    def feedback(self, result: AnalysisResult) -> list[Feedback]:
        """Un message par erreur de chaque répétition, dans l'ordre des répétitions."""
        catalog = self.entries.get(result.exercise, {})
        messages = []
        for rep in result.reps:
            for code in rep.errors:
                entry = catalog.get(code)
                if entry is None:
                    logger.warning("Code %s absent du catalogue %s : message générique", code, result.exercise)
                message, advice = (entry.message_fr, entry.advice_fr) if entry else (UNKNOWN_MESSAGE, UNKNOWN_ADVICE)
                messages.append(Feedback(rep_index=rep.index, code=code, message_fr=message, advice_fr=advice))
        return messages
