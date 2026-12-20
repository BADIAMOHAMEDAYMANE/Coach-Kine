"""Métriques Prometheus de l'API (tâche M4.24, décision 0016) : GET /metrics, lu par Prometheus toutes les 15 s.

- requêtes par route : nombre (http_requests_total) et durée (http_request_duration_seconds), par
  prometheus-fastapi-instrumentator ;
- processus : mémoire et processeur, IA comprise, puisqu'elle tourne dans le même processus (process_*,
  Linux seulement) ;
- analyses : nombre par exercice, statut et source du résultat (coach_analyses_total), et durée
  (coach_analysis_duration_seconds).

Chaque application a son propre registre : les tests créent plusieurs applications dans un même processus, et le
registre global de prometheus_client refuserait les mêmes métriques une deuxième fois. /metrics n'est pas public :
Caddy le refuse (infra/Caddyfile), et Prometheus le lit par le réseau interne de Docker. La route n'apparaît pas
dans l'OpenAPI : le contrat C2 ne change pas.
"""

from fastapi import FastAPI
from prometheus_client import (
    GC_COLLECTOR,
    PLATFORM_COLLECTOR,
    PROCESS_COLLECTOR,
    CollectorRegistry,
    Counter,
    Histogram,
)
from prometheus_fastapi_instrumentator import Instrumentator

from coach_contracts.analysis import AnalysisResult
from coach_contracts.conventions import Status

METRICS_PATH = "/metrics"
# Ni /metrics (lu toutes les 15 s) ni /health (sonde de Docker) : ils fausseraient le débit et les temps de réponse
EXCLUDED_ROUTES = (f"^{METRICS_PATH}$", "^/health$")
# Temps de réponse, en secondes. 0,5 s : seuil de l'alerte de latence (M1.33) ; au-delà, l'envoi d'une vidéo
LATENCY_BUCKETS = (0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10, 30, 60)
# Durée d'une analyse, en secondes : de quelques secondes (stub, vidéo courte) à plusieurs minutes (MediaPipe)
ANALYSIS_BUCKETS = (1, 2, 5, 10, 20, 30, 60, 120, 300, 600)


def analysis_source(result: AnalysisResult) -> str:
    """Qui a produit le résultat : « model » (modèle MLflow), « rules » (règles, modèle non chargé) ou « none »."""
    if result.status != Status.DONE:
        return "none"
    return "model" if result.model_version else "rules"


class ApiMetrics:
    """Registre et métriques d'une application."""

    def __init__(self) -> None:
        self.registry = CollectorRegistry()
        for collector in (PROCESS_COLLECTOR, PLATFORM_COLLECTOR, GC_COLLECTOR):
            self.registry.register(collector)
        self.analyses = Counter(
            "coach_analyses",
            "Analyses terminées, par exercice, statut (done, failed) et source (model, rules, none)",
            ["exercise", "status", "source"],
            registry=self.registry,
        )
        self.analysis_duration = Histogram(
            "coach_analysis_duration_seconds",
            "Durée d'une analyse : lecture de la vidéo et IA",
            ["exercise"],
            buckets=ANALYSIS_BUCKETS,
            registry=self.registry,
        )

    def record_analysis(self, result: AnalysisResult, seconds: float) -> None:
        exercise = result.exercise.value
        self.analyses.labels(exercise=exercise, status=result.status.value, source=analysis_source(result)).inc()
        self.analysis_duration.labels(exercise=exercise).observe(seconds)

    def install(self, app: FastAPI) -> None:
        """Mesure chaque requête et ajoute GET /metrics. À appeler avant le démarrage de l'application."""
        instrumentator = Instrumentator(
            should_group_status_codes=True,  # 2xx, 4xx, 5xx : peu de séries
            should_ignore_untemplated=True,  # adresses inconnues (robots) : pas une série par adresse
            excluded_handlers=list(EXCLUDED_ROUTES),
            registry=self.registry,
        )
        instrumentator.instrument(app, latency_lowr_buckets=LATENCY_BUCKETS)
        instrumentator.expose(app, endpoint=METRICS_PATH, include_in_schema=False)
