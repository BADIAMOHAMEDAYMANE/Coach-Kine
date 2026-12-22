"""Vidéos réelles du squat (M2.9, propriétaire : M2) : vérité terrain et contrôle des vidéos de calibration et de test.

Vidéos libres de droits trouvées en ligne (décision 0012), en attendant celles de l'équipe : jamais pour
l'entraînement (REHAB26 seulement). Elles restent hors du dépôt, dans <KINE_DATASETS>/videos_test/squat/<groupe>/
<personne>/. Leur vérité terrain est data/ground_truth/squat.csv (séparateur « ; », une ligne par vidéo, colonnes
décrites dans ai/core/real_videos.py) ; la colonne repetitions compte les squats complets (debout, en bas, debout).

Partie commune au squat et au bras (vérité terrain, extraits, contrôles communs, rapport) : ai/core/real_videos.py.
Ce module ajoute les contrôles propres au squat : la personne descend vraiment, et elle est debout au début et à la
fin, comme dans une vidéo de patient. Les seuils sont ceux du module squat (M2.8, réglés sur REHAB26), aucun n'est
réglé sur ces vidéos. L'angle de vue n'écarte pas de vidéo : le module squat sait juger un squat de profil (sans les
erreurs latérales, PROFILE_VIEW_DEG) ; il est mesuré et affiché. Les vidéos de test ne servent jamais au réglage :
pour elles, le contrôle ne lance pas le module du squat et n'affiche ni répétitions ni erreurs.

Lancement, depuis la racine du dépôt :
    python -m ai.training.squat.real_videos --prepare     # coupe les extraits qui manquent
    python -m ai.training.squat.real_videos [vidéo ...]   # contrôle (une à deux minutes par vidéo)
Options : --ground-truth CSV, --videos-dir DOSSIER (par défaut <KINE_DATASETS>/videos_test). Sans vidéo nommée, le
contrôle porte sur toutes celles de la vérité terrain.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

from ai.core import real_videos as common
from ai.core.real_videos import VideoCheck, frame_checks
from ai.core.toolkit import clean
from ai.exercises.squat import (
    DEPTH_LOW,
    EDGE_S,
    REQUIRED_POINTS,
    analyze_squat,
    depth_signal,
    estimated_view_angle,
    squat_features,
)

REPO = Path(__file__).resolve().parents[3]
GROUND_TRUTH = REPO / "data" / "ground_truth" / "squat.csv"
CATALOG = REPO / "data" / "catalogs" / "squat.csv"
FOLDER = "squat"  # sous videos_test/ ; le bras range ses vidéos dans bras/
FRAME_HINT = "reculer le téléphone : la personne entière, de la tête aux pieds, dans l'image."


def load_ground_truth(path: str | Path = GROUND_TRUTH, catalog: str | Path = CATALOG) -> pd.DataFrame:
    """Lit la vérité terrain du squat et la contrôle (common.load_ground_truth, vidéos rangées dans squat/) ; lève
    ValueError avec tous les problèmes trouvés."""
    return common.load_ground_truth(path, catalog, FOLDER, "du squat")


def quality_checks(
    world: np.ndarray, image: np.ndarray, fps: float, duration_s: float
) -> tuple[dict[str, float], list[str]]:
    """Mesures de qualité d'une vidéo du squat (tableaux bruts de pose.extract()) et problèmes trouvés, en français ;
    aucun problème : la vidéo est exploitable. Ne regarde ni les répétitions ni les erreurs.

    En plus des contrôles communs (frame_checks) : profondeur du squat (depth_signal, 0 debout, 1 au plus bas) qui
    varie vraiment, et position debout (profondeur sous DEPTH_LOW) atteinte dans la première et la dernière seconde
    (EDGE_S) : sans elle, la première ou la dernière répétition ne peut pas être bornée. view_deg : angle de vue
    estimé (0° de face, 90° de profil), seulement mesuré."""
    measures, problems = frame_checks(world, image, fps, duration_s, REQUIRED_POINTS, FRAME_HINT)
    if measures["person_ratio"] == 0:  # personne détectée nulle part : rien d'autre à mesurer
        return measures, problems

    world, image = clean(world), clean(image)
    measures["view_deg"] = estimated_view_angle(world)
    depth = depth_signal(squat_features(world, image))
    if np.isnan(depth).all():
        problems.append("La personne ne descend presque pas : aucune répétition à compter.")
        return measures, problems
    window = max(1, round(EDGE_S * fps))
    if not np.nanmin(depth[:window], initial=np.inf) <= DEPTH_LOW:
        problems.append("Déjà en flexion au début : commencer debout, 2 s, avant le premier squat.")
    if not np.nanmin(depth[-window:], initial=np.inf) <= DEPTH_LOW:
        problems.append("Encore en flexion à la fin : finir debout, 2 s, après le dernier squat.")
    return measures, problems


def check_video(row: dict, videos_dir: str | Path) -> VideoCheck:
    """Contrôle une vidéo de la vérité terrain du squat, avec une seule extraction de pose (common.check_video). Le
    module du squat ne tourne que pour une vidéo de calibration : une vidéo de test ne doit rien apprendre à personne
    avant l'évaluation finale."""
    return common.check_video(row, videos_dir, quality_checks, analyze_squat)


def main(argv: list[str] | None = None) -> int:
    """Contrôle les vidéos nommées (toutes par défaut) ; 0 si toutes sont exploitables, 1 sinon, 2 si une vidéo
    nommée n'est pas dans la vérité terrain. Avec --prepare : coupe seulement les extraits qui manquent (1 si l'un
    d'eux n'a pas pu l'être)."""
    return common.main(
        argv,
        description="Contrôle des vidéos réelles du squat (M2.9).",
        ground_truth=GROUND_TRUTH,
        load=load_ground_truth,
        check=check_video,
    )


if __name__ == "__main__":
    sys.exit(main())
