"""Comptage et baseline par règles du squat, mesurés sur REHAB26 (M2.8, propriétaire : M2).

Unité de mesure du comptage : un bloc = une personne, une orientation, une caméra (≈ 10 répétitions, ≈ 30 s), proche
d'une vidéo patient (≤ 60 s). Les seuils sont choisis en laissant une personne de côté (participant_split) : on
mesure toujours sur une personne que le réglage n'a pas vue. Le notebook notebooks/M2.8_comptage.ipynb lit ce code.
Relancer : python -m ai.training.squat.counting (jeu dans KINE_DATASETS ou ../datasets).
"""

import os
import sys
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd

from ai.core.toolkit import clean, load_rehab26
from ai.exercises.squat import (
    LATERAL_CODES,
    PROFILE_VIEW_DEG,
    RULES,
    count_repetitions,
    depth_signal,
    squat_features,
)
from ai.training.squat.data_check import FPS, with_views

MARGIN_S = 1.5  # marge autour d'un bloc : la personne est debout avant la première et après la dernière répétition
GRID_HIGH = (0.25, 0.30, 0.35, 0.40, 0.45)
GRID_LOW = (0.10, 0.15, 0.20)
MAX_FALSE_ALARMS = 0.02  # part des squats corrects qu'une règle peut déclencher sur les données de réglage


def sequence_features(datasets_dir: str | Path) -> tuple[list[pd.DataFrame], pd.DataFrame]:
    """Variables du squat image par image pour chaque séquence (points « world » et « image » nettoyés) et
    répétitions annotées, avec l'angle de vue de la caméra."""
    world_seqs, reps = load_rehab26("squat", datasets_dir, space="world")
    image_seqs, _ = load_rehab26("squat", datasets_dir, space="image")
    features = [squat_features(clean(w), clean(i)) for w, i in zip(world_seqs, image_seqs, strict=True)]
    return features, with_views(reps)


def blocks(reps: pd.DataFrame) -> pd.DataFrame:
    """Un bloc par séquence et orientation : images de début et de fin (avec MARGIN_S) et nombre de répétitions."""
    margin = round(MARGIN_S * FPS)
    rows = [
        {
            "seq": seq,
            "view": view,
            "person": g["person"].iloc[0],
            "cam": g["cam"].iloc[0],
            "view_angle": g["view_angle"].iloc[0],
            "first": max(int(g["start"].min()) - margin, 0),
            "last": int(g["end"].max()) + margin,
            "true": len(g),
        }
        for (seq, view), g in reps.groupby(["seq", "view"])
    ]
    return pd.DataFrame(rows)


def block_depth(features: list[pd.DataFrame], block) -> np.ndarray:
    """Profondeur du squat sur un bloc, calculée comme sur une vidéo qui ne contiendrait que ce bloc."""
    window = features[block.seq].iloc[block.first : block.last + 1].reset_index(drop=True)
    return depth_signal(window)


def count_grid(features: list[pd.DataFrame], table: pd.DataFrame) -> pd.DataFrame:
    """Nombre compté sur chaque bloc pour chaque couple de seuils (high, low) de la grille."""
    depths = [block_depth(features, block) for block in table.itertuples()]
    return pd.DataFrame(
        {
            (high, low): [len(count_repetitions(d, FPS, high, low)) for d in depths]
            for high, low in product(GRID_HIGH, GRID_LOW)
            if low < high
        }
    )


def leave_one_person_out(table: pd.DataFrame, counts: pd.DataFrame) -> pd.DataFrame:
    """Pour chaque personne : seuils qui minimisent l'erreur moyenne sur les quatre autres, puis erreur de comptage
    sur ses propres blocs (compté − annoté). Rend une ligne par bloc."""
    errors = counts.sub(table["true"], axis=0)
    rows = []
    for person in table["person"].unique():
        test = table["person"] == person
        best = errors[~test].abs().mean().idxmin()
        rows.append(
            table[test].assign(high=best[0], low=best[1], counted=counts.loc[test, best], error=errors.loc[test, best])
        )
    return pd.concat(rows)


