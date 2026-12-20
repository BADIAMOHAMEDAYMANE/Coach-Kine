"""Module abduction du bras (propriétaire : M3). Codes d'erreur : data/catalogs/arm_abduction.csv (contrat C5).

Variables du bras droit (M3.7), calculées dans un repère du corps pour ne pas dépendre de la position de la caméra :
- axe du tronc : milieu des hanches → milieu des épaules (vers le haut) ;
- axe latéral : hanche droite → hanche gauche, rendu perpendiculaire à l'axe du tronc ;
- axe avant : perpendiculaire aux deux, du côté du nez (le nez est devant les oreilles).
Les variables de l'espace « world » sont des angles : elles ne dépendent ni de la taille de la personne ni de sa
distance à la caméra. Exceptions : l'écart oreille / épaule et l'inclinaison des épaules se mesurent dans l'image
(points « image »), où l'épaule qui remonte se voit bien mieux que dans l'espace « world » (REHAB26, notebook M3.7) ;
ils sont divisés par la hauteur du tronc dans l'image. M3.10 ajoute l'inclinaison des épaules et le décalage de la
tête, qui séparent l'épaule qui remonte de la tête qui penche (les deux rapprochent l'oreille de l'épaule).
Mesure sur REHAB26 : ai/training/arm_abduction/notebooks/M3.7_variables_bras.ipynb.

Comptage et baseline par règles (M3.8, réglés et mesurés sur REHAB26 : notebooks/M3.8_comptage_bras.ipynb) :
- un pic de l'angle bras / tronc par répétition, sur l'angle ramené à l'amplitude propre à la vidéo ; les bornes sont
  les dernières images au repos avant et après le pic ;
- sans modèle (model=None) : une règle par code C5 sur sa variable de référence (RULES).

Modèle (M3.10, entraîné sur REHAB26 : ai/training/arm_abduction/model.py) : un Random Forest lit MODEL_FEATURES, les
variables résumées de la répétition et l'angle de vue signé estimé sur toute la vidéo (signed_view_angle), rien qui
dépende des autres répétitions de la vidéo. Branché en M3.12 : quand analyze() le passe au module, il donne
l'étiquette de chaque répétition (classify), comme pour le squat (M2.13) ; le comptage ne change pas.
"""

import logging
import warnings

import numpy as np
import pandas as pd
from scipy.signal import find_peaks  # installé avec scikit-learn

from ai.core.analyze import register
from ai.core.toolkit import clean, joint_angle
from coach_contracts.analysis import Repetition
from coach_contracts.conventions import Exercise, RepLabel
from coach_contracts.keypoints import INDEX

logger = logging.getLogger(__name__)

# Points utilisés pour le bras droit (noms C8) : analyze() s'en sert pour décider LOW_VISIBILITY (décision 0008).
# Ce sont exactement les points lus par les variables (M3.7) : oreilles (HEAD_TO_SIDE, ELEVATED_SHOULDER ; le nez
# oriente l'axe avant), épaules et hanches (axes du corps, hauteur du tronc), coude et poignet droits (angle
# bras / tronc, BENT_ARM, ARM_FORWARD).
REQUIRED_POINTS = (
    "nose",
    "left_ear",
    "right_ear",
    "left_shoulder",
    "right_shoulder",
    "right_elbow",
    "right_wrist",
    "left_hip",
    "right_hip",
)
FEATURES = [
    "arm_trunk_angle",
    "elbow_angle",
    "arm_forward",
    "ear_shoulder_gap",
    "head_tilt",
    "shoulder_tilt",
    "head_offset",
]
REP_STATS = ("peak", "min", "max", "delta", "maxdev")
BASELINE_FRAMES = 5  # début de la répétition (bras le long du corps) : posture de référence de la personne
SUMMARY_COLUMNS = [f"{name}_{stat}" for name in FEATURES for stat in REP_STATS]  # résumé d'une répétition
# Entrées du modèle du bras (M3.10) : résumé de la répétition et angle de vue signé de la vidéo, calculés de la même
# façon à l'entraînement (REHAB26) et sur une vidéo de patient
MODEL_FEATURES = [*SUMMARY_COLUMNS, "view_angle_estimated"]

