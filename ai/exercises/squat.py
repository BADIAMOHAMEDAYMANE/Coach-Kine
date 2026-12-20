"""Module squat (propriétaire : M2). Codes d'erreur : data/catalogs/squat.csv (contrat C5).

Variables du squat (M2.7), calculées dans un repère du corps pour ne pas dépendre de la position de la caméra :
- axe latéral : hanche droite → hanche gauche, ramené à l'horizontale ;
- axe vertical : vers le haut (l'espace « world » de MediaPipe a y vers le bas) ;
- axe avant : perpendiculaire aux deux, orienté du talon vers la pointe du pied.
Les distances sont exprimées en longueurs de tronc (toolkit.normalize) : elles ne dépendent pas de la taille.

Comptage et baseline par règles (M2.8, réglés et mesurés sur REHAB26 : notebooks/M2.8_comptage.ipynb) :
- profondeur relative du squat : hauteur des hanches dans l'image, ramenée à l'amplitude propre à la vidéo
  (angle du genou en secours) ; machine à états à deux seuils (DEPTH_HIGH pour descendre, DEPTH_LOW pour remonter) ;
- tant qu'il n'y a pas de modèle (model=None) : une règle par code C5 sur sa variable de référence (RULES).
"""

import logging
import warnings

import numpy as np
import pandas as pd

from ai.core.analyze import register
from ai.core.toolkit import clean, joint_angle, normalize
from coach_contracts.analysis import Repetition
from coach_contracts.conventions import Exercise, RepLabel
from coach_contracts.keypoints import INDEX

logger = logging.getLogger(__name__)

