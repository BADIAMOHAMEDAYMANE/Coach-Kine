"""Vidéos réelles du bras (M3.9, propriétaire : M3) : vérité terrain et contrôle des vidéos de calibration et de test.

Vidéos libres de droits trouvées en ligne (décision 0011), en attendant celles de l'équipe : jamais pour
l'entraînement (REHAB26 seulement). Elles restent hors du dépôt, dans <KINE_DATASETS>/videos_test/bras/<groupe>/
<personne>/. Leur vérité terrain est data/ground_truth/arm_abduction.csv (séparateur « ; », une ligne par vidéo,
colonnes décrites dans ai/core/real_videos.py) ; la colonne repetitions compte les répétitions du bras droit.

Partie commune au squat et au bras (vérité terrain, extraits, contrôles communs, rapport) : ai/core/real_videos.py.
Ce module ajoute les contrôles propres au bras : angle de vue (consigne de cadrage de M3.7), bras au repos au début
et à la fin, bras qui bouge vraiment. Les vidéos de test ne servent jamais au réglage : pour elles, le contrôle ne
lance pas le module du bras et n'affiche ni répétitions ni erreurs. Seules les vidéos de calibration montrent le
résultat du module.

Une vidéo en ligne est téléchargée telle quelle dans videos_test/sources/ (<site>_<numéro>.mp4, voir source_file),
puis coupée selon la colonne clip, pour commencer et finir bras au repos comme une vidéo de patient : la vérité
terrain suffit à refaire les vidéos de test. Lancement, depuis la racine du dépôt :
    python -m ai.training.arm_abduction.real_videos --prepare     # coupe les extraits qui manquent
    python -m ai.training.arm_abduction.real_videos [vidéo ...]   # contrôle (une à deux minutes par vidéo)
Options : --ground-truth CSV, --videos-dir DOSSIER (par défaut <KINE_DATASETS>/videos_test). Sans vidéo nommée, le
contrôle porte sur toutes celles de la vérité terrain.
"""

import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

from ai.core import real_videos as common
from ai.core.real_videos import (
    COLUMNS,
    VideoCheck,
    clip_bounds,
    cut_clip,
    frame_checks,
    prepare_clips,
    source_file,
    video_path,
)
from ai.core.toolkit import clean
from ai.exercises.arm_abduction import (
    REQUIRED_POINTS,
    REST_LEVEL,
    analyze_arm_abduction,
    arm_features,
    arm_level,
    body_frame,
)

# Noms de la partie commune repris ici : l'outil du bras s'utilise comme avant (tests, notebooks)
__all__ = [
    "CATALOG", "COLUMNS", "FOLDER", "GROUND_TRUTH", "REST_WINDOW_S", "VIEW_RANGE_DEG", "VideoCheck",
    "check_video", "clip_bounds", "cut_clip", "load_ground_truth", "main", "prepare_clips", "quality_checks",
    "signed_view_angle", "source_file", "video_path",
]

REPO = Path(__file__).resolve().parents[3]
GROUND_TRUTH = REPO / "data" / "ground_truth" / "arm_abduction.csv"
CATALOG = REPO / "data" / "catalogs" / "arm_abduction.csv"
FOLDER = "bras"  # sous videos_test/ ; le squat range ses vidéos à part

# Qualité d'une vidéo du bras : seuils fixés avant de voir les vidéos, jamais réglés sur les vidéos de test
VIEW_RANGE_DEG = (-10.0, 60.0)  # caméra du côté du bras droit (> 0) ou de face ; ni côté gauche, ni profil (M3.7)
REST_WINDOW_S = 0.5  # bras au repos (niveau sous REST_LEVEL) pendant la première et la dernière demi-seconde
FRAME_HINT = "reculer le téléphone, bras levé compris dans l'image."


