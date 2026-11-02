"""Vidéo annotée (propriétaire : M2) : squelette, numéro de répétition et couleur correct / erreur."""

import numpy as np

from coach_contracts.analysis import Repetition


def render(video_path: str, image_points: np.ndarray, reps: list[Repetition], out_path: str) -> str:
    """Écrit la vidéo annotée dans out_path et renvoie ce chemin. Sprint 2 (M2)."""
    raise NotImplementedError("Sprint 2 (M2)")