# Comptage (M3.8). Niveau du bras : angle bras / tronc ramené à l'amplitude de la vidéo, 0 au repos et 1 au plus haut
# (centiles 5 et 95 : seuils relatifs, valables aussi pour un patient qui lève peu le bras)
PEAK_HEIGHT = 0.40  # une répétition monte au moins à 40 % de l'amplitude…
PEAK_PROMINENCE = 0.35  # … et redescend d'au moins 35 % de part et d'autre du pic (sinon, même répétition)
REST_LEVEL = 0.15  # bornes : dernières images sous 15 % de l'amplitude avant et après le pic
LEVEL_PERCENTILES = (5, 95)
MIN_ARM_AMPLITUDE = 30.0  # bras qui bouge de moins de 30° : aucune répétition
MIN_REP_S, MAX_REP_S = 1.0, 8.0  # durée d'une répétition dans REHAB26 : 1,8 à 7,5 s
EDGE_S = 1.0  # bornes repoussées jusqu'à l'image la plus basse, à au plus 1 s de la sortie du repos

# Baseline par règles (M3.8) : code C5 -> (variable de repetition_features, sens, seuil). Seuils réglés sur REHAB26
# pour qu'au plus 2 % des répétitions correctes déclenchent chaque règle, comme pour le squat (M2.8) ; ordre du
# catalogue arm_abduction.csv. Les variables sont celles de référence de M3.7.
RULES = {
    "LOW_ABDUCTION": ("arm_trunk_angle_peak", "<", 115.149),  # sommet de l'angle bras / tronc sous 115°
    "ARM_FORWARD": ("arm_forward_max", ">", 39.501),  # bras à plus de 39,5° en avant du plan du corps
    "BENT_ARM": ("elbow_angle_min", "<", 70.269),  # coude fermé à moins de 70°
    "ELEVATED_SHOULDER": ("ear_shoulder_gap_min", "<", 0.221),  # oreille à moins de 0,22 tronc de l'épaule
    "HEAD_TO_SIDE": ("head_tilt_peak", ">", 9.668),  # tête penchée de plus de 9,7° au sommet
}
# Erreurs de côté : invisibles de profil (REHAB26, au-delà de 60° : AUC 0,61 et 0,64) ; leurs règles ne s'appliquent
# pas quand la personne est filmée de profil
SIDE_CODES = ("ELEVATED_SHOULDER", "HEAD_TO_SIDE")
PROFILE_VIEW_DEG = 60.0

