"""Module squat (propriétaire : M2). Codes d'erreur : data/catalogs/squat.csv (contrat C5).

Variables du squat (M2.7), calculées dans un repère du corps pour ne pas dépendre de la position de la caméra :
- axe latéral : hanche droite → hanche gauche, ramené à l'horizontale ;
- axe vertical : vers le haut (l'espace « world » de MediaPipe a y vers le bas) ;
- axe avant : perpendiculaire aux deux, orienté du talon vers la pointe du pied.
Les distances sont exprimées en longueurs de tronc (toolkit.normalize) : elles ne dépendent pas de la taille.
"""

import warnings

import numpy as np
import pandas as pd

from ai.core.analyze import register
from ai.core.toolkit import joint_angle, normalize
from coach_contracts.analysis import Repetition
from coach_contracts.conventions import Exercise
from coach_contracts.keypoints import INDEX

# Points utilisés par le squat (noms C8) : analyze() s'en sert pour décider LOW_VISIBILITY (C4)
REQUIRED_POINTS = (
    "left_shoulder", "right_shoulder", "left_hip", "right_hip", "left_knee", "right_knee",
    "left_ankle", "right_ankle", "left_heel", "right_heel", "left_foot_index", "right_foot_index",
)
UP = np.array([0.0, -1.0, 0.0])  # y vers le bas dans l'espace « world »
FEATURES = [
    "knee_angle", "knee_angle_left", "knee_angle_right", "hip_angle", "hip_above_knee",
    "knee_ankle_ratio", "knee_forward", "heel_lift", "trunk_side_tilt", "shoulder_tilt", "trunk_forward_lean",
]
REP_STATS = ("bottom", "min", "max", "delta", "maxdev")
BASELINE_FRAMES = 5  # début de la répétition (debout) : posture de référence de la personne


def _p(points: np.ndarray, name: str) -> np.ndarray:
    return points[:, INDEX[name], :3].astype(np.float64)


def _mid(points: np.ndarray, left: str, right: str) -> np.ndarray:
    return (_p(points, left) + _p(points, right)) / 2


def _unit(v: np.ndarray) -> np.ndarray:
    with np.errstate(invalid="ignore", divide="ignore"):
        return v / np.linalg.norm(v, axis=-1, keepdims=True)