def count_summary(result: pd.DataFrame) -> dict[str, float]:
    """Erreur absolue moyenne de comptage par bloc (rep_count_mae, C8) et part des blocs à ± 1 répétition."""
    error = result["error"].abs()
    return {
        "rep_count_mae": round(float(error.mean()), 3),
        "within_one": round(float((error <= 1).mean()), 3),
        "max_error": int(error.max()),
    }


def fit_rules(table: pd.DataFrame, max_false_alarms: float = MAX_FALSE_ALARMS) -> dict[str, tuple[str, str, float]]:
    """Seuil de chaque règle (variable et sens de RULES) : au plus `max_false_alarms` des squats corrects au-delà.

    `table` : une ligne par répétition (dataset.feature_table), avec `type` (CORRECT ou le code de l'erreur)."""
    correct = table[table["type"] == "CORRECT"]
    rules = {}
    for code, (column, direction, _) in RULES.items():
        values = correct[column].dropna()
        quantile = 1 - max_false_alarms if direction == ">" else max_false_alarms
        rules[code] = (column, direction, round(float(np.quantile(values, quantile)), 3))
    return rules


def apply_rules(table: pd.DataFrame, rules: dict[str, tuple[str, str, float]], view_gating: bool = True) -> pd.Series:
    """Codes déclenchés pour chaque répétition de `table` (liste, dans l'ordre du catalogue). Comme dans
    analyze_squat, les erreurs latérales ne sont pas cherchées de profil (si `view_gating`, vue réelle de la
    caméra)."""
    hits = {
        code: (table[col] > thr) if direction == ">" else (table[col] < thr)
        for code, (col, direction, thr) in rules.items()
    }
    profile = (table["view_angle"].abs() > PROFILE_VIEW_DEG) & view_gating
    return pd.Series(
        [
            [code for code in rules if hits[code].iloc[i] and not (profile.iloc[i] and code in LATERAL_CODES)]
            for i in range(len(table))
        ],
        index=table.index,
    )


def rules_leave_one_person_out(table: pd.DataFrame, view_gating: bool = True) -> pd.Series:
    """Codes prédits pour chaque répétition, avec des seuils réglés sans la personne de cette répétition."""
    parts = [
        apply_rules(table[table["person"] == person], fit_rules(table[table["person"] != person]), view_gating)
        for person in table["person"].unique()
    ]
    return pd.concat(parts).loc[table.index]


def rules_summary(true_errors: pd.Series, predicted: pd.Series) -> dict[str, float]:
    """Correct / incorrect (exactitude, rappel des incorrects, fausses alertes) et F1 de chaque code."""
    incorrect, flagged = true_errors.map(bool), predicted.map(bool)
    out = {
        "accuracy": (incorrect == flagged).mean(),
        "recall_incorrect": flagged[incorrect].mean(),
        "false_alarms": flagged[~incorrect].mean(),
    }
    for code in RULES:
        truth, guess = true_errors.map(lambda e, c=code: c in e), predicted.map(lambda e, c=code: c in e)
        out[f"f1_{code}"] = 2 * (truth & guess).sum() / max(truth.sum() + guess.sum(), 1)
    out["f1_macro"] = float(np.mean([out[f"f1_{code}"] for code in RULES]))
    return {name: round(float(value), 3) for name, value in out.items()}


if __name__ == "__main__":
    from ai.training.squat.dataset import feature_table

    root = (
        sys.argv[1]
        if len(sys.argv) > 1
        else os.environ.get("KINE_DATASETS", Path(__file__).resolve().parents[4] / "datasets")
    )
    features, reps = sequence_features(root)
    table = blocks(reps)
    print("Comptage (une personne de côté) :", count_summary(leave_one_person_out(table, count_grid(features, table))))
    reps_table = feature_table(root)
    predicted = rules_leave_one_person_out(reps_table)
    print("Règles (une personne de côté) :", rules_summary(reps_table["errors"], predicted))
    print("Seuils sur les cinq personnes :", fit_rules(reps_table))
