"""Module d'analyse (propriétaire : M3) — point d'entrée unique de l'IA, contrat C4.

    analyze(video_path, exercise) -> AnalysisResult

Chaque exercice s'enregistre avec @register(...) dans son propre fichier (ai/exercises/),
si bien que M2 (squat) et M3 (bras) n'ont jamais à modifier le même fichier.
"""

from collections.abc import Callable

from coach_contracts.analysis import AnalysisResult, Repetition
from coach_contracts.conventions import Exercise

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


def analyze(video_path: str, exercise: Exercise) -> AnalysisResult:
    """Analyse une vidéo et renvoie un AnalysisResult (jamais d'exception pour un échec prévisible).

    Étapes prévues : contrôle de la vidéo -> pose.extract() -> module de l'exercice
    -> overlay (vidéo annotée) -> AnalysisResult. À implémenter au Sprint 1 (M3).
    """
    raise NotImplementedError("Sprint 1 (M3) — en attendant, utiliser ai/stub.py")
