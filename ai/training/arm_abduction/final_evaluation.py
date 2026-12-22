"""Évaluation finale du bras (Sprint 4, propriétaire : M3) : vidéos réelles passées par la vraie analyse et comparées à
la vérité terrain.

Chaque vidéo du groupe demandé passe par analyze(), comme dans l'application : contrôle de la vidéo, squelette
MediaPipe, modèle publié avec l'alias production (serveur de MLFLOW_TRACKING_URI ; sans serveur, les règles), module
du bras. Par défaut, les vidéos de test : des personnes jamais vues, qui n'ont servi à aucun réglage. Le groupe de
calibration se mesure de la même façon, pour comparaison. Rien n'est réglé ici : à lancer une fois les seuils figés
(Sprint 3).

Lancement, depuis la racine du dépôt :
    python -m ai.training.arm_abduction.final_evaluation                       # vidéos de test
    python -m ai.training.arm_abduction.final_evaluation --group calibration   # vidéos de calibration
Options : --ground-truth CSV, --videos-dir DOSSIER (par défaut <KINE_DATASETS>/videos_test).
"""

import argparse
import logging
import sys
import time
from collections import Counter
from pathlib import Path, PurePosixPath

import pandas as pd

from ai.core import analyze as analysis
from ai.core.real_videos import GROUPS, default_videos_dir, video_path
from ai.exercises.arm_abduction import CORRECT
from ai.training.arm_abduction.real_videos import GROUND_TRUTH, load_ground_truth
from coach_contracts.conventions import Exercise, Status

MAX_COUNT_ERROR = 1  # objectif de la fiche de rôle : comptage juste à une répétition près
COLUMNS = [
    "vidéo",
    "personne",
    "attendu",
    "statut",
    "attendues",
    "comptées",
    "écart",
    "bien typées",
    "autres types",
    "modèle",
    "vidéo (s)",
    "analyse (s)",
]


def evaluate_videos(
    truth: pd.DataFrame, videos_dir: str | Path, group: str = "test", exercise: Exercise = Exercise.ARM_ABDUCTION
) -> pd.DataFrame:
    """Une ligne par vidéo du groupe (test par défaut), analysée par analyze() comme dans l'application : statut,
    répétitions attendues et comptées, écart, répétitions annoncées avec le type attendu (CORRECT : sans erreur),
    autres types annoncés, modèle utilisé (sa version, ou « règles ») et durées de la vidéo et de l'analyse."""
    rows = []
    for row in truth[truth["group"] == group].to_dict("records"):
        expected = row["error"] or CORRECT
        start = time.perf_counter()
        result = analysis.analyze(str(video_path(videos_dir, row["video"])), exercise)
        seconds = time.perf_counter() - start
        matched = sum(expected in rep.errors if expected != CORRECT else not rep.errors for rep in result.reps)
        others = Counter(code for rep in result.reps for code in rep.errors if code != expected)
        rows.append(
            {
                "vidéo": PurePosixPath(row["video"]).name,
                "personne": row["person"],
                "attendu": expected,
                "statut": result.status.value if result.failure is None else f"échec ({result.failure.code.value})",
                "attendues": row["repetitions"],
                "comptées": result.repetitions,
                "écart": result.repetitions - row["repetitions"],
                "bien typées": matched,
                "autres types": ", ".join(f"{code} ×{n}" for code, n in others.most_common()) or "—",
                "modèle": result.model_version or "règles",
                "vidéo (s)": result.duration_s,
                "analyse (s)": seconds,
            }
        )
    return pd.DataFrame(rows, columns=COLUMNS)


def _plural(n: int, word: str) -> str:
    return f"{n} {word}{'s' if n > 1 else ''}"


def summary(table: pd.DataFrame) -> str:
    """Bilan d'un tableau d'evaluate_videos : analyses réussies ; comptage (écart moyen et plus grand écart par vidéo,
    objectif MAX_COUNT_ERROR) ; répétitions attendues annoncées avec le bon type (une répétition comptée en trop ne
    compense pas une répétition manquée) ; modèle utilisé ; durée moyenne d'analyse."""
    if table.empty:
        return "Aucune vidéo dans ce groupe."
    done, expected = int((table["statut"] == Status.DONE.value).sum()), int(table["attendues"].sum())
    found = int(table[["bien typées", "attendues"]].min(axis=1).sum())
    gaps = table["écart"].abs()
    return "\n".join(
        [
            f"{_plural(len(table), 'vidéo')}, {_plural(table['personne'].nunique(), 'personne')} ; analyses réussies : "
            f"{done} sur {len(table)}",
            f"Comptage : {int(table['comptées'].sum())} répétitions comptées pour {expected} attendues ; écart moyen "
            f"{gaps.mean():.1f} par vidéo, au plus {int(gaps.max())} (objectif : {MAX_COUNT_ERROR} au plus)",
            f"Type attendu : {found} répétitions sur {expected} ({100 * found / max(expected, 1):.0f} %)",
            f"Modèle : {', '.join(sorted(set(table['modèle'])))}",
            f"Analyse : {table['analyse (s)'].mean():.1f} s en moyenne pour {table['vidéo (s)'].mean():.1f} s de vidéo",
        ]
    )


def main(argv: list[str] | None = None) -> int:
    """Évalue les vidéos du groupe demandé, affiche le tableau puis le bilan ; 0 si toutes ont été analysées, 1
    sinon."""
    parser = argparse.ArgumentParser(
        description="Évaluation finale du bras (Sprint 4) : analyze() sur les vidéos "
        "réelles, comparé à la vérité terrain."
    )
    parser.add_argument("--group", choices=GROUPS, default="test", help="vidéos évaluées (défaut : test)")
    parser.add_argument("--ground-truth", default=GROUND_TRUTH, help="vérité terrain du bras (CSV)")
    parser.add_argument("--videos-dir", default=None, help="dossier des vidéos (défaut : <KINE_DATASETS>/videos_test)")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s : %(message)s")
    table = evaluate_videos(load_ground_truth(args.ground_truth), args.videos_dir or default_videos_dir(), args.group)
    print(f"Vidéos de {args.group} :\n" + table.to_string(index=False, float_format="{:.1f}".format))
    print("\n" + summary(table))
    return 0 if (table["statut"] == Status.DONE.value).all() else 1


if __name__ == "__main__":
    sys.exit(main())
