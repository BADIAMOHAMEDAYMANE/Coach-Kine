"""Module squat (propriétaire : M2). Codes d'erreur : data/catalogs/squat.csv (contrat C5)."""

import numpy as np

from ai.core.analyze import register
from coach_contracts.analysis import Repetition
from coach_contracts.conventions import Exercise


@register(Exercise.SQUAT)
def analyze_squat(world: np.ndarray, fps: float) -> list[Repetition]:
    """Comptage (creux de l'angle du genou), puis classification de chaque répétition. Sprints 1–2 (M2)."""
    raise NotImplementedError("Sprints 1–2 (M2)")
