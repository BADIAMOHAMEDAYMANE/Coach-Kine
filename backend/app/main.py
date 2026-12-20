"""Application FastAPI du backend (contrat C2), tâches M4.3, M4.7, M4.9, M4.12 et M4.24.

Lancement depuis backend/ (adresse attendue par le frontend : http://localhost:8000) :
    uvicorn app.main:create_app --factory --reload --port 8000 --env-file ../.env

Au démarrage : configuration lue dans l'environnement, tables créées si absentes (contrat C3),
comptes de démo chargés si DEMO_MODE=1 (contrat C7), IA choisie par AI_MODE (contrat C4), analyses
interrompues par un redémarrage déclarées échouées. Toutes les erreurs suivent le format ApiError.
Métriques pour Prometheus sur GET /metrics (app/metrics.py, décision 0016).
"""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import sessionmaker

from app.config import Settings
from app.db import create_db_engine
from app.errors import install_error_handlers
from app.metrics import ApiMetrics
from app.models import create_tables
from app.repository import Repository, repository_scope
from app.routers import admin, auth, kine, programs, videos
from app.seed import load_demo_seed
from app.services.analysis import AnalysisRunner, load_analyzer, unavailable_analyzer
from app.services.catalog import Catalogs
from app.services.storage import get_storage
from coach_contracts.analysis import Analyzer
from coach_contracts.api import ApiError
from coach_contracts.conventions import SCHEMA_VERSION

logger = logging.getLogger(__name__)


def create_app(settings: Settings | None = None, analyzer: Analyzer | None = None) -> FastAPI:
    """Construit l'application.

    settings=None : configuration lue dans les variables d'environnement ;
    analyzer=None : IA choisie par AI_MODE (les tests passent leur propre fonction analyze).
    """
    settings = settings or Settings.from_env()
    settings.check_for_api()
    metrics = ApiMetrics()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        engine = create_db_engine(settings.database_url)
        create_tables(engine)
        app.state.sessionmaker = sessionmaker(bind=engine, expire_on_commit=False)
        app.state.storage = get_storage(settings)
        app.state.catalogs = Catalogs.load()  # messages de correction (C5)
        if settings.demo_mode:
            with app.state.sessionmaker() as session:
                added = load_demo_seed(Repository(session))
            logger.info("Mode démo : %d compte(s) de démonstration ajouté(s)", added)
        app.state.analysis = AnalysisRunner(
            repository_scope(app.state.sessionmaker),
            app.state.storage,
            analyzer or _load_analyzer(settings),
            metrics=metrics,
        )
        interrupted = app.state.analysis.fail_interrupted()
        if interrupted:
            logger.warning("%d analyse(s) interrompue(s) par le redémarrage, déclarée(s) échouée(s)", interrupted)
        try:
            yield
        finally:
            close = getattr(app.state.storage, "close", None)
            if close is not None:
                close()
            engine.dispose()

    app = FastAPI(
        title="Coach kiné — API",
        version=SCHEMA_VERSION,
        description="Contrat C2. Toutes les erreurs ont le format ApiError : {code, detail}.",
        lifespan=lifespan,
        responses={500: {"model": ApiError, "description": "Erreur interne (INTERNAL_ERROR)"}},
    )
    app.state.settings = settings
    app.state.metrics = metrics

    # CORS : seules les origines de ALLOWED_ORIGINS (en ligne : l'adresse Vercel du frontend) peuvent appeler l'API.
    # Pas de cookie : le jeton voyage dans l'en-tête Authorization.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.allowed_origins),
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
        allow_credentials=False,
    )
    install_error_handlers(app)
    metrics.install(app)

    @app.get("/health", tags=["système"])
    def health() -> dict[str, str]:
        """Indique que l'API répond (Docker, machine virtuelle, frontend)."""
        return {"status": "ok", "schema_version": SCHEMA_VERSION}

    app.include_router(auth.router)
    app.include_router(kine.router)
    app.include_router(programs.router)
    app.include_router(videos.router)
    app.include_router(admin.router)
    return app


def _load_analyzer(settings: Settings) -> Analyzer:
    try:
        return load_analyzer(settings.ai_mode)
    except ImportError as exc:
        # L'API reste en ligne (connexion, listes…) ; chaque analyse échoue avec INTERNAL_ERROR
        logger.error("IA indisponible (AI_MODE=%s) : %s ; les analyses échoueront", settings.ai_mode, exc)
        return unavailable_analyzer(str(exc))