# Modèle arm-abduction-classifier (M3.10, branché en M3.12) : une classe par répétition, dans cet ordre
CORRECT = "CORRECT"
CLASSES = (CORRECT, *RULES)
# Une erreur n'est annoncée que si sa probabilité dépasse ce seuil (et celle de CORRECT). 0 : classe la plus probable,
# comme évalué en M3.10 ; un seuil plus haut donne moins de fausses alertes mais laisse passer plus d'erreurs. Choisi
# au Sprint 3 (model.py --calibration, README du bras) : 0 garde le meilleur F1 sur REHAB26 et les 12 erreurs de la
# calibration (p1), annoncées avec une probabilité de 0,33 à 0,52 : à 0,35, l'une d'elles ne le serait déjà plus.
CONFIDENCE_THRESHOLD = 0.0
# Seuil rangé avec le modèle (M3.15, fiche 0015) : attribut posé sur le modèle avant sa publication. Il l'emporte
# sur CONFIDENCE_THRESHOLD, qui sert aux modèles sans cet attribut (arm-abduction-classifier@1) : revenir à une
# ancienne version remet aussi son seuil.
THRESHOLD_ATTRIBUTE = "confidence_threshold_"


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
    | shoulder_tilt | ELEVATED_SHOULDER | épaule droite plus haute que la gauche, dans l'image (en troncs) |
    | head_offset | HEAD_TO_SIDE | nez à droite du milieu des épaules (en largeurs d'épaules, > 0 : vers le bras) |

    arm_trunk_angle sert aussi au comptage des répétitions (M3.8). ear_shoulder_gap diminue quand l'épaule remonte
    vers l'oreille, mais aussi quand la tête penche vers elle : shoulder_tilt (épaules seules) et head_offset (tête
    seule) départagent les deux erreurs (M3.10). Les variables de l'image sont divisées par la hauteur médiane du
    tronc dans l'image (verticale seule : indépendantes du format de la vidéo). Une image où un point utile manque
    donne NaN pour les variables qui le lisent, sans exception.
    """
    up, lateral, forward = body_frame(world)
    shoulder, elbow, wrist = (_p(world, f"right_{joint}") for joint in ("shoulder", "elbow", "wrist"))
    upper_arm = _unit(elbow - shoulder)
    ears = _p(world, "left_ear") - _p(world, "right_ear")
    shoulder_width = np.linalg.norm(_p(world, "left_shoulder") - shoulder, axis=-1)
    with np.errstate(invalid="ignore", divide="ignore"), warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        hips_y = _mid(image, "left_hip", "right_hip")[:, 1]
        torso = np.nanmedian(hips_y - _mid(image, "left_shoulder", "right_shoulder")[:, 1])  # y vers le bas
        scale = torso if torso > 0 else np.nan
        gap = (_p(image, "right_shoulder")[:, 1] - _p(image, "right_ear")[:, 1]) / scale
        tilt = (_p(image, "left_shoulder")[:, 1] - _p(image, "right_shoulder")[:, 1]) / scale
        offset = -_dot(_p(world, "nose") - _mid(world, "left_shoulder", "right_shoulder"), lateral) / shoulder_width
        return pd.DataFrame(
            {
                "arm_trunk_angle": np.degrees(np.arccos(np.clip(_dot(upper_arm, -up), -1.0, 1.0))),
                "elbow_angle": joint_angle(shoulder, elbow, wrist),
                "arm_forward": np.degrees(np.arcsin(np.clip(_dot(upper_arm, forward), -1.0, 1.0))),
                "ear_shoulder_gap": gap,
                "head_tilt": np.degrees(np.arctan2(_dot(ears, up), _dot(ears, lateral))),
                "shoulder_tilt": tilt,
                "head_offset": offset,
            }
        )


def repetition_features(features: pd.DataFrame, start: int, end: int) -> dict[str, float]:
    """Résumé d'une répétition (images start..end incluses), pour chaque variable de FEATURES :
    - peak : valeur au sommet du mouvement (angle bras / tronc maximal) ; min, max ;
    - delta : peak moins la valeur de départ (médiane des BASELINE_FRAMES premières images, bras le long du corps) ;
    - maxdev : plus grand écart, en valeur absolue, à la valeur de départ pendant la répétition.
    delta et maxdev effacent la posture propre à chaque personne (épaules ou tête un peu penchées au repos)."""
    window = features.iloc[start : end + 1]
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


def estimated_view_angle(world: np.ndarray) -> float:
    """Angle de vue de la caméra estimé sur le squelette (points « world », de préférence nettoyés) : 0° = de face,
    90° = de profil, d'après l'axe avant du repère du corps. Écart médian de 6,5° avec l'angle réel des caméras de
    REHAB26 (M3.8). NaN si inconnu."""
    forward = body_frame(world)[2]
    with warnings.catch_warnings():  # personne absente de toute la séquence : médiane vide, NaN
        warnings.simplefilter("ignore", RuntimeWarning)
        across, along = np.abs(np.nanmedian(forward[:, [0, 2]], axis=0))
    return float(np.degrees(np.arctan2(across, along)))


def signed_view_angle(world: np.ndarray) -> float:
    """Angle de vue signé, estimé sur le squelette (points « world », de préférence nettoyés) : comme
    estimated_view_angle (0° de face, 90° de profil), positif quand la caméra est du côté droit de la personne (celui
    du bras qui bouge), négatif du côté gauche. Même convention que l'angle des caméras de REHAB26 (M3.7) : bon côté
    sur 100 % des blocs filmés de biais, écart médian de 5,7° (M3.9). Entrée du modèle (M3.10). NaN si inconnu."""
    forward = body_frame(world)[2]
    with warnings.catch_warnings():  # personne absente de toute la séquence : médiane vide, NaN
        warnings.simplefilter("ignore", RuntimeWarning)
        across, along = np.nanmedian(forward[:, [0, 2]], axis=0)  # x vers la gauche de la personne (C8)
    return float(np.degrees(np.arctan2(across, abs(along))))


def arm_level(angle: np.ndarray) -> np.ndarray | None:
    """Niveau du bras image par image : angle bras / tronc ramené à l'amplitude de la vidéo (0 au repos, 1 au plus
    haut, centiles LEVEL_PERCENTILES). Les trous entre deux valeurs connues sont interpolés ; le bras invisible au début
    ou à la fin compte comme au repos. None si le bras bouge de moins de MIN_ARM_AMPLITUDE degrés."""
    series = pd.Series(angle, dtype=float).interpolate(limit_area="inside")
    if series.notna().sum() < 2:
        return None
    rest, top = np.nanpercentile(series, LEVEL_PERCENTILES)
    if top - rest < MIN_ARM_AMPLITUDE:
        return None
    return ((series - rest) / (top - rest)).fillna(0.0).to_numpy()


def _merge_shallow_dips(level: np.ndarray, peaks: np.ndarray, prominence: float) -> list[int]:
    """Deux pics voisins entre lesquels le bras ne redescend pas d'au moins `prominence` sous le plus bas des deux ne
    font qu'une répétition : on garde le plus haut (tremblements au sommet, bras qui fléchit pendant le maintien)."""
    kept: list[int] = []
    for peak in map(int, peaks):
        if kept and level[kept[-1] : peak + 1].min() > min(level[kept[-1]], level[peak]) - prominence:
            if level[peak] > level[kept[-1]]:
                kept[-1] = peak
            continue
        kept.append(peak)
    return kept


