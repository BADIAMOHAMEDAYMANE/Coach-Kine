"""Boîte à outils IA commune (contrat C8, propriétaires : M2 + M3). Signatures figées à J2.

Toutes les fonctions partagées entre le squat et le bras vivent ici, pour que les deux
modèles soient préparés et évalués de la même façon. Les points clés suivent le contrat C8 :
float32 (images, 33, 4) = x, y, z, visibilité ; une image ou un point absent vaut NaN, jamais 0.
"""

import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import GroupKFold

from coach_contracts.conventions import Exercise, RepLabel
from coach_contracts.keypoints import INDEX

# Numéro de l'exercice dans REHAB26 (dossier mediapipe/ex<N>, colonne exercise_id de Segmentation.csv)
REHAB26_EXERCISE_ID = {Exercise.SQUAT: 6, Exercise.ARM_ABDUCTION: 1}
REHAB26_CAMERAS = (1, 2, 3)
_FILE_SUFFIX = {"world": "3d", "image": "2d"}
REPETITION_COLUMNS = ["seq", "person", "cam", "view", "rep", "start", "end", "label", "errors"]


def load_rehab26(exercise: str, datasets_dir: str, space: str = "world") -> tuple[list[np.ndarray], pd.DataFrame]:
    """Charge les séquences MediaPipe et les répétitions annotées de REHAB26 pour un exercice.

    Renvoie (séquences, répétitions) :
    - séquences : une séquence par personne et par caméra, au format C8 (float32, NaN au lieu des
      images codées 0 dans REHAB26) ; space="world" lit les fichiers *_3d.npy, "image" les *_2d.npy ;
    - répétitions : une ligne par répétition et par caméra, colonnes REPETITION_COLUMNS ; `seq` est
      la position de la séquence dans la liste, `start` et `end` des numéros d'image (inclus),
      `view` l'orientation de la personne (°), `errors` les codes du catalogue C5 (sans « ERR_ »).
    """
    if space not in _FILE_SUFFIX:
        raise ValueError(f"espace inconnu : {space!r}, attendu l'un de {tuple(_FILE_SUFFIX)}")
    exercise_id = REHAB26_EXERCISE_ID[Exercise(exercise)]
    root = Path(datasets_dir) / "rehab26"
    segmentation = pd.read_csv(root / "Segmentation.csv", sep=";")
    segmentation = segmentation[segmentation["exercise_id"] == exercise_id]

    sequences, rows = [], []
    for person, reps in segmentation.groupby("person", sort=True):
        for cam in REHAB26_CAMERAS:
            name = f"ex{exercise_id}_{person}_cam{cam}_{_FILE_SUFFIX[space]}.npy"
            path = root / "mediapipe" / f"ex{exercise_id}" / name
            if not path.exists():
                continue
            points = np.load(path).astype(np.float32)
            points[np.all(points[..., :3] == 0, axis=(1, 2))] = np.nan  # image sans personne : NaN (C8)
            seq = len(sequences)
            sequences.append(points)
            for rep in reps.sort_values("first_frame").itertuples():
                correct = rep.correctness_score == 1
                rows.append(
                    {
                        "seq": seq,
                        "person": person,
                        "cam": cam,
                        "view": int(rep.person_orientation),
                        "rep": int(rep.repetition_number),
                        "start": int(rep.first_frame),
                        "end": int(rep.last_frame),
                        "label": (RepLabel.CORRECT if correct else RepLabel.INCORRECT).value,
                        "errors": [] if correct else _error_codes(rep.error_description, rep.additional_errors),
                    }
                )
    return sequences, pd.DataFrame(rows, columns=REPETITION_COLUMNS)


def _error_codes(*fields) -> list[str]:
    """Codes REHAB26 (« ERR_KNEES_INSIDE ») → codes du catalogue C5 (« KNEES_INSIDE »)."""
    codes = []
    for field in fields:
        if isinstance(field, str):
            codes += [c.strip().removeprefix("ERR_") for c in field.replace(";", ",").split(",") if c.strip()]
    return codes


def clean(points: np.ndarray, min_visibility: float = 0.5, max_gap: int = 5, window: int = 5) -> np.ndarray:
    """Masque les points peu visibles (NaN), interpole les trous courts, lisse dans le temps.

    - un point de visibilité < min_visibility devient NaN (ses 4 valeurs) ;
    - un trou de max_gap images au plus, entouré de valeurs connues, est comblé par interpolation
      linéaire ; un trou plus long reste NaN ;
    - x, y, z sont lissés par une moyenne glissante centrée de `window` images (impair), sans
      combler les NaN restants.
    """
    out = np.asarray(points, dtype=np.float32).copy()
    out[out[..., 3] < min_visibility] = np.nan
    flat = out.reshape(len(out), -1)  # une colonne par (point, canal), même mémoire que `out`
    for column in flat.T:
        _fill_short_gaps(column, max_gap)
    if window > 1:
        out[..., :3] = _moving_average(out[..., :3], window)
    return out


