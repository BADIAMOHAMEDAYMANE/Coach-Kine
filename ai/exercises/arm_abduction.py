"""Module abduction du bras (propriétaire : M3). Codes d'erreur : data/catalogs/arm_abduction.csv (contrat C5)."""

import numpy as np

from ai.core.analyze import register
from coach_contracts.analysis import Repetition
from coach_contracts.conventions import Exercise

# Points utilisés pour le bras droit (noms C8) : analyze() s'en sert pour décider LOW_VISIBILITY (décision 0008).
# Tête (HEAD_TO_SIDE), épaules (ELEVATED_SHOULDER, axe du tronc), coude et poignet droits (angle bras / tronc,
# BENT_ARM, ARM_FORWARD), hanches (axe du tronc). À confirmer avec les variables du bras (M3.7).
REQUIRED_POINTS = (
    "nose", "left_ear", "right_ear", "left_shoulder", "right_shoulder", "right_elbow", "right_wrist",
    "left_hip", "right_hip",
)


@register(Exercise.ARM_ABDUCTION)
def analyze_arm_abduction(world: np.ndarray, image: np.ndarray, fps: float, model=None) -> list[Repetition]:
    """Comptage (pic de l'angle bras / tronc), puis classification de chaque répétition. Sprints 1–2 (M3).

    world, image : tableaux bruts de pose.extract() (float32, (images, 33, 4), NaN sans personne) ; le module
    les nettoie lui-même (toolkit.clean). model : modèle arm-abduction-classifier@production chargé par analyze(),
    None tant qu'il n'y a pas de modèle entraîné.
    """
    raise NotImplementedError("Sprints 1–2 (M3)")
