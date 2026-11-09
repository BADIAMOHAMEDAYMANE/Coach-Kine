"""Module d'analyse (propriétaire : M3) — point d'entrée unique de l'IA, contrat C4.

    analyze(video_path, exercise) -> AnalysisResult

Chaque exercice s'enregistre avec @register(...) dans son propre fichier (ai/exercises/),
si bien que M2 (squat) et M3 (bras) n'ont jamais à modifier le même fichier.
"""

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from coach_contracts.analysis import AnalysisFailure, AnalysisResult, FailureCode, Repetition
from coach_contracts.conventions import ACCEPTED_VIDEO_EXTENSIONS, FPS, MAX_VIDEO_SECONDS, Exercise, Status

# Signature d'un module d'exercice : points 3D "world" (images, 33, 4) + fps -> répétitions
ExerciseFn = Callable[..., list[Repetition]]
_REGISTRY: dict[Exercise, ExerciseFn] = {}


def register(exercise: Exercise):
    """Décorateur : enregistre la fonction d'analyse d'un exercice."""

    def wrap(fn: ExerciseFn) -> ExerciseFn:
        if exercise in _REGISTRY:
            raise ValueError(f"exercice déjà enregistré : {exercise}")
        _REGISTRY[exercise] = fn
        return fn

    return wrap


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
    La limite de 50 Mo (C1) n'a pas encore de code d'échec dans C4 : à ajouter quand l'équipe aura tranché.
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


def _failed_result(exercise: Exercise, failed: AnalysisFailed) -> AnalysisResult:
    """Résultat « failed » du contrat C4 : ni modèle, ni répétition, ni vidéo annotée."""
    return AnalysisResult(exercise=exercise, status=Status.FAILED, fps=failed.fps, duration_s=failed.duration_s,
                          repetitions=0, correct=0, failure=failed.failure)


def analyze(video_path: str, exercise: Exercise) -> AnalysisResult:
    """Analyse une vidéo et renvoie un AnalysisResult (jamais d'exception pour un échec prévisible).

    Étapes : contrôle de la vidéo (M3.3) -> pose.extract() -> module de l'exercice
    -> overlay (vidéo annotée) -> AnalysisResult (M3.4).
    """
    exercise = Exercise(exercise)
    try:
        read_video_info(video_path)
    except AnalysisFailed as failed:
        return _failed_result(exercise, failed)
    raise NotImplementedError("M3.4 — la suite de l'analyse arrive ; en attendant, utiliser ai/stub.py")
