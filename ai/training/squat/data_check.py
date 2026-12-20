"""Contrôle des données du squat (M2.6, propriétaire : M2).

Charge le squat de REHAB26 avec la boîte à outils (C8) et mesure ce qu'il faut savoir avant de calculer
les variables (M2.7) et de compter les répétitions (M2.8) : inventaire, images manquantes, visibilité des
points utiles, angle de vue des caméras, netteté du creux de l'angle du genou, alignement des annotations,
durée des répétitions. Le notebook notebooks/M2.6_donnees_squat.ipynb présente les résultats et les décisions.

Lancement : python -m ai.training.squat.data_check [dossier_datasets]   (par défaut KINE_DATASETS, sinon ../datasets)
"""

import os
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

from ai.core.toolkit import joint_angle, load_rehab26
from coach_contracts.keypoints import INDEX

FPS = 30  # vidéos REHAB26 à 30 images/s (Segmentation.txt du jeu)
MIN_DIP_DEG = 10  # un creux de l'angle du genou plus faible n'est pas considéré comme net
SQUAT_JOINTS = {
    "épaules": ("left_shoulder", "right_shoulder"),
    "hanches": ("left_hip", "right_hip"),
    "genoux": ("left_knee", "right_knee"),
    "chevilles": ("left_ankle", "right_ankle"),
    "talons": ("left_heel", "right_heel"),
    "pieds": ("left_foot_index", "right_foot_index"),
}
VIEW_KINDS = {"face": (0, 30), "oblique": (30, 60), "profil": (60, 90)}


def camera_view_angle(cam: int, orientation: float) -> float:
    """Angle de vue d'une caméra REHAB26 : 0 = de face, ±90 = de profil (Segmentation.txt du jeu)."""
    offset = {1: 0, 2: 45, 3: 90}[int(cam)]
    return offset - orientation


def view_kind(angle: float) -> str:
    """Catégorie de vue à partir de l'angle : face (0–30°), oblique (30–60°), profil (60–90°)."""
    angle = abs(angle)
    return next(kind for kind, (lo, hi) in VIEW_KINDS.items() if lo <= angle <= hi)


def with_views(reps: pd.DataFrame) -> pd.DataFrame:
    """Ajoute aux répétitions l'angle de vue réel de la caméra (`view_angle`) et sa catégorie (`view_kind`)."""
    out = reps.copy()
    out["view_angle"] = [abs(camera_view_angle(c, o)) for c, o in zip(out["cam"], out["view"], strict=True)]
    out["view_kind"] = out["view_angle"].map(view_kind)
    return out


def inventory(reps: pd.DataFrame) -> pd.DataFrame:
    """Nombre de répétitions par étiquette et type d'erreur, comptées une fois (caméra 1) et par personne."""
    once = reps[reps["cam"] == reps["cam"].min()].copy()
    once["type"] = [codes[0] if codes else "CORRECT" for codes in once["errors"]]
    table = once.pivot_table(index="type", columns="person", values="rep", aggfunc="count", fill_value=0)
    table["total"] = table.sum(axis=1)
    return table.sort_values("total", ascending=False)


def missing_frames(sequences: list[np.ndarray], reps: pd.DataFrame) -> pd.DataFrame:
    """Par séquence : nombre d'images et part d'images sans personne (NaN)."""
    rows = []
    for seq, points in enumerate(sequences):
        meta = reps[reps["seq"] == seq].iloc[0]
        missing = np.isnan(points).all(axis=(1, 2))
        rows.append(
            {
                "seq": seq,
                "person": meta["person"],
                "cam": meta["cam"],
                "frames": len(points),
                "missing": int(missing.sum()),
                "missing_pct": round(100 * missing.mean(), 2),
            }
        )
    return pd.DataFrame(rows)


def knee_angle(points: np.ndarray) -> np.ndarray:
    """Angle moyen des deux genoux (hanche → genou → cheville), en degrés, image par image."""
    sides = [
        joint_angle(points[:, INDEX[f"{s}_hip"]], points[:, INDEX[f"{s}_knee"]], points[:, INDEX[f"{s}_ankle"]])
        for s in ("left", "right")
    ]
    with warnings.catch_warnings():  # image sans personne : moyenne de NaN → NaN, attendu
        warnings.simplefilter("ignore", RuntimeWarning)
        return np.nanmean(sides, axis=0)


