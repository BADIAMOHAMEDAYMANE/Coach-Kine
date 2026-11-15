"""Module abduction du bras (propriétaire : M3). Codes d'erreur : data/catalogs/arm_abduction.csv (contrat C5).

Variables du bras droit (M3.7), calculées dans un repère du corps pour ne pas dépendre de la position de la caméra :
- axe du tronc : milieu des hanches → milieu des épaules (vers le haut) ;
- axe latéral : hanche droite → hanche gauche, rendu perpendiculaire à l'axe du tronc ;
- axe avant : perpendiculaire aux deux, du côté du nez (le nez est devant les oreilles).
Les variables de l'espace « world » sont des angles : elles ne dépendent ni de la taille de la personne ni de sa
distance à la caméra. Seule exception : l'écart oreille / épaule se mesure dans l'image (points « image »), où
l'épaule qui remonte se voit bien mieux que dans l'espace « world » (REHAB26, notebook M3.7) ; il est divisé par
la hauteur du tronc dans l'image.
Mesure sur REHAB26 : ai/training/arm_abduction/notebooks/M3.7_variables_bras.ipynb.
"""

import warnings

import numpy as np
import pandas as pd

from ai.core.analyze import register
from ai.core.toolkit import joint_angle
from coach_contracts.analysis import Repetition
from coach_contracts.conventions import Exercise
from coach_contracts.keypoints import INDEX

# Points utilisés pour le bras droit (noms C8) : analyze() s'en sert pour décider LOW_VISIBILITY (décision 0008).
# Ce sont exactement les points lus par les variables (M3.7) : oreilles (HEAD_TO_SIDE, ELEVATED_SHOULDER ; le nez
# oriente l'axe avant), épaules et hanches (axes du corps, hauteur du tronc), coude et poignet droits (angle
# bras / tronc, BENT_ARM, ARM_FORWARD).
REQUIRED_POINTS = (
    "nose", "left_ear", "right_ear", "left_shoulder", "right_shoulder", "right_elbow", "right_wrist",
    "left_hip", "right_hip",
)
FEATURES = ["arm_trunk_angle", "elbow_angle", "arm_forward", "ear_shoulder_gap", "head_tilt"]
REP_STATS = ("peak", "min", "max", "delta", "maxdev")
BASELINE_FRAMES = 5  # début de la répétition (bras le long du corps) : posture de référence de la personne


def _p(points: np.ndarray, name: str) -> np.ndarray:
    return points[:, INDEX[name], :3].astype(np.float64)


def _mid(points: np.ndarray, left: str, right: str) -> np.ndarray:
    return (_p(points, left) + _p(points, right)) / 2