def body_axes(points: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Axes latéral et avant du corps, image par image (vecteurs unitaires de forme (images, 3)).

    Le latéral est l'axe des hanches ramené à l'horizontale ; l'avant est perpendiculaire, dans le sens
    talons → pointes des pieds (en moyenne sur la séquence, pour éviter les inversions dues au bruit).
    """
    lateral = _p(points, "left_hip") - _p(points, "right_hip")
    lateral = _unit(lateral - np.outer(lateral @ UP, UP))
    forward = _unit(np.cross(lateral, UP))
    toes = _mid(points, "left_foot_index", "right_foot_index") - _mid(points, "left_heel", "right_heel")
    if np.nanmean(np.sum(toes * forward, axis=1)) < 0:
        forward = -forward
    return lateral, forward


def squat_features(world: np.ndarray, image: np.ndarray | None = None) -> pd.DataFrame:
    """Variables du squat image par image, à partir des points « world » (de préférence nettoyés par clean()).

    | Variable | Erreur visée | Lecture |
    |---|---|---|
    | knee_angle (+ _left, _right) | SHALLOW_SQUAT | angle hanche → genou → cheville, 180° = jambe tendue |
    | hip_angle | profondeur | angle épaule → hanche → genou |
    | hip_above_knee | profondeur | hauteur de la hanche au-dessus du genou (≈ 0 : cuisse horizontale) |
    | knee_ankle_ratio | KNEES_INSIDE | écart latéral des genoux / écart latéral des chevilles (< 1 : genoux rentrés) |
    | knee_forward | KNEES_FORWARD | avancée du genou au-delà de la pointe du pied (> 0 : genou devant) |
    | heel_lift | LIFTED_HEELS | hauteur du talon au-dessus de la pointe du pied |
    | trunk_side_tilt | TORSO_TO_SIDE | inclinaison du tronc sur le côté (°, signée) |
    | shoulder_tilt | TORSO_TO_SIDE | inclinaison de la ligne des épaules par rapport à l'horizontale (°, signée) |
    | trunk_forward_lean | posture | inclinaison du tronc vers l'avant (°) |

    Si `image` (points « image ») est fourni, ajoute `hip_y_image` : hauteur des hanches dans l'image
    (y vers le bas : augmente quand on descend), signal de comptage visible même de face (M2.8).
    """
    pts = normalize(world)
    lateral, forward = body_axes(pts)
    trunk = _mid(pts, "left_shoulder", "right_shoulder") - _mid(pts, "left_hip", "right_hip")
    hips, knees = _mid(pts, "left_hip", "right_hip"), _mid(pts, "left_knee", "right_knee")
    with np.errstate(invalid="ignore", divide="ignore"), warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        knee_l = joint_angle(_p(pts, "left_hip"), _p(pts, "left_knee"), _p(pts, "left_ankle"))
        knee_r = joint_angle(_p(pts, "right_hip"), _p(pts, "right_knee"), _p(pts, "right_ankle"))
        hip_l = joint_angle(_p(pts, "left_shoulder"), _p(pts, "left_hip"), _p(pts, "left_knee"))
        hip_r = joint_angle(_p(pts, "right_shoulder"), _p(pts, "right_hip"), _p(pts, "right_knee"))
        knee_gap = np.sum((_p(pts, "left_knee") - _p(pts, "right_knee")) * lateral, axis=1)
        ankle_gap = np.sum((_p(pts, "left_ankle") - _p(pts, "right_ankle")) * lateral, axis=1)
        knee_fwd = [np.sum((_p(pts, f"{s}_knee") - _p(pts, f"{s}_foot_index")) * forward, axis=1)
                    for s in ("left", "right")]
        shoulders = _p(pts, "left_shoulder") - _p(pts, "right_shoulder")
        heel = [(_p(pts, f"{s}_heel") - _p(pts, f"{s}_foot_index")) @ UP for s in ("left", "right")]
        features = pd.DataFrame({
            "knee_angle": np.nanmean([knee_l, knee_r], axis=0),
            "knee_angle_left": knee_l,
            "knee_angle_right": knee_r,
            "hip_angle": np.nanmean([hip_l, hip_r], axis=0),
            "hip_above_knee": (hips - knees) @ UP,
            "knee_ankle_ratio": np.abs(knee_gap) / np.abs(ankle_gap),
            "knee_forward": np.nanmax(knee_fwd, axis=0),
            "heel_lift": np.nanmax(heel, axis=0),
            "trunk_side_tilt": np.degrees(np.arctan2(np.sum(trunk * lateral, axis=1), trunk @ UP)),
            "shoulder_tilt": np.degrees(np.arctan2(shoulders @ UP, np.sum(shoulders * lateral, axis=1))),
            "trunk_forward_lean": np.degrees(np.arctan2(np.sum(trunk * forward, axis=1), trunk @ UP)),
        })
        if image is not None:
            features["hip_y_image"] = np.nanmean(image[:, [INDEX["left_hip"], INDEX["right_hip"]], 1], axis=1)
    return features


def repetition_features(features: pd.DataFrame, start: int, end: int) -> dict[str, float]:
    """Résumé d'une répétition (images start..end incluses), pour chaque variable de FEATURES :
    - bottom : valeur au point le plus bas du squat (angle du genou minimal) ; min, max ;
    - delta : bottom moins la valeur de départ (médiane des BASELINE_FRAMES premières images, personne debout) ;
    - maxdev : plus grand écart, en valeur absolue, à la valeur de départ pendant la répétition.
    delta et maxdev effacent la posture propre à chaque personne (écart des pieds, épaules penchées) :
    indispensables pour KNEES_INSIDE et TORSO_TO_SIDE (notebook M2.7)."""
    window = features.iloc[start:end + 1]
    if window["knee_angle"].notna().any():
        bottom = window.loc[window["knee_angle"].idxmin()]
    else:
        bottom = pd.Series(np.nan, index=window.columns)
    start_values = window.iloc[:BASELINE_FRAMES].median()
    out = {}
    for name in FEATURES:
        out[f"{name}_bottom"] = float(bottom[name])
        out[f"{name}_min"] = float(window[name].min())
        out[f"{name}_max"] = float(window[name].max())
        out[f"{name}_delta"] = float(bottom[name] - start_values[name])
        out[f"{name}_maxdev"] = float((window[name] - start_values[name]).abs().max())
    return out


@register(Exercise.SQUAT)
def analyze_squat(world: np.ndarray, image: np.ndarray, fps: float, model=None) -> list[Repetition]:
    """Comptage (creux de l'angle du genou, hauteur des hanches dans l'image), puis classification de chaque
    répétition. Sprints 1–2 (M2).

    world, image : tableaux bruts de pose.extract() (float32, (images, 33, 4), NaN sans personne) ; le module
    les nettoie lui-même (toolkit.clean). model : modèle squat-classifier@production chargé par analyze(),
    None tant qu'il n'y a pas de modèle entraîné.
    """
    raise NotImplementedError("Sprints 1–2 (M2)")
