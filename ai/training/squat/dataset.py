"""Tableau des variables du squat sur REHAB26 (M2.7, propriétaire : M2).

Une ligne par répétition et par caméra : variables résumées (ai.exercises.squat.repetition_features),
vue de la caméra, étiquette et type d'erreur. C'est la table d'entraînement du Random Forest (Sprint 2) ;
le notebook notebooks/M2.7_variables_squat.ipynb en vérifie le pouvoir de séparation.
"""

from pathlib import Path

import pandas as pd
from sklearn.metrics import roc_auc_score

from ai.core.toolkit import clean, load_rehab26
from ai.exercises.squat import repetition_features, squat_features
from ai.training.squat.data_check import FPS, with_views


def feature_table(datasets_dir: str | Path) -> pd.DataFrame:
    """Charge le squat de REHAB26 (espaces « world » et « image »), nettoie, calcule les variables par répétition."""
    world_seqs, reps = load_rehab26("squat", datasets_dir, space="world")
    image_seqs, image_reps = load_rehab26("squat", datasets_dir, space="image")
    if len(world_seqs) != len(image_seqs) or not reps[["seq", "start"]].equals(image_reps[["seq", "start"]]):
        raise ValueError("séquences « world » et « image » non appariées")
    reps = with_views(reps)
    rows = []
    for seq, (world, image) in enumerate(zip(world_seqs, image_seqs, strict=True)):
        features = squat_features(clean(world), clean(image))
        for rep in reps[reps["seq"] == seq].itertuples():
            rows.append(
                {
                    "seq": seq,
                    "person": rep.person,
                    "cam": rep.cam,
                    "view_angle": rep.view_angle,
                    "view_kind": rep.view_kind,
                    "label": rep.label,
                    "type": rep.errors[0] if rep.errors else "CORRECT",
                    "errors": rep.errors,
                    "duration_s": (rep.end - rep.start + 1) / FPS,
                    **repetition_features(features, rep.start, rep.end),
                }
            )
    return pd.DataFrame(rows)


# Variable de référence de chaque erreur (choisie dans le notebook M2.7 sur son pouvoir de séparation)
KEY_VARIABLES = {
    "SHALLOW_SQUAT": "hip_angle_delta",
    "KNEES_INSIDE": "knee_ankle_ratio_delta",
    "KNEES_FORWARD": "knee_forward_bottom",
    "LIFTED_HEELS": "heel_lift_max",
    "TORSO_TO_SIDE": "shoulder_tilt_delta",
}
VIEW_BINS = {"0–9°": (0, 9), "10–30°": (10, 30), "31–60°": (31, 60), "61–90°": (61, 90)}


def view_bin(angle: float) -> str:
    """Tranche d'angle de vue de la caméra (0 = face, 90 = profil)."""
    return next(name for name, (lo, hi) in VIEW_BINS.items() if lo <= abs(angle) <= hi)


def separation(table: pd.DataFrame, error: str, column: str) -> float:
    """Pouvoir de séparation d'une variable entre les squats corrects et une erreur : AUC entre 0,5 (aucun)
    et 1 (parfait), quel que soit le sens de l'écart. NaN si l'un des deux groupes est vide."""
    rows = table[table["type"].isin(["CORRECT", error])].dropna(subset=[column])
    if rows["type"].nunique() < 2:
        return float("nan")
    score = roc_auc_score(rows["type"] == error, rows[column])
    return float(max(score, 1 - score))


def separation_table(table: pd.DataFrame, columns: list[str] | None = None) -> pd.DataFrame:
    """AUC de chaque variable (lignes) pour chaque erreur (colonnes)."""
    columns = columns or [c for c in table.columns if c.endswith(("_bottom", "_min", "_max", "_delta", "_maxdev"))]
    errors = sorted(t for t in table["type"].unique() if t != "CORRECT")
    return pd.DataFrame({e: [separation(table, e, c) for c in columns] for e in errors}, index=columns).round(3)