def _rest_before(level: np.ndarray, peak: int, first: int, edge: int) -> int:
    """Début d'une répétition : en remontant depuis le pic, dernière image au repos (sous REST_LEVEL), puis l'image la
    plus basse à au plus `edge` images avant elle, sans remonter avant `first`."""
    i = peak
    while i > first and level[i - 1] > REST_LEVEL:
        i -= 1
    before = level[max(first, i - edge) : i + 1]
    return i - int(np.argmin(before[::-1]))  # à valeur égale, l'image la plus proche du mouvement


def _rest_after(level: np.ndarray, peak: int, last: int, edge: int) -> int:
    """Fin d'une répétition : même règle que _rest_before, après le pic, sans dépasser `last`."""
    i = peak
    while i < last and level[i + 1] > REST_LEVEL:
        i += 1
    return i + int(np.argmin(level[i : min(last, i + edge) + 1]))


def count_repetitions(
    angle: np.ndarray, fps: float, height: float = PEAK_HEIGHT, prominence: float = PEAK_PROMINENCE
) -> list[tuple[int, int]]:
    """Une répétition par pic de l'angle bras / tronc : (première image, dernière image) de chaque répétition.

    Un pic compte s'il monte à `height` du niveau du bras et s'il dépasse d'au moins `prominence` les creux qui
    l'entourent (deux pics sans vraie redescente entre eux font une seule répétition). Une répétition de moins de
    MIN_REP_S est ignorée ; une de plus de MAX_REP_S est gardée et signalée dans les journaux.
    """
    level = arm_level(angle)
    if level is None:
        return []
    peaks, _ = find_peaks(level, height=height, distance=max(1, round(MIN_REP_S * fps)))
    peaks = _merge_shallow_dips(level, peaks, prominence)
    edge = max(1, round(EDGE_S * fps))
    reps, previous_end = [], -1
    for k, peak in enumerate(peaks):
        following = peaks[k + 1] if k + 1 < len(peaks) else len(level)
        start = _rest_before(level, peak, previous_end + 1, edge)
        end = _rest_after(level, peak, following - 1, edge)
        duration = (end - start + 1) / fps
        if duration < MIN_REP_S:
            continue
        if duration > MAX_REP_S:
            logger.warning("répétition du bras de %.1f s (plus de %.0f s) : gardée", duration, MAX_REP_S)
        reps.append((start, end))
        previous_end = end
    return reps


def rule_errors(
    summary: dict[str, float], profile: bool = False, rules: dict[str, tuple[str, str, float]] | None = None
) -> list[str]:
    """Codes C5 déclenchés par la baseline par règles (`rules`, RULES par défaut), dans l'ordre du catalogue ; valeur
    manquante : rien. De profil (`profile`), les règles des erreurs de côté (SIDE_CODES) ne s'appliquent pas."""
    codes = []
    for code, (column, direction, threshold) in (RULES if rules is None else rules).items():
        value = summary.get(column, np.nan)
        if (profile and code in SIDE_CODES) or not np.isfinite(value):
            continue
        if (value < threshold) if direction == "<" else (value > threshold):
            codes.append(code)
    return codes


def repetition_summaries(
    world: np.ndarray, image: np.ndarray, fps: float
) -> tuple[list[tuple[int, int]], pd.DataFrame, float]:
    """Ce que le module sait d'une vidéo avant toute étiquette : bornes de chaque répétition (images), entrées du
    modèle pour chacune (une ligne, colonnes MODEL_FEATURES : résumé de la répétition et angle de vue signé de toute
    la vidéo) et cet angle de vue. Tableaux bruts de pose.extract(), nettoyés ici (toolkit.clean) ; mêmes entrées
    qu'à l'entraînement (dataset.feature_table)."""
    world = clean(world)
    features = arm_features(world, clean(image))
    view = signed_view_angle(world)
    bounds = count_repetitions(features["arm_trunk_angle"].to_numpy(), fps)
    rows = [{**repetition_features(features, start, end), "view_angle_estimated": view} for start, end in bounds]
    return bounds, pd.DataFrame(rows, columns=MODEL_FEATURES), view