# Points utilisés par le squat (noms C8) : analyze() s'en sert pour décider LOW_VISIBILITY (C4)
REQUIRED_POINTS = (
    "left_shoulder",
    "right_shoulder",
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
UP = np.array([0.0, -1.0, 0.0])  # y vers le bas dans l'espace « world »
FEATURES = [
    "knee_angle",
    "knee_angle_left",
    "knee_angle_right",
    "hip_angle",
    "hip_above_knee",
    "knee_ankle_ratio",
    "knee_forward",
    "heel_lift",
    "trunk_side_tilt",
    "shoulder_tilt",
    "trunk_forward_lean",
]
REP_STATS = ("bottom", "min", "max", "delta", "maxdev")
# Variables d'entrée du modèle squat-classifier (M2.11), dans cet ordre : clés de repetition_features
MODEL_FEATURES = tuple(f"{name}_{stat}" for name in FEATURES for stat in REP_STATS)
BASELINE_FRAMES = 5  # début de la répétition (debout) : posture de référence de la personne

# Comptage (M2.8). Profondeur 0 = debout, 1 = au plus bas de la vidéo (centiles 5 et 95 du signal : seuils relatifs)
DEPTH_HIGH = 0.30  # la répétition commence vraiment quand la profondeur dépasse 30 % de l'amplitude…
DEPTH_LOW = 0.15  # … et se termine quand elle repasse sous 15 % (deux seuils : pas de double comptage sur le bruit)
DEPTH_PERCENTILES = (5, 95)
MIN_HIP_AMPLITUDE = 0.03  # hanches immobiles (moins de 3 % de la hauteur de l'image) : pas de signal
MIN_KNEE_AMPLITUDE = 20.0  # genou presque immobile (degrés) : pas de signal
MIN_REP_S, MAX_REP_S = 1.0, 6.0  # durée d'une répétition dans REHAB26 : 1,1 à 5,9 s (M2.6)
EDGE_S = 1.0  # bornes repoussées jusqu'à la position la plus debout, à au plus 1 s du franchissement de DEPTH_LOW

# Baseline par règles (M2.8) : code C5 -> (variable de repetition_features, sens, seuil). Seuils réglés sur
# REHAB26 pour qu'au plus 2 % des squats corrects déclenchent chaque règle ; ordre du catalogue squat.csv.
RULES = {
    "SHALLOW_SQUAT": ("hip_angle_delta", ">", -39.502),  # la hanche se ferme de moins de 39,5°
    "KNEES_INSIDE": ("knee_ankle_ratio_delta", "<", -0.122),  # les genoux se rapprochent
    "KNEES_FORWARD": ("knee_forward_bottom", ">", 0.318),  # genou devant la pointe du pied (longueurs de tronc)
    "LIFTED_HEELS": ("heel_lift_max", ">", 0.214),  # talon au-dessus de la pointe du pied
    "TORSO_TO_SIDE": ("shoulder_tilt_maxdev", ">", 12.711),  # épaules penchées d'un côté ou de l'autre (°)
}
# Erreurs latérales : invisibles de profil (REHAB26, au-delà de 60° : KNEES_INSIDE jamais vu, TORSO_TO_SIDE 11 %
# de fausses alertes) ; leurs règles ne s'appliquent pas quand la personne est filmée de profil
LATERAL_CODES = ("KNEES_INSIDE", "TORSO_TO_SIDE")
PROFILE_VIEW_DEG = 60.0

# Modèle squat-classifier (M2.11, branché en M2.13) : une classe par répétition, dans cet ordre
CORRECT = "CORRECT"
CLASSES = (CORRECT, *RULES)
# Règle de décision (M2.15, avec M3 pour M3.14 : chaque exercice garde la sienne) : l'erreur la plus probable est
# annoncée dès que la probabilité de CORRECT passe sous le seuil du modèle. Le seuil dépend du modèle : train.py le
# choisit à chaque entraînement (le plus d'erreurs repérées avec au plus 15 % de fausses alertes sur REHAB26, chaque
# personne jugée sans elle) et le pose sur le modèle publié (attribut THRESHOLD_ATTRIBUTE, même nom que pour le
# bras, décision 0015) : il suit la version en production, y compris lors d'un retour en arrière.
# CONFIDENCE_THRESHOLD sert pour un modèle qui n'en porte pas (squat-classifier@1, publié avant M2.15) : celui
# choisi pour ce Random Forest par compare_rules (essai MLflow « rule_comparison »), vérifié sur la vidéo de
# calibration p1. Le module ne lit jamais MLflow.
DECISION_RULE = "p_correct"
CONFIDENCE_THRESHOLD = 0.10
THRESHOLD_ATTRIBUTE = "confidence_threshold_"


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
        knee_fwd = [
            np.sum((_p(pts, f"{s}_knee") - _p(pts, f"{s}_foot_index")) * forward, axis=1) for s in ("left", "right")
        ]
        shoulders = _p(pts, "left_shoulder") - _p(pts, "right_shoulder")
        heel = [(_p(pts, f"{s}_heel") - _p(pts, f"{s}_foot_index")) @ UP for s in ("left", "right")]
        features = pd.DataFrame(
            {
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
            }
        )
        if image is not None:
            features["hip_y_image"] = np.nanmean(image[:, [INDEX["left_hip"], INDEX["right_hip"]], 1], axis=1)
    return features


def estimated_view_angle(world: np.ndarray) -> float:
    """Angle de vue de la caméra estimé sur le squelette (points « world », de préférence nettoyés) : 0° = de face,
    90° = de profil. Écart médian de 6° avec l'angle réel des caméras de REHAB26 (M2.8). NaN si inconnu."""
    _, forward = body_axes(normalize(world))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        side, depth = abs(np.nanmedian(forward[:, 0])), abs(np.nanmedian(forward[:, 2]))
    return float(np.degrees(np.arctan2(side, depth)))


def repetition_features(
    features: pd.DataFrame, start: int, end: int, baseline_at_end: bool = False
) -> dict[str, float]:
    """Résumé d'une répétition (images start..end incluses), pour chaque variable de FEATURES :
    - bottom : valeur au point le plus bas du squat (angle du genou minimal) ; min, max ;
    - delta : bottom moins la valeur de départ (médiane des BASELINE_FRAMES premières images, personne debout) ;
    - maxdev : plus grand écart, en valeur absolue, à la valeur de départ pendant la répétition.
    delta et maxdev effacent la posture propre à chaque personne (écart des pieds, épaules penchées) :
    indispensables pour KNEES_INSIDE et TORSO_TO_SIDE (notebook M2.7).
    `baseline_at_end` : posture de référence prise sur les dernières images, pour une répétition qui ne commence
    pas debout (vidéo lancée pendant la descente, M2.8)."""
    window = features.iloc[start : end + 1]
    if window["knee_angle"].notna().any():
        bottom = window.loc[window["knee_angle"].idxmin()]
    else:
        bottom = pd.Series(np.nan, index=window.columns)
    reference = window.iloc[-BASELINE_FRAMES:] if baseline_at_end else window.iloc[:BASELINE_FRAMES]
    start_values = reference.median()
    out = {}
    for name in FEATURES:
        out[f"{name}_bottom"] = float(bottom[name])
        out[f"{name}_min"] = float(window[name].min())
        out[f"{name}_max"] = float(window[name].max())
        out[f"{name}_delta"] = float(bottom[name] - start_values[name])
        out[f"{name}_maxdev"] = float((window[name] - start_values[name]).abs().max())
    return out


def _relative(values: np.ndarray, min_amplitude: float, invert: bool = False) -> np.ndarray | None:
    """Signal ramené à l'amplitude de la vidéo : 0 au centile bas, 1 au centile haut (inversé si `invert`).
    None si le signal manque ou bouge moins que `min_amplitude` (personne immobile)."""
    series = pd.Series(values, dtype=float).interpolate(limit_area="inside")
    if series.notna().sum() < 2:
        return None
    low, high = np.nanpercentile(series, DEPTH_PERCENTILES)
    if high - low < min_amplitude:
        return None
    relative = (high - series) / (high - low) if invert else (series - low) / (high - low)
    return relative.to_numpy()


def depth_signal(features: pd.DataFrame) -> np.ndarray:
    """Profondeur relative du squat image par image (0 debout, 1 au plus bas ; NaN si inconnue).

    Hauteur des hanches dans l'image (`hip_y_image`) : signal le plus fiable, y compris de face (M2.8) ;
    l'angle du genou ne sert qu'en secours (points « image » absents ou hanches immobiles).
    """
    if "hip_y_image" in features:
        depth = _relative(features["hip_y_image"].to_numpy(), MIN_HIP_AMPLITUDE)
        if depth is not None:
            return depth
    depth = _relative(features["knee_angle"].to_numpy(), MIN_KNEE_AMPLITUDE, invert=True)
    return depth if depth is not None else np.full(len(features), np.nan)


def count_repetitions(
    depth: np.ndarray, fps: float, high: float = DEPTH_HIGH, low: float = DEPTH_LOW
) -> list[tuple[int, int]]:
    """Machine à états à deux seuils sur la profondeur : (première image, dernière image) de chaque répétition.

    DEBOUT -> BAS quand la profondeur atteint `high`, BAS -> DEBOUT quand elle repasse sous `low` ; les bornes sont
    ensuite repoussées jusqu'à la position debout la plus proche (au plus EDGE_S secondes, sans chevaucher la
    voisine). Une répétition de moins de MIN_REP_S est ignorée ; une de plus de MAX_REP_S est gardée et signalée.
    """
    cores, start, down = [], 0, False
    for i, value in enumerate(depth):
        if np.isnan(value):
            continue
        if not down and value >= high:
            down, start = True, i
            while start > 0 and depth[start - 1] > low:  # remonter jusqu'au franchissement de `low`
                start -= 1
        elif down and value <= low:
            down = False
            cores.append((start, i))

    edge = max(1, round(EDGE_S * fps))
    reps, previous_end = [], -1
    for k, (a, b) in enumerate(cores):
        before = max(previous_end + 1, a - edge)
        after = min(cores[k + 1][0] - 1 if k + 1 < len(cores) else len(depth) - 1, b + edge)
        a -= int(np.nanargmin(depth[before : a + 1][::-1]))  # minimum le plus proche du mouvement, en remontant
        b += int(np.nanargmin(depth[b : after + 1]))
        previous_end = b
        duration = (b - a + 1) / fps
        if duration < MIN_REP_S:
            continue
        if duration > MAX_REP_S:
            logger.warning("répétition de squat de %.1f s (plus de %.0f s) : gardée", duration, MAX_REP_S)
        reps.append((a, b))
    return reps


def rule_errors(summary: dict[str, float], profile: bool = False) -> list[str]:
    """Codes C5 déclenchés par la baseline par règles (RULES), dans l'ordre du catalogue ; valeur manquante : rien.
    De profil (`profile`), les règles des erreurs latérales (LATERAL_CODES) ne s'appliquent pas."""
    errors = []
    for code, (column, direction, threshold) in RULES.items():
        if profile and code in LATERAL_CODES:
            continue
        value = summary.get(column, np.nan)
        if np.isfinite(value) and (value > threshold if direction == ">" else value < threshold):
            errors.append(code)
    return errors


def classify(probabilities: pd.DataFrame, threshold: float | None = None) -> pd.Series:
    """Classe annoncée pour chaque répétition (une ligne de probabilités par répétition, colonnes CLASSES), règle
    DECISION_RULE : l'erreur la plus probable si la probabilité de CORRECT est strictement sous `threshold`, sinon
    CORRECT. Un seuil plus bas donne moins de fausses alertes mais laisse passer plus d'erreurs. None :
    CONFIDENCE_THRESHOLD, lu au moment de l'appel."""
    threshold = CONFIDENCE_THRESHOLD if threshold is None else threshold
    errors = probabilities.drop(columns=CORRECT)
    return errors.idxmax(axis=1).where(probabilities[CORRECT] < threshold, CORRECT)


def model_threshold(model) -> float:
    """Seuil de décision du modèle : celui que train.py a posé sur lui (THRESHOLD_ATTRIBUTE), sinon
    CONFIDENCE_THRESHOLD, lu au moment de l'appel (modèle publié avant M2.15, ou aucun modèle). ValueError si la
    valeur n'est pas un nombre de 0 (inclus) à 1 (exclu), comme pour le bras : la porte (contrôle de compatibilité)
    refuse un tel modèle avant sa mise en production."""
    value = getattr(model, THRESHOLD_ATTRIBUTE, None)
    if value is None:
        return CONFIDENCE_THRESHOLD
    threshold = float(value)
    if not 0.0 <= threshold < 1.0:
        raise ValueError(f"seuil de confiance du modèle hors de [0, 1) : {value!r}")
    return threshold


def repetition_summaries(
    world: np.ndarray, image: np.ndarray, fps: float
) -> tuple[list[tuple[int, int]], pd.DataFrame, bool]:
    """Ce que le module sait d'une vidéo, avant toute étiquette : bornes de chaque répétition (images), résumé de
    chacune (une ligne, colonnes MODEL_FEATURES) et vue de profil ou non. Tableaux bruts de pose.extract(), nettoyés
    ici (toolkit.clean)."""
    world = clean(world)
    features = squat_features(world, clean(image))
    depth = depth_signal(features)
    profile = estimated_view_angle(world) > PROFILE_VIEW_DEG
    bounds = count_repetitions(depth, fps)
    rows = [
        repetition_features(features, start, end, baseline_at_end=bool(depth[start] > DEPTH_LOW))
        for start, end in bounds
    ]
    return bounds, pd.DataFrame(rows, columns=list(MODEL_FEATURES)), profile


def model_probabilities(model, summaries: pd.DataFrame, profile: bool = False) -> pd.DataFrame:
    """Probabilité de chaque classe (colonnes CLASSES) pour chaque répétition, selon le modèle. Les variables sont
    passées dans l'ordre que le modèle a appris (feature_names_in_). De profil, les erreurs latérales sont retirées
    (probabilité 0), comme pour les règles : elles ne se voient pas."""
    columns = list(getattr(model, "feature_names_in_", MODEL_FEATURES))
    probabilities = pd.DataFrame(
        model.predict_proba(summaries[columns]), columns=list(model.classes_), index=summaries.index
    )
    probabilities = probabilities.reindex(columns=list(CLASSES), fill_value=0.0)
    if profile:
        probabilities[list(LATERAL_CODES)] = 0.0
    return probabilities


@register(Exercise.SQUAT)
def analyze_squat(world: np.ndarray, image: np.ndarray, fps: float, model=None) -> list[Repetition]:
    """Comptage (hauteur des hanches dans l'image, angle du genou en secours), puis étiquette de chaque répétition.

    world, image : tableaux bruts de pose.extract() (float32, (images, 33, 4), NaN sans personne) ; le module
    les nettoie lui-même (toolkit.clean).
    model : modèle squat-classifier@production chargé par analyze() (Sprint 3, M3) : un classifieur scikit-learn
    (predict_proba, classes_ parmi CLASSES, variables MODEL_FEATURES), comme celui de M2.11. L'étiquette vient du
    modèle (classify au seuil du modèle, model_threshold) ; sans modèle (None), de la baseline par règles (RULES). Le
    comptage est le même dans les deux cas.
    Répétitions au format C4 : index 1..n dans l'ordre, temps arrondis au dixième de seconde, angle clé = angle
    du genou au plus bas.
    """
    bounds, summaries, profile = repetition_summaries(world, image, fps)
    if model is not None and len(summaries):
        labels = classify(model_probabilities(model, summaries, profile), model_threshold(model))
        all_errors = [[] if label == CORRECT else [label] for label in labels]
    else:
        all_errors = [rule_errors(summary, profile=profile) for summary in summaries.to_dict("records")]
    reps = []
    for index, ((start, end), summary, errors) in enumerate(
        zip(bounds, summaries.to_dict("records"), all_errors, strict=True), start=1
    ):
        knee = summary["knee_angle_bottom"]
        reps.append(
            Repetition(
                index=index,
                start_s=round(start / fps, 1),
                end_s=round((end + 1) / fps, 1),
                label=RepLabel.INCORRECT if errors else RepLabel.CORRECT,
                errors=errors,
                key_angle_deg=round(float(np.clip(knee, 0, 180)), 1) if np.isfinite(knee) else None,
            )
        )
    return reps
