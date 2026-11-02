"""Module abduction du bras (propriétaire : M3). Codes d'erreur : data/catalogs/arm_abduction.csv (contrat C5)."""

import numpy as np

from ai.core.analyze import register
from coach_contracts.analysis import Repetition
from coach_contracts.conventions import Exercise


@register(Exercise.ARM_ABDUCTION)
def analyze_arm_abduction(world: np.ndarray, fps: float) -> list[Repetition]:
    """Comptage (pic de l'angle bras / tronc), puis classification de chaque répétition. Sprints 1–2 (M3)."""
    raise NotImplementedError("Sprints 1–2 (M3)")
