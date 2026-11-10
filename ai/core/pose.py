"""Extraction de pose (propriétaire : M2) — produit des points clés au format C8.

    extract(video_path) -> {"image": ndarray, "world": ndarray, "fps": float}

Les deux tableaux sont float32 de forme (images, 33, 4) ; une image sans personne vaut NaN.

MediaPipe 1.2.2 n'a plus que l'API Tasks : PoseLandmarker en mode vidéo, avec un fichier de modèle .task (variante
full). pose_landmarks -> espace « image », pose_world_landmarks -> espace « world » ; presence n'est pas gardé (C8).
Le modèle est lu dans AI_POSE_MODEL, sinon dans <KINE_DATASETS>/models/ (hors dépôt) : téléchargement décrit dans
docs/INSTALLATION.md. Vérification rapide sur une vidéo : python -m ai.core.pose <vidéo>.
"""

import os
import sys
from pathlib import Path

import numpy as np

from coach_contracts.keypoints import CHANNELS, NUM_LANDMARKS

MODEL_ENV = "AI_POSE_MODEL"
DATASETS_ENV = "KINE_DATASETS"
MODEL_FILE = "pose_landmarker_full.task"
REPO = Path(__file__).resolve().parents[2]


def model_path() -> Path:
    """Chemin du modèle : AI_POSE_MODEL si elle est renseignée, sinon <KINE_DATASETS>/models/pose_landmarker_full.task
    (KINE_DATASETS vaut par défaut le dossier datasets/ à côté du dépôt, comme pour REHAB26)."""
    configured = os.environ.get(MODEL_ENV, "").strip()
    if configured:
        return Path(configured)
    return Path(os.environ.get(DATASETS_ENV) or REPO.parent / "datasets") / "models" / MODEL_FILE


def _landmarks_to_array(landmarks) -> np.ndarray:
    """33 points MediaPipe -> tableau (33, 4) : x, y, z, visibilité (NaN si MediaPipe ne la donne pas)."""
    return np.array([(p.x, p.y, p.z, np.nan if p.visibility is None else p.visibility) for p in landmarks],
                    dtype=np.float32)


def _to_arrays(results: list) -> tuple[np.ndarray, np.ndarray]:
    """Résultats PoseLandmarker image par image -> tableaux « image » et « world » au format C8.

    Une seule personne (la première) ; image sans personne : NaN partout. Les coordonnées « image » ne sont pas
    bornées à [0, 1] : MediaPipe extrapole les points qui sortent du cadre (C8).
    """
    shape = (len(results), NUM_LANDMARKS, len(CHANNELS))
    image = np.full(shape, np.nan, dtype=np.float32)
    world = np.full(shape, np.nan, dtype=np.float32)
    for i, result in enumerate(results):
        if result.pose_landmarks and result.pose_world_landmarks:
            image[i] = _landmarks_to_array(result.pose_landmarks[0])
            world[i] = _landmarks_to_array(result.pose_world_landmarks[0])
    return image, world


def extract(video_path: str) -> dict:
    """Lit la vidéo (OpenCV) et applique MediaPipe Pose image par image, une ligne par image lue.

    Lève FileNotFoundError si le modèle manque et ValueError si la vidéo est illisible : analyze() a déjà contrôlé
    la vidéo et transforme toute autre erreur en INTERNAL_ERROR.
    """
    # Imports locaux : les modules d'exercice importent analyze, donc ce fichier, sans avoir besoin de MediaPipe
    import cv2
    import mediapipe as mp
    from mediapipe.tasks.python import BaseOptions
    from mediapipe.tasks.python.vision import PoseLandmarker, PoseLandmarkerOptions, RunningMode

    model = model_path()
    if not model.is_file():
        raise FileNotFoundError(f"modèle MediaPipe introuvable : {model} (variable {MODEL_ENV}, docs/INSTALLATION.md)")

    capture = cv2.VideoCapture(str(video_path))
    fps = capture.get(cv2.CAP_PROP_FPS) if capture.isOpened() else 0.0
    if fps <= 0:
        capture.release()
        raise ValueError(f"vidéo illisible : {video_path}")

    options = PoseLandmarkerOptions(base_options=BaseOptions(model_asset_path=str(model)),
                                    running_mode=RunningMode.VIDEO, num_poses=1)
    results = []
    try:
        with PoseLandmarker.create_from_options(options) as landmarker:
            while True:
                ok, frame = capture.read()
                if not ok:
                    break
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                timestamp_ms = round(len(results) * 1000 / fps)  # strictement croissant, exigé en mode vidéo
                results.append(landmarker.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb),
                                                           timestamp_ms))
    finally:
        capture.release()

    image, world = _to_arrays(results)
    return {"image": image, "world": world, "fps": float(fps)}


if __name__ == "__main__":
    points = extract(sys.argv[1])
    detected = ~np.isnan(points["world"]).all(axis=(1, 2))
    print(f"{len(detected)} images à {points['fps']:g} images/s, forme {points['world'].shape}, "
          f"personne détectée sur {detected.mean():.1%} des images")
