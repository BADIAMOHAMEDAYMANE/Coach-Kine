"""Boîte à outils IA commune (contrat C8, écrite ensemble par M2 et M3 au Sprint 0, figée à J2).

Toutes les fonctions partagées entre le squat et le bras vivent ici, pour que les deux
modèles soient préparés et évalués de la même façon. Signatures à valider en Sprint 0.
"""

import numpy as np


def load_rehab26(exercise: str, datasets_dir: str) -> tuple[list[np.ndarray], "object"]:
    """Charge les séquences MediaPipe 3D et les annotations REHAB26 d'un exercice.

    Renvoie (séquences de points, tableau des répétitions avec étiquette, code d'erreur et participant).
    """
    raise NotImplementedError("Sprint 0 (M2 + M3)")


def clean(points: np.ndarray, min_visibility: float = 0.5) -> np.ndarray:
    """Masque les points peu visibles (NaN), interpole les trous courts, lisse dans le temps."""
    raise NotImplementedError("Sprint 0 (M2 + M3)")


def normalize(points: np.ndarray) -> np.ndarray:
    """Centre sur les hanches et met à l'échelle par la taille du tronc."""
    raise NotImplementedError("Sprint 0 (M2 + M3)")


def joint_angle(a: np.ndarray, b: np.ndarray, c: np.ndarray) -> np.ndarray:
    """Angle en degrés au point b, formé par les segments b→a et b→c."""
    raise NotImplementedError("Sprint 0 (M2 + M3)")


def participant_split(groups: np.ndarray, n_splits: int = 5):
    """Découpage par participant (GroupKFold) : une personne n'est jamais à la fois en entraînement et en test."""
    raise NotImplementedError("Sprint 0 (M2 + M3)")