def _fill_short_gaps(series: np.ndarray, max_gap: int) -> None:
    """Interpole sur place les suites de NaN de longueur <= max_gap entourées de valeurs connues."""
    missing = np.isnan(series)
    if not missing.any() or missing.all():
        return
    edges = np.diff(np.concatenate(([0], missing.view(np.int8), [0])))
    for start, end in zip(np.flatnonzero(edges == 1), np.flatnonzero(edges == -1), strict=True):
        if start > 0 and end < len(series) and end - start <= max_gap:
            series[start:end] = np.interp(np.arange(start, end), [start - 1, end], [series[start - 1], series[end]])


def _moving_average(values: np.ndarray, window: int) -> np.ndarray:
    """Moyenne glissante centrée sur l'axe 0, calculée sur les seules valeurs connues ; les NaN restent NaN."""
    half = window // 2
    known = ~np.isnan(values)
    sums = np.cumsum(np.concatenate([np.zeros((1, *values.shape[1:])), np.where(known, values, 0)]), axis=0)
    counts = np.cumsum(np.concatenate([np.zeros((1, *values.shape[1:])), known]), axis=0)
    lo = np.clip(np.arange(len(values)) - half, 0, len(values))
    hi = np.clip(np.arange(len(values)) + half + 1, 0, len(values))
    with np.errstate(invalid="ignore", divide="ignore"):
        smoothed = (sums[hi] - sums[lo]) / (counts[hi] - counts[lo])
    return np.where(known, smoothed, np.nan).astype(np.float32)


def normalize(points: np.ndarray) -> np.ndarray:
    """Centre sur le milieu des hanches et met à l'échelle par la longueur médiane du tronc.

    Le milieu des hanches passe à (0, 0, 0) à chaque image ; x, y, z sont divisés par la médiane,
    sur toute la séquence, de la distance milieu des épaules → milieu des hanches. La visibilité
    n'est pas modifiée. Rend comparables des personnes de tailles différentes.
    """
    out = np.asarray(points, dtype=np.float32).copy()
    with warnings.catch_warnings():  # images sans personne : moyenne d'un ensemble vide → NaN, attendu
        warnings.simplefilter("ignore", RuntimeWarning)
        hips = np.nanmean(out[:, [INDEX["left_hip"], INDEX["right_hip"]], :3], axis=1)
        shoulders = np.nanmean(out[:, [INDEX["left_shoulder"], INDEX["right_shoulder"]], :3], axis=1)
        torso = np.nanmedian(np.linalg.norm(shoulders - hips, axis=1))
    if not np.isfinite(torso) or torso == 0:
        raise ValueError("longueur du tronc introuvable : épaules ou hanches absentes de toute la séquence")
    out[..., :3] = (out[..., :3] - hips[:, None, :]) / torso
    return out


def joint_angle(a: np.ndarray, b: np.ndarray, c: np.ndarray) -> np.ndarray:
    """Angle en degrés au point b, formé par les segments b→a et b→c.

    a, b, c : tableaux de forme (..., 3) ou plus (seuls x, y, z sont utilisés), par exemple
    hanche, genou, cheville sur toute une séquence. 180° = segments alignés. NaN si un point manque.
    """
    u = np.asarray(a, dtype=np.float64)[..., :3] - np.asarray(b, dtype=np.float64)[..., :3]
    v = np.asarray(c, dtype=np.float64)[..., :3] - np.asarray(b, dtype=np.float64)[..., :3]
    with np.errstate(invalid="ignore", divide="ignore"):
        cos = np.sum(u * v, axis=-1) / (np.linalg.norm(u, axis=-1) * np.linalg.norm(v, axis=-1))
    return np.degrees(np.arccos(np.clip(cos, -1.0, 1.0)))


def participant_split(groups: np.ndarray, n_splits: int = 5) -> list[tuple[np.ndarray, np.ndarray]]:
    """Découpage par participant (GroupKFold) : une personne n'est jamais à la fois en entraînement et en test.

    groups : la personne de chaque échantillon (ex. la colonne `person` des répétitions).
    Renvoie une liste de (indices d'entraînement, indices de test) ; le nombre de découpages est
    limité au nombre de personnes, et chaque personne est en test une seule fois.
    """
    groups = np.asarray(groups)
    n_people = len(np.unique(groups))
    if n_people < 2:
        raise ValueError("au moins deux personnes sont nécessaires pour un découpage par participant")
    folds = GroupKFold(n_splits=min(n_splits, n_people))
    return list(folds.split(np.zeros(len(groups)), groups=groups))