def model_probabilities(model, inputs: pd.DataFrame, profile: bool = False) -> pd.DataFrame:
    """Probabilité de chaque classe (colonnes CLASSES) pour chaque répétition, selon le modèle, qui reçoit les
    variables dans l'ordre où il les a apprises (feature_names_in_). De profil, les erreurs de côté (SIDE_CODES) sont
    retirées (probabilité 0), comme pour les règles : elles ne se voient pas."""
    order = list(getattr(model, "feature_names_in_", MODEL_FEATURES))
    proba = pd.DataFrame(model.predict_proba(inputs[order]), columns=list(model.classes_), index=inputs.index)
    proba = proba.reindex(columns=list(CLASSES), fill_value=0.0)
    if profile:
        proba[list(SIDE_CODES)] = 0.0
    return proba


def model_threshold(model) -> float | None:
    """Seuil de confiance rangé avec le modèle (attribut THRESHOLD_ATTRIBUTE, M3.15), None s'il n'en a pas :
    classify prend alors CONFIDENCE_THRESHOLD. ValueError si la valeur n'est pas un nombre de 0 (inclus) à 1
    (exclu) : la porte du bras (contrôle de compatibilité) refuse un tel modèle avant sa mise en production."""
    value = getattr(model, THRESHOLD_ATTRIBUTE, None)
    if value is None:
        return None
    threshold = float(value)
    if not 0.0 <= threshold < 1.0:
        raise ValueError(f"seuil de confiance du modèle hors de [0, 1) : {value!r}")
    return threshold


def classify(probabilities: pd.DataFrame, threshold: float | None = None) -> pd.Series:
    """Classe annoncée pour chaque répétition (une ligne de probabilités par répétition, colonnes CLASSES) : l'erreur
    la plus probable si sa probabilité dépasse `threshold` et celle de CORRECT, sinon CORRECT. Règle du bras, gardée
    en M3.14 (décision 0015) ; le squat passe à un seuil sur P(CORRECT) (M2.15). threshold = 0 : classe la plus
    probable ; None : CONFIDENCE_THRESHOLD, lu au moment de l'appel."""
    threshold = CONFIDENCE_THRESHOLD if threshold is None else threshold
    errors = probabilities.drop(columns=CORRECT)
    best, confidence = errors.idxmax(axis=1), errors.max(axis=1)
    return best.where((confidence > threshold) & (confidence > probabilities[CORRECT]), CORRECT)


@register(Exercise.ARM_ABDUCTION)
def analyze_arm_abduction(world: np.ndarray, image: np.ndarray, fps: float, model=None) -> list[Repetition]:
    """Comptage (un pic de l'angle bras / tronc par répétition), puis étiquette de chaque répétition.

    world, image : tableaux bruts de pose.extract() (float32, (images, 33, 4), NaN sans personne) ; le module les
    nettoie lui-même (toolkit.clean).
    model : modèle arm-abduction-classifier@production chargé par analyze() (Sprint 3) : un classifieur scikit-learn
    (predict_proba, classes_ parmi CLASSES, variables MODEL_FEATURES), comme celui de M3.10. L'étiquette vient du
    modèle (classify, avec le seuil rangé dans le modèle, sinon CONFIDENCE_THRESHOLD) ; sans modèle (None), de la
    baseline par règles (RULES). Le comptage est le même dans les deux cas et, de profil, aucune erreur de côté
    n'est annoncée.
    Répétitions au format C4 : index 1..n dans l'ordre, temps arrondis au dixième de seconde, angle clé = angle
    bras / tronc au sommet du mouvement.
    """
    bounds, inputs, view = repetition_summaries(world, image, fps)
    profile = abs(view) > PROFILE_VIEW_DEG
    summaries = inputs.to_dict("records")
    if model is not None and summaries:
        labels = classify(model_probabilities(model, inputs, profile), model_threshold(model))
        all_errors = [[] if label == CORRECT else [label] for label in labels]
    else:
        all_errors = [rule_errors(summary, profile=profile) for summary in summaries]
    reps = []
    for index, ((start, end), summary, errors) in enumerate(zip(bounds, summaries, all_errors, strict=True), start=1):
        peak = summary["arm_trunk_angle_peak"]
        reps.append(
            Repetition(
                index=index,
                start_s=round(start / fps, 1),
                end_s=round((end + 1) / fps, 1),
                label=RepLabel.INCORRECT if errors else RepLabel.CORRECT,
                errors=errors,
                key_angle_deg=round(float(np.clip(peak, 0, 180)), 1) if np.isfinite(peak) else None,
            )
        )
    return reps
