"""C8 — Format des points clés produits par l'extraction de pose (ai/core/pose.py).

Une séquence de points clés est un tableau NumPy float32 de forme (images, 33, 4) :
canaux = x, y, z, visibilité.

Deux espaces, toujours fournis ensemble par pose.extract() :
- "image" : x, y normalisés par la taille de l'image (origine en haut à gauche, y vers le bas) : dans [0, 1]
  quand le point est dans le cadre, en dehors quand il en sort (MediaPipe extrapole) ;
  z = profondeur relative MediaPipe ; utile pour dessiner la vidéo annotée ;
- "world" : x, y, z en mètres, origine au centre des hanches ; à utiliser pour les angles.

Visibilité dans [0, 1]. Une image sans personne détectée vaut NaN partout, jamais 0.

Sources (validées en M2.2) : MediaPipe Pose, API Tasks (PoseLandmarker : pose_landmarks → "image",
pose_world_landmarks → "world", champ presence non conservé) ; REHAB26 (fichiers *_2d.npy → "image",
*_3d.npy → "world", livrés en float64 avec des images à 0, convertis par toolkit.load_rehab26).
"""

NUM_LANDMARKS = 33
CHANNELS = ("x", "y", "z", "visibility")
DTYPE = "float32"
SPACES = ("image", "world")

LANDMARKS = (
    "nose",
    "left_eye_inner",
    "left_eye",
    "left_eye_outer",
    "right_eye_inner",
    "right_eye",
    "right_eye_outer",
    "left_ear",
    "right_ear",
    "mouth_left",
    "mouth_right",
    "left_shoulder",
    "right_shoulder",
    "left_elbow",
    "right_elbow",
    "left_wrist",
    "right_wrist",
    "left_pinky",
    "right_pinky",
    "left_index",
    "right_index",
    "left_thumb",
    "right_thumb",
    "left_hip",
    "right_hip",
    "left_knee",
    "right_knee",
    "left_ankle",
    "right_ankle",
    "left_heel",
    "right_heel",
    "left_foot_index",
    "right_foot_index",
)
INDEX = {name: i for i, name in enumerate(LANDMARKS)}


def validate_keypoints(arr, space: str = "world") -> None:
    """Lève ValueError si `arr` ne respecte pas le contrat C8."""
    import numpy as np  # importé ici : le backend n'a pas besoin de NumPy

    if space not in SPACES:
        raise ValueError(f"espace inconnu : {space!r}, attendu l'un de {SPACES}")
    expected = (NUM_LANDMARKS, len(CHANNELS))
    if not isinstance(arr, np.ndarray) or arr.ndim != 3 or arr.shape[1:] != expected:
        raise ValueError(f"forme attendue (images, {expected[0]}, {expected[1]}), reçue {getattr(arr, 'shape', None)}")
    if arr.dtype != np.float32:
        raise ValueError(f"type attendu float32, reçu {arr.dtype}")
    detected = ~np.isnan(arr).all(axis=(1, 2))
    if np.any(np.all(arr[detected][..., :3] == 0, axis=(1, 2))):
        raise ValueError("image non détectée codée par des zéros : utiliser NaN")
    vis = arr[detected][..., 3]
    if vis.size and (np.nanmin(vis) < 0 or np.nanmax(vis) > 1):
        raise ValueError("visibilité hors de [0, 1]")
