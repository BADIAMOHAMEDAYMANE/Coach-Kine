"""Module d'analyse (propriétaire : M3) — point d'entrée unique de l'IA, contrat C4.

    analyze(video_path, exercise) -> AnalysisResult

Chaque exercice a son module dans ai/exercises/ : une fonction enregistrée avec @register(...) et la liste
REQUIRED_POINTS des points du corps qu'elle utilise (décision 0008). M2 (squat) et M3 (bras) n'ont donc jamais
à modifier le même fichier.
"""

import importlib
import logging
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from ai.core import pose
from coach_contracts.analysis import AnalysisFailure, AnalysisResult, FailureCode, Repetition
from coach_contracts.conventions import ACCEPTED_VIDEO_EXTENSIONS, FPS, MAX_VIDEO_SECONDS, Exercise, RepLabel, Status
from coach_contracts.keypoints import INDEX, validate_keypoints

logger = logging.getLogger(__name__)

# Module d'un exercice : fn(world, image, fps, model=None) -> répétitions, avec les tableaux bruts de pose.extract()
ExerciseFn = Callable[..., list[Repetition]]
_REGISTRY: dict[Exercise, ExerciseFn] = {}
EXERCISE_MODULES = {Exercise.SQUAT: "ai.exercises.squat", Exercise.ARM_ABDUCTION: "ai.exercises.arm_abduction"}

# Seuils de NO_PERSON_DETECTED et LOW_VISIBILITY (décision 0008), fixés a priori et jamais réglés sur nos vidéos
# de test. Pour comparaison, REHAB26 compte 1,2 % d'images sans personne et une visibilité moyenne de 0,91.
MAX_MISSING_RATIO = 0.5  # personne absente sur plus de la moitié des images : NO_PERSON_DETECTED
MIN_VISIBILITY = 0.5  # point visible à partir de 0,5, comme dans toolkit.clean
MIN_VISIBLE_RATIO = 0.5  # moins de la moitié des images avec tous les points utiles visibles : LOW_VISIBILITY


def register(exercise: Exercise):
    """Décorateur : enregistre la fonction d'analyse d'un exercice."""

    def wrap(fn: ExerciseFn) -> ExerciseFn:
        if exercise in _REGISTRY:
            raise ValueError(f"exercice déjà enregistré : {exercise}")
        _REGISTRY[exercise] = fn
        return fn

    return wrap


def exercise_module(exercise: Exercise) -> tuple[ExerciseFn, tuple[str, ...]]:
    """Importe le module de l'exercice (il s'enregistre avec @register) : sa fonction et ses REQUIRED_POINTS."""
    module = importlib.import_module(EXERCISE_MODULES[exercise])
    return _REGISTRY[exercise], tuple(module.REQUIRED_POINTS)


class AnalysisFailed(Exception):
    """Échec prévisible de l'analyse : porte le code d'échec C4 et ce que l'on sait de la vidéo.

    Levée à l'intérieur du module ; analyze() la transforme en résultat « failed », sans exception.
    """

    def __init__(self, code: FailureCode, detail: str, fps: float = FPS, duration_s: float = 0.0):
        super().__init__(detail)
        self.failure = AnalysisFailure(code=code, detail=detail)
        self.fps = fps  # vidéo illisible : cadence de la convention C1, car le schéma exige fps > 0
        self.duration_s = duration_s


@dataclass(frozen=True)
class VideoInfo:
    """Caractéristiques de la vidéo, lues dans le fichier."""

    fps: float
    frame_count: int
    duration_s: float


def read_video_info(video_path: str) -> VideoInfo:
    """Contrôle la vidéo reçue (règles C1) et renvoie ses caractéristiques.

    Lève AnalysisFailed avec le code C4 :
    - fichier introuvable : INTERNAL_ERROR (le backend aurait dû l'enregistrer) ;
    - extension autre que .mp4 / .mov, ou aucune image lisible : UNSUPPORTED_FORMAT ;
    - durée supérieure à 60 s, arrondie au dixième : VIDEO_TOO_LONG.
    Pas de limite de taille : le déploiement se fait sur une machine virtuelle Azure.
    """
    import cv2  # import local : les modules d'exercice importent ce fichier sans avoir besoin d'OpenCV

    path = Path(video_path)
    if not path.is_file():
        raise AnalysisFailed(FailureCode.INTERNAL_ERROR, f"Fichier vidéo introuvable : {path.name}.")
    if path.suffix.lower() not in ACCEPTED_VIDEO_EXTENSIONS:
        extension = path.suffix or "sans extension"
        raise AnalysisFailed(FailureCode.UNSUPPORTED_FORMAT, f"Format « {extension} » non accepté : MP4 ou MOV.")

    capture = cv2.VideoCapture(str(path))
    try:
        fps = capture.get(cv2.CAP_PROP_FPS) if capture.isOpened() else 0.0
        frame_count = int(capture.get(cv2.CAP_PROP_FRAME_COUNT)) if capture.isOpened() else 0
        readable = capture.isOpened() and capture.read()[0]
        if readable and frame_count <= 0:  # nombre d'images absent des métadonnées : on les compte
            frame_count = 1
            while capture.read()[0]:
                frame_count += 1
    finally:
        capture.release()
    if not readable or fps <= 0:
        raise AnalysisFailed(FailureCode.UNSUPPORTED_FORMAT, "Vidéo illisible : aucune image n'a pu être lue.")

    duration_s = frame_count / fps
    if round(duration_s, 1) > MAX_VIDEO_SECONDS:
        shown = f"{duration_s:.1f}".replace(".", ",")
        raise AnalysisFailed(FailureCode.VIDEO_TOO_LONG, f"Vidéo de {shown} s : {MAX_VIDEO_SECONDS} s au maximum.",
                             fps=fps, duration_s=duration_s)
    return VideoInfo(fps=fps, frame_count=frame_count, duration_s=duration_s)


