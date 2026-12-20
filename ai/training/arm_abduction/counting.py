"""Comptage et baseline par règles du bras, mesurés sur REHAB26 (M3.8, propriétaire : M3).

Même méthode que le squat (M2.8), avec ses outils quand ils sont communs : un bloc = une personne, une orientation,
une caméra (≈ 10 répétitions, ≈ 40 s), proche d'une vidéo patient ; réglages choisis en laissant une personne de côté.
Le comptage se mesure sur les blocs analysables : sur les autres, analyze() renvoie LOW_VISIBILITY (bras caché
derrière le corps). Le notebook notebooks/M3.8_comptage_bras.ipynb lit ce code.

Lancement : python -m ai.training.arm_abduction.counting [dossier_datasets]  (défaut : KINE_DATASETS, sinon ../datasets)
"""

import os
import sys
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import f1_score

from ai.core.toolkit import clean, load_rehab26
from ai.exercises.arm_abduction import (
    PEAK_HEIGHT,
    PEAK_PROMINENCE,
    PROFILE_VIEW_DEG,
    REQUIRED_POINTS,
    RULES,
    arm_features,
    count_repetitions,
    rule_errors,
)
from ai.training.squat.counting import blocks, count_summary, leave_one_person_out
from ai.training.squat.data_check import FPS, with_views
from coach_contracts.keypoints import INDEX

REPO = Path(__file__).resolve().parents[3]
GRID_HEIGHT = (0.30, 0.35, 0.40, 0.45, 0.50)
GRID_PROMINENCE = (0.20, 0.25, 0.30, 0.35, 0.40)
MAX_FALSE_ALARMS = 0.02  # part des répétitions correctes qu'une règle peut déclencher sur les données de réglage


def sequence_features(datasets_dir: str | Path) -> tuple[list[pd.DataFrame], list[np.ndarray], pd.DataFrame]:
    """Pour chaque séquence : variables du bras image par image (points nettoyés) et images où tous les
    REQUIRED_POINTS sont visibles (règle LOW_VISIBILITY d'analyze()) ; répétitions annotées avec la vue."""
    world_seqs, reps = load_rehab26("arm_abduction", datasets_dir, space="world")
    image_seqs, _ = load_rehab26("arm_abduction", datasets_dir, space="image")
    required = [INDEX[name] for name in REQUIRED_POINTS]
    features = [arm_features(clean(w), clean(i)) for w, i in zip(world_seqs, image_seqs, strict=True)]
    visible = [np.all(w[:, required, 3] >= 0.5, axis=1) for w in world_seqs]
    return features, visible, with_views(reps)


def arm_blocks(reps: pd.DataFrame, visible: list[np.ndarray]) -> pd.DataFrame:
    """Blocs du squat (M2.8), plus `analysable` : points du bras visibles sur au moins la moitié des images."""
    table = blocks(reps)
    table["analysable"] = [bool(visible[b.seq][b.first : b.last + 1].mean() >= 0.5) for b in table.itertuples()]
    return table


def block_counts(
    features: list[pd.DataFrame], table: pd.DataFrame, height: float = PEAK_HEIGHT, prominence: float = PEAK_PROMINENCE
) -> pd.Series:
    """Nombre de répétitions compté sur chaque bloc, comme sur une vidéo qui ne contiendrait que ce bloc."""
    counts = [
        len(
            count_repetitions(
                features[b.seq]["arm_trunk_angle"].to_numpy()[b.first : b.last + 1], FPS, height, prominence
            )
        )
        for b in table.itertuples()
    ]
    return pd.Series(counts, index=table.index)


def count_grid(features: list[pd.DataFrame], table: pd.DataFrame) -> pd.DataFrame:
    """Nombre compté sur chaque bloc pour chaque couple (hauteur, proéminence) de la grille."""
    return pd.DataFrame(
        {(h, p): block_counts(features, table, h, p) for h, p in product(GRID_HEIGHT, GRID_PROMINENCE) if p <= h}
    )


def fit_rules(table: pd.DataFrame, max_false_alarms: float = MAX_FALSE_ALARMS) -> dict[str, tuple[str, str, float]]:
    """Seuil de chaque règle (variable et sens de RULES) : au plus `max_false_alarms` des répétitions correctes
    au-delà. `table` : une ligne par répétition (dataset.feature_table)."""
    correct = table.loc[table["type"] == "CORRECT"]
    rules = {}
    for code, (column, direction, _) in RULES.items():
        level = max_false_alarms if direction == "<" else 1 - max_false_alarms
        rules[code] = (column, direction, round(float(correct[column].quantile(level)), 3))
    return rules


def predict_rules(table: pd.DataFrame, rules: dict[str, tuple[str, str, float]], view_gating: bool = True) -> pd.Series:
    """Codes de chaque répétition avec la règle du module (rule_errors) ; de profil (vue réelle de la caméra), les
    erreurs de côté ne sont pas cherchées si `view_gating`."""
    profile = (table["view_angle"].abs() > PROFILE_VIEW_DEG) & view_gating
    rows = table.to_dict("records")
    return pd.Series(
        [rule_errors(row, bool(side), rules) for row, side in zip(rows, profile, strict=True)], index=table.index
    )


def rules_leave_one_person_out(table: pd.DataFrame, view_gating: bool = True) -> pd.Series:
    """Codes prédits pour chaque répétition, avec des seuils réglés sans la personne de cette répétition."""
    parts = [
        predict_rules(group, fit_rules(table[table["person"] != person]), view_gating)
        for person, group in table.groupby("person")
    ]
    return pd.concat(parts).loc[table.index]


def rules_summary(true_errors: pd.Series, predicted: pd.Series) -> dict[str, float]:
    """Correct / incorrect (exactitude, rappel des incorrects, fausses alertes) et F1 de chaque code."""
    incorrect, flagged = true_errors.map(bool), predicted.map(bool)
    scores = {
        "accuracy": (incorrect == flagged).mean(),
        "recall_incorrect": flagged[incorrect].mean(),
        "false_alarms": flagged[~incorrect].mean(),
    }
    for code in RULES:
        truth, guess = (codes.map(lambda e, c=code: c in e) for codes in (true_errors, predicted))
        scores[f"f1_{code}"] = f1_score(truth, guess, zero_division=0)
    scores["f1_macro"] = np.mean([scores[f"f1_{code}"] for code in RULES])
    return {name: round(float(value), 3) for name, value in scores.items()}


if __name__ == "__main__":
    from ai.training.arm_abduction.dataset import feature_table

    root = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("KINE_DATASETS") or REPO.parent / "datasets"
    features, visible, reps = sequence_features(root)
    usable = arm_blocks(reps, visible).query("analysable")
    current = usable.assign(error=block_counts(features, usable) - usable["true"])
    print("Comptage, blocs analysables (réglages du module) :", count_summary(current))
    print("Comptage, une personne de côté :", count_summary(leave_one_person_out(usable, count_grid(features, usable))))
    reps_table = feature_table(root)
    print("Règles, une personne de côté :", rules_summary(reps_table["errors"], rules_leave_one_person_out(reps_table)))
    print("Seuils sur les cinq personnes :", fit_rules(reps_table))
