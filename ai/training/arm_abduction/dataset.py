"""Tableau des variables du bras sur REHAB26 (M3.7, propriétaire : M3).

Une ligne par répétition et par caméra : variables résumées (ai.exercises.arm_abduction.repetition_features),
vue de la caméra, étiquette et type d'erreur. Pour le bras, le côté de la vue compte (le bras droit passe derrière
le corps vu de la gauche) : `view_angle_signed` (angle réel de la caméra) est positif quand la caméra est du côté du
bras droit. `view_angle_estimated` est le même angle, estimé sur le squelette de tout le bloc (une orientation d'une
séquence, comme une vidéo de patient) : c'est celui que lit le modèle (M3.10), car une vidéo de patient ne donne pas
l'angle réel de la caméra.
C'est la table d'entraînement du modèle du bras (M3.10) ; le notebook notebooks/M3.7_variables_bras.ipynb en
vérifie le pouvoir de séparation. Les outils de vue et de séparation sont ceux du squat (M2.6, M2.7), pour mesurer
les deux exercices de la même façon.

Lancement : python -m ai.training.arm_abduction.dataset [dossier_datasets]   (défaut : KINE_DATASETS, sinon ../datasets)
"""

import os
import sys
from pathlib import Path

import pandas as pd

from ai.core.toolkit import clean, load_rehab26
from ai.exercises.arm_abduction import (
    RULES,
    SUMMARY_COLUMNS,
    arm_features,
    repetition_features,
    signed_view_angle,
)
from ai.training.squat.data_check import FPS, camera_view_angle, with_views
from ai.training.squat.dataset import separation_table

REPO = Path(__file__).resolve().parents[3]


def feature_table(datasets_dir: str | Path) -> pd.DataFrame:
    """Charge l'abduction du bras de REHAB26 (espaces « world » et « image »), nettoie, calcule les variables par
    répétition."""
    world_seqs, reps = load_rehab26("arm_abduction", datasets_dir, space="world")
    image_seqs, image_reps = load_rehab26("arm_abduction", datasets_dir, space="image")
    if len(world_seqs) != len(image_seqs) or not reps[["seq", "start"]].equals(image_reps[["seq", "start"]]):
        raise ValueError("séquences « world » et « image » du bras non appariées")
    reps = with_views(reps)
    reps["view_angle_signed"] = [camera_view_angle(c, o) for c, o in zip(reps["cam"], reps["view"], strict=True)]
    rows = []
    for seq, group in reps.groupby("seq", sort=True):
        world = clean(world_seqs[seq])
        features = arm_features(world, clean(image_seqs[seq]))
        views = {
            view: signed_view_angle(world[int(block["start"].min()) : int(block["end"].max()) + 1])
            for view, block in group.groupby("view")
        }
        rows += [_table_row(rep, features, views[rep.view]) for rep in group.itertuples()]
    return pd.DataFrame(rows)


def _table_row(rep, features: pd.DataFrame, view_estimated: float) -> dict:
    """Une ligne de la table : répétition, vue de la caméra (réelle et estimée sur le squelette du bloc), étiquette,
    type d'erreur et variables résumées."""
    return {
        "seq": rep.seq,
        "person": rep.person,
        "cam": rep.cam,
        "view_angle": rep.view_angle,
        "view_angle_signed": rep.view_angle_signed,
        "view_angle_estimated": view_estimated,
        "view_kind": rep.view_kind,
        "label": rep.label,
        "type": rep.errors[0] if rep.errors else "CORRECT",
        "errors": rep.errors,
        "duration_s": (rep.end - rep.start + 1) / FPS,
        **repetition_features(features, rep.start, rep.end),
    }


# Variable de référence de chaque erreur, dans l'ordre du catalogue arm_abduction.csv (choisie dans le notebook M3.7
# sur son pouvoir de séparation) : celle des règles du module (RULES, M3.8)
KEY_VARIABLES = {code: column for code, (column, _, _) in RULES.items()}


def feature_columns() -> list[str]:
    """Colonnes des variables résumées, dans l'ordre de FEATURES puis de REP_STATS (SUMMARY_COLUMNS du module)."""
    return list(SUMMARY_COLUMNS)


if __name__ == "__main__":
    datasets = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("KINE_DATASETS") or REPO.parent / "datasets"
    table = feature_table(datasets)
    print(f"{len(table)} répétitions × caméras ; types : {table['type'].value_counts().to_dict()}")
    print(separation_table(table, feature_columns()).to_string())