def load_ground_truth(path: str | Path = GROUND_TRUTH, catalog: str | Path = CATALOG) -> pd.DataFrame:
    """Lit la vérité terrain du bras et la contrôle (common.load_ground_truth, vidéos rangées dans bras/) ; lève
    ValueError avec tous les problèmes trouvés."""
    return common.load_ground_truth(path, catalog, FOLDER, "du bras")


def signed_view_angle(world: np.ndarray) -> float:
    """Angle de vue signé, estimé sur le squelette (points « world », de préférence nettoyés) : comme
    estimated_view_angle (0° de face, 90° de profil), positif quand la caméra est du côté droit de la personne (celui
    du bras qui bouge), négatif du côté gauche. Même convention que l'angle des caméras de REHAB26 (M3.7). NaN si
    inconnu."""
    forward = body_frame(world)[2]
    with warnings.catch_warnings():  # personne absente de toute la séquence : médiane vide, NaN
        warnings.simplefilter("ignore", RuntimeWarning)
        across, along = np.nanmedian(forward[:, [0, 2]], axis=0)  # x vers la gauche de la personne (C8)
    return float(np.degrees(np.arctan2(across, abs(along))))


def quality_checks(world: np.ndarray, image: np.ndarray, fps: float,
                   duration_s: float) -> tuple[dict[str, float], list[str]]:
    """Mesures de qualité d'une vidéo du bras (tableaux bruts de pose.extract()) et problèmes trouvés, en français ;
    aucun problème : la vidéo est exploitable. Ne regarde ni les répétitions ni les erreurs."""
    measures, problems = frame_checks(world, image, fps, duration_s, REQUIRED_POINTS, FRAME_HINT)
    if measures["person_ratio"] == 0:  # personne détectée nulle part : rien d'autre à mesurer
        return measures, problems

    world, image = clean(world), clean(image)
    view = measures["view_deg"] = signed_view_angle(world)
    if view < VIEW_RANGE_DEG[0]:
        problems.append(f"Caméra du côté gauche de la personne ({view:+.0f}°) : le bras droit passe derrière le "
                        "corps ; placer le téléphone à sa droite, vers 30°.")
    elif view > VIEW_RANGE_DEG[1]:
        problems.append(f"Presque de profil ({view:+.0f}°) : la tête et l'épaule ne sont plus jugées ; tourner le "
                        "téléphone vers l'avant de la personne, vers 30°.")

    level = arm_level(arm_features(world, image)["arm_trunk_angle"].to_numpy())
    if level is None:
        problems.append("Le bras bouge de moins de 30° : aucune répétition à compter.")
        return measures, problems
    window = max(1, round(REST_WINDOW_S * fps))
    if np.median(level[:window]) > REST_LEVEL:
        problems.append("Bras déjà levé au début : commencer le bras le long du corps, 2 s.")
    if np.median(level[-window:]) > REST_LEVEL:
        problems.append("Bras encore levé à la fin : finir le bras le long du corps, 2 s.")
    return measures, problems


def check_video(row: dict, videos_dir: str | Path) -> VideoCheck:
    """Contrôle une vidéo de la vérité terrain du bras, avec une seule extraction de pose (common.check_video). Le
    module du bras ne tourne que pour une vidéo de calibration : une vidéo de test ne doit rien apprendre à personne
    avant l'évaluation finale."""
    return common.check_video(row, videos_dir, quality_checks, analyze_arm_abduction)


def main(argv: list[str] | None = None) -> int:
    """Contrôle les vidéos nommées (toutes par défaut) ; 0 si toutes sont exploitables, 1 sinon, 2 si une vidéo
    nommée n'est pas dans la vérité terrain. Avec --prepare : coupe seulement les extraits qui manquent (1 si l'un
    d'eux n'a pas pu l'être)."""
    return common.main(argv, description="Contrôle des vidéos réelles du bras (M3.9).", ground_truth=GROUND_TRUTH,
                       load=load_ground_truth, check=check_video)


if __name__ == "__main__":
    sys.exit(main())
