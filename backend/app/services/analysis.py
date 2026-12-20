"""Analyse IA en tâche de fond (tâche M4.9) : pending → processing → done | failed.

Après POST /videos, la route programme AnalysisRunner.run (BackgroundTasks de FastAPI) : la réponse part
tout de suite, l'analyse tourne ensuite dans le même processus. AI_MODE choisit l'IA (contrat C4) :
- stub  : ai/stub.py, exemple officiel de résultat réussi de l'exercice (jusqu'au Sprint 3) ;
- local : ai/core/analyze.py, la vraie IA (MediaPipe, modèles).

Une vidéo ne reste jamais bloquée : une erreur inattendue donne un résultat « failed » (INTERNAL_ERROR).
Chaque analyse est comptée pour Prometheus (app/metrics.py, M4.24) : exercice, statut, source, durée.
Hypothèse : un seul processus uvicorn ; au démarrage, les analyses restées en cours ont été interrompues
et sont déclarées échouées (le patient renvoie sa vidéo).
"""

import importlib
import importlib.util
import logging
import sys
import time
import uuid
from pathlib import Path

from app.metrics import ApiMetrics
from app.repository import RepositoryScope
from app.services.storage import VideoStorage
from coach_contracts.analysis import AnalysisFailure, AnalysisResult, Analyzer, FailureCode
from coach_contracts.conventions import FPS, Exercise, Status

logger = logging.getLogger(__name__)

INTERNAL_ERROR_DETAIL = "Analyse impossible : erreur interne du serveur. Renvoyer la vidéo plus tard."
INTERRUPTED_DETAIL = "Analyse interrompue par un redémarrage du serveur : renvoyer la vidéo."


# ---------------------------------------------------------------- Choix de l'IA (AI_MODE)
def load_analyzer(ai_mode: str) -> Analyzer:
    """Fonction analyze() du bloc IA ; ImportError si le dossier ai/ (ou, en mode local, MediaPipe) manque."""
    _make_ai_importable()
    module = importlib.import_module("ai.core.analyze" if ai_mode == "local" else "ai.stub")
    return module.analyze


def unavailable_analyzer(reason: str) -> Analyzer:
    """IA de remplacement quand le bloc IA ne se charge pas : l'API reste en ligne, chaque analyse échoue."""

    def analyze(video_path: str, exercise: Exercise) -> AnalysisResult:
        raise RuntimeError(f"module d'analyse indisponible : {reason}")

    return analyze


def _make_ai_importable() -> None:
    # Le bloc IA (ai/) est à la racine du dépôt, à côté de backend/ ; uvicorn est lancé depuis backend/.
    if importlib.util.find_spec("ai") is None:
        root = Path(__file__).resolve().parents[3]
        if (root / "ai" / "__init__.py").is_file():
            sys.path.append(str(root))


# ---------------------------------------------------------------- Résultats d'échec du backend
def failed_result(exercise: Exercise, detail: str, duration_s: float | None = None) -> AnalysisResult:
    """AnalysisResult « failed » (INTERNAL_ERROR) quand l'IA n'a pas pu rendre de résultat."""
    return AnalysisResult(
        exercise=exercise,
        status=Status.FAILED,
        fps=FPS,
        duration_s=duration_s or 0.0,
        repetitions=0,
        correct=0,
        failure=AnalysisFailure(code=FailureCode.INTERNAL_ERROR, detail=detail),
    )


# ---------------------------------------------------------------- Tâche de fond
class AnalysisRunner:
    def __init__(
        self,
        repositories: RepositoryScope,
        storage: VideoStorage,
        analyzer: Analyzer,
        metrics: ApiMetrics | None = None,
    ) -> None:
        self.repositories = repositories
        self.storage = storage
        self.analyzer = analyzer
        self.metrics = metrics

    def run(self, video_id: uuid.UUID) -> None:
        """Analyse une vidéo en attente et enregistre son résultat. Ne lève jamais d'exception."""
        try:
            with self.repositories() as repo:
                video = repo.claim_for_analysis(video_id)  # pending → processing
                if video is None:
                    return  # déjà analysée, en cours ailleurs ou supprimée
                exercise, key, duration_s = video.exercise, video.storage_key, video.duration_s
                repo.commit()

            started = time.perf_counter()
            result = self._analyze(key, exercise, duration_s)
            if self.metrics is not None:
                self.metrics.record_analysis(result, time.perf_counter() - started)

            with self.repositories() as repo:
                repo.save_analysis(video_id, result)  # processing → done | failed
                repo.commit()
        except Exception:
            # Base indisponible… : la vidéo sera déclarée interrompue au prochain démarrage
            logger.exception("Tâche d'analyse de la vidéo %s abandonnée", video_id)

    def _analyze(self, key: str, exercise: Exercise, duration_s: float | None) -> AnalysisResult:
        try:
            with self.storage.local_path(key) as path:
                result = AnalysisResult.model_validate(self.analyzer(str(path), exercise))
            if result.exercise != exercise:
                raise ValueError(f"résultat pour l'exercice {result.exercise}, vidéo de {exercise}")
            return result
        except Exception:
            logger.exception("Analyse impossible de la vidéo %s", key)
            return failed_result(exercise, INTERNAL_ERROR_DETAIL, duration_s)

    def fail_interrupted(self) -> int:
        """Au démarrage : les analyses en attente ou en cours ont été interrompues ; renvoie leur nombre."""
        with self.repositories() as repo:
            videos = repo.unfinished_videos()
            for video in videos:
                repo.save_analysis(video.id, failed_result(video.exercise, INTERRUPTED_DETAIL, video.duration_s))
            repo.commit()
        return len(videos)