def repetition_checks(sequences: list[np.ndarray], reps: pd.DataFrame) -> pd.DataFrame:
    """Par répétition et par caméra : vue, durée, visibilité des points du squat, profondeur et netteté du creux.

    Le creux est net si l'angle du genou atteint son minimum à l'intérieur de la répétition et descend d'au
    moins MIN_DIP_DEG sous la valeur des bords (moyenne des 5 premières et 5 dernières images).
    """
    reps = with_views(reps)
    rows = []
    for seq, points in enumerate(sequences):
        knee = knee_angle(points)
        for rep in reps[reps["seq"] == seq].itertuples():
            window = slice(rep.start, rep.end + 1)
            angles = knee[window]
            lowest = int(np.nanargmin(angles))
            edges = np.nanmedian(np.r_[angles[:5], angles[-5:]])
            dip = float(edges - np.nanmin(angles))
            row = {
                "seq": seq,
                "person": rep.person,
                "cam": rep.cam,
                "view_angle": rep.view_angle,
                "view_kind": rep.view_kind,
                "label": rep.label,
                "type": rep.errors[0] if rep.errors else "CORRECT",
                "duration_s": (rep.end - rep.start + 1) / FPS,
                "knee_min": float(np.nanmin(angles)),
                "dip": dip,
                "clear_dip": bool(0 < lowest < len(angles) - 1 and dip >= MIN_DIP_DEG),
            }
            for name, joints in SQUAT_JOINTS.items():
                row[f"vis_{name}"] = float(np.nanmean(points[window][:, [INDEX[j] for j in joints], 3]))
            rows.append(row)
    return pd.DataFrame(rows)


def annotation_shift(sequences: list[np.ndarray], reps: pd.DataFrame, max_shift: int = 120) -> pd.DataFrame:
    """Par séquence : décalage (en images) qui aligne le mieux les répétitions annotées sur les creux du genou.

    Corrélation entre le masque « dans une répétition » et la flexion (médiane − angle du genou). Un décalage
    proche de 0 et identique sur les trois caméras signifie que les annotations sont bien alignées.
    """
    rows = []
    for seq, points in enumerate(sequences):
        knee = knee_angle(points)
        flexion = np.nan_to_num(np.nanmedian(knee) - knee)
        mask = np.zeros(len(knee))
        seq_reps = reps[reps["seq"] == seq]
        for rep in seq_reps.itertuples():
            mask[rep.start : rep.end + 1] = 1
        shifts = np.arange(-max_shift, max_shift + 1)
        scores = [np.dot(np.roll(mask, s), flexion) for s in shifts]
        best = int(shifts[int(np.argmax(scores))])
        rows.append(
            {
                "seq": seq,
                "person": seq_reps["person"].iloc[0],
                "cam": seq_reps["cam"].iloc[0],
                "best_shift_frames": best,
                "best_shift_s": round(best / FPS, 2),
            }
        )
    return pd.DataFrame(rows)


def run(datasets_dir: str | Path) -> dict[str, pd.DataFrame]:
    """Charge le squat de REHAB26 et calcule tous les contrôles."""
    sequences, reps = load_rehab26("squat", datasets_dir)
    return {
        "inventory": inventory(reps),
        "missing": missing_frames(sequences, reps),
        "repetitions": repetition_checks(sequences, reps),
        "shift": annotation_shift(sequences, reps),
    }


def summary(results: dict[str, pd.DataFrame]) -> str:
    """Résumé texte des contrôles (sortie du script)."""
    reps, missing, shift = results["repetitions"], results["missing"], results["shift"]
    by_view = reps.groupby("view_kind").agg(
        clear_dip=("clear_dip", "mean"), vis_genoux=("vis_genoux", "median"), vis_talons=("vis_talons", "median")
    )
    lines = [
        f"Répétitions : {len(reps) // reps['cam'].nunique()} (x {reps['cam'].nunique()} caméras = {len(reps)} lignes)",
        f"Images sans personne : {missing['missing'].sum()} ({missing['missing_pct'].max()} % au plus par séquence)",
        f"Décalage des annotations : {shift['best_shift_frames'].min()} à {shift['best_shift_frames'].max()} images",
        f"Creux du genou net : {reps['clear_dip'].mean():.1%} des répétitions",
        "Par vue :",
        by_view.round(3).to_string(),
        "Profondeur médiane du creux (°) :",
        reps.groupby("type")["dip"].median().round(1).to_string(),
        "Durée des répétitions (s) :",
        reps.groupby("label")["duration_s"].describe()[["min", "50%", "max"]].round(2).to_string(),
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    default = os.environ.get("KINE_DATASETS", Path(__file__).resolve().parents[4] / "datasets")
    root = sys.argv[1] if len(sys.argv) > 1 else default
    print(summary(run(root)))