def check_person(world: np.ndarray, required_points: tuple[str, ...], fps: float, duration_s: float) -> None:
    """Lève AnalysisFailed si la personne manque trop souvent ou si ses points utiles sont trop souvent cachés.

    Calculé sur les tableaux bruts de pose.extract() : une image sans personne vaut NaN partout (C8).
    - personne absente sur plus de MAX_MISSING_RATIO des images : NO_PERSON_DETECTED ;
    - sur les images avec personne, moins de MIN_VISIBLE_RATIO où tous les points utiles ont une visibilité
      d'au moins MIN_VISIBILITY : LOW_VISIBILITY.
    """
    detected = ~np.isnan(world).all(axis=(1, 2))
    missing = 1.0 - detected.mean() if len(world) else 1.0
    if missing > MAX_MISSING_RATIO:
        raise AnalysisFailed(FailureCode.NO_PERSON_DETECTED,
                             f"Aucune personne détectée sur {round(100 * missing)} % des images.",
                             fps=fps, duration_s=duration_s)

    visibility = world[detected][:, [INDEX[name] for name in required_points], 3]  # (images, points utiles)
    visible = np.nan_to_num(visibility, nan=0.0) >= MIN_VISIBILITY
    usable = visible.all(axis=1).mean()
    if usable < MIN_VISIBLE_RATIO:
        worst = required_points[int(np.argmin(visible.mean(axis=0)))]
        raise AnalysisFailed(FailureCode.LOW_VISIBILITY,
                             f"Corps mal visible : les points utiles à l'exercice sont cachés sur "
                             f"{round(100 * (1 - usable))} % des images (le plus caché : {worst}).",
                             fps=fps, duration_s=duration_s)


def _done_result(exercise: Exercise, fps: float, duration_s: float, reps: list[Repetition]) -> AnalysisResult:
    """Résultat « done » du contrat C4. Modèle (Sprint 3) et vidéo annotée (Sprint 2) : pas encore."""
    correct = sum(rep.label == RepLabel.CORRECT for rep in reps)
    return AnalysisResult(exercise=exercise, status=Status.DONE, fps=fps, duration_s=duration_s,
                          repetitions=len(reps), correct=correct, reps=reps)


def _failed_result(exercise: Exercise, failed: AnalysisFailed) -> AnalysisResult:
    """Résultat « failed » du contrat C4 : ni modèle, ni répétition, ni vidéo annotée."""
    return AnalysisResult(exercise=exercise, status=Status.FAILED, fps=failed.fps, duration_s=failed.duration_s,
                          repetitions=0, correct=0, failure=failed.failure)


def analyze(video_path: str, exercise: Exercise) -> AnalysisResult:
    """Analyse une vidéo et renvoie un AnalysisResult, sans jamais lever d'exception (contrat C4).

    Étapes : contrôle de la vidéo -> pose.extract() -> présence et visibilité de la personne
    -> module de l'exercice -> AnalysisResult. Toute erreur inattendue donne INTERNAL_ERROR.
    """
    exercise = Exercise(exercise)
    fps, duration_s = float(FPS), 0.0
    try:
        info = read_video_info(video_path)
        fps, duration_s = info.fps, info.duration_s
        points = pose.extract(video_path)
        world, image = points["world"], points["image"]
        validate_keypoints(world, "world")
        validate_keypoints(image, "image")
        fps = float(points.get("fps") or fps)
        fn, required_points = exercise_module(exercise)
        check_person(world, required_points, fps, duration_s)
        reps = fn(world, image, fps, model=None)  # tableaux bruts : le module les nettoie lui-même (décision 0008)
        return _done_result(exercise, fps, duration_s, reps)
    except AnalysisFailed as failed:
        return _failed_result(exercise, failed)
    except Exception as error:  # filet de sécurité : le backend ne reçoit jamais d'exception
        logger.exception("Analyse interrompue : %s (%s)", video_path, exercise.value)
        detail = f"Erreur interne pendant l'analyse ({type(error).__name__})."
        failed = AnalysisFailed(FailureCode.INTERNAL_ERROR, detail, fps=fps if fps > 0 else float(FPS),
                                duration_s=duration_s)
        return _failed_result(exercise, failed)