def _dot(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    return np.sum(a * b, axis=-1)


def _unit(v: np.ndarray) -> np.ndarray:
    with np.errstate(invalid="ignore", divide="ignore"):
        return v / np.linalg.norm(v, axis=-1, keepdims=True)


def body_frame(points: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Repère du corps image par image : axe du tronc (vers le haut), axe latéral (vers la gauche de la personne) et
    axe avant ; vecteurs unitaires de forme (images, 3), NaN sur une image où un point manque.

    L'axe avant est le produit vectoriel latéral × tronc, retourné s'il pointe en moyenne vers l'arrière de la tête
    (nez derrière les oreilles) : garde-fou contre une inversion gauche / droite, par exemple une vidéo en miroir.
    """
    up = _unit(_mid(points, "left_shoulder", "right_shoulder") - _mid(points, "left_hip", "right_hip"))
    lateral = _p(points, "left_hip") - _p(points, "right_hip")
    lateral = _unit(lateral - _dot(lateral, up)[:, None] * up)
    forward = np.cross(lateral, up)
    with warnings.catch_warnings():  # tête absente de toute la séquence : moyenne vide, pas de retournement
        warnings.simplefilter("ignore", RuntimeWarning)
        nose_ahead = np.nanmean(_dot(_p(points, "nose") - _mid(points, "left_ear", "right_ear"), forward))
    if nose_ahead < 0:
        forward = -forward
    return up, lateral, forward


def arm_features(world: np.ndarray, image: np.ndarray) -> pd.DataFrame:
    """Variables du bras droit image par image, à partir des points « world » et « image » (de préférence nettoyés
    par clean()).

    | Variable | Erreur visée | Lecture |
    |---|---|---|
    | arm_trunk_angle | LOW_ABDUCTION | angle bras (épaule → coude) / tronc : 0° = le long du corps, 180° = vertical |
    | elbow_angle | BENT_ARM | angle épaule → coude → poignet, 180° = bras tendu |
    | arm_forward | ARM_FORWARD | élévation du bras en avant du plan du corps (°, > 0 : vers l'avant) |
    | ear_shoulder_gap | ELEVATED_SHOULDER | oreille droite au-dessus de l'épaule droite, dans l'image (en troncs) |
    | head_tilt | HEAD_TO_SIDE | inclinaison de la ligne des oreilles (°, > 0 : tête penchée vers la droite) |

    arm_trunk_angle sert aussi au comptage des répétitions (M3.8). ear_shoulder_gap diminue quand l'épaule remonte
    vers l'oreille ; il est divisé par la hauteur médiane du tronc dans l'image (verticale seule : indépendant du
    format de la vidéo). Une image où un point utile manque donne NaN pour les variables qui le lisent, sans
    exception.
    """
    up, lateral, forward = body_frame(world)
    shoulder, elbow, wrist = (_p(world, f"right_{joint}") for joint in ("shoulder", "elbow", "wrist"))
    upper_arm = _unit(elbow - shoulder)
    ears = _p(world, "left_ear") - _p(world, "right_ear")
    with np.errstate(invalid="ignore", divide="ignore"), warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        hips_y = _mid(image, "left_hip", "right_hip")[:, 1]
        torso = np.nanmedian(hips_y - _mid(image, "left_shoulder", "right_shoulder")[:, 1])  # y vers le bas
        gap = (_p(image, "right_shoulder")[:, 1] - _p(image, "right_ear")[:, 1]) / (torso if torso > 0 else np.nan)
        return pd.DataFrame({
            "arm_trunk_angle": np.degrees(np.arccos(np.clip(_dot(upper_arm, -up), -1.0, 1.0))),
            "elbow_angle": joint_angle(shoulder, elbow, wrist),
            "arm_forward": np.degrees(np.arcsin(np.clip(_dot(upper_arm, forward), -1.0, 1.0))),
            "ear_shoulder_gap": gap,
            "head_tilt": np.degrees(np.arctan2(_dot(ears, up), _dot(ears, lateral))),
        })


def repetition_features(features: pd.DataFrame, start: int, end: int) -> dict[str, float]:
    """Résumé d'une répétition (images start..end incluses), pour chaque variable de FEATURES :
    - peak : valeur au sommet du mouvement (angle bras / tronc maximal) ; min, max ;
    - delta : peak moins la valeur de départ (médiane des BASELINE_FRAMES premières images, bras le long du corps) ;
    - maxdev : plus grand écart, en valeur absolue, à la valeur de départ pendant la répétition.
    delta et maxdev effacent la posture propre à chaque personne (épaules ou tête un peu penchées au repos)."""
    window = features.iloc[start:end + 1]
    if window["arm_trunk_angle"].notna().any():
        peak = window.loc[window["arm_trunk_angle"].idxmax()]
    else:
        peak = pd.Series(np.nan, index=window.columns)
    start_values = window.iloc[:BASELINE_FRAMES].median()
    out = {}
    for name in FEATURES:
        out[f"{name}_peak"] = float(peak[name])
        out[f"{name}_min"] = float(window[name].min())
        out[f"{name}_max"] = float(window[name].max())
        out[f"{name}_delta"] = float(peak[name] - start_values[name])
        out[f"{name}_maxdev"] = float((window[name] - start_values[name]).abs().max())
    return out


@register(Exercise.ARM_ABDUCTION)
def analyze_arm_abduction(world: np.ndarray, image: np.ndarray, fps: float, model=None) -> list[Repetition]:
    """Comptage (pic de l'angle bras / tronc), puis classification de chaque répétition. Sprints 1–2 (M3).

    world, image : tableaux bruts de pose.extract() (float32, (images, 33, 4), NaN sans personne) ; le module
    les nettoie lui-même (toolkit.clean). model : modèle arm-abduction-classifier@production chargé par analyze(),
    None tant qu'il n'y a pas de modèle entraîné.
    """
    raise NotImplementedError("Sprints 1–2 (M3)")
