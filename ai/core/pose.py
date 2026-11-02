"""Extraction de pose (propriétaire : M2) — produit des points clés au format C8.

    extract(video_path) -> {"image": ndarray, "world": ndarray, "fps": float}

Les deux tableaux sont float32 de forme (images, 33, 4) ; une image sans personne vaut NaN.
"""


def extract(video_path: str) -> dict:
    """Lit la vidéo (OpenCV), applique MediaPipe Pose image par image. À implémenter au Sprint 1 (M2)."""
    raise NotImplementedError("Sprint 1 (M2)")
