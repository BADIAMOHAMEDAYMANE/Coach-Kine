"""Application FastAPI du backend (contrat C2), tâches M4.3 et M4.7.

Lancement depuis backend/ (adresse attendue par le frontend : http://localhost:8000) :
    uvicorn app.main:create_app --factory --reload --port 8000 --env-file ../.env

Au démarrage : configuration lue dans l'environnement, tables créées si absentes (contrat C3),
comptes de démo chargés si DEMO_MODE=1 (contrat C7). Toutes les erreurs suivent le format ApiError.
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
from app.models import create_tables
from app.repository import Repository
from app.routers import auth, kine, videos
from app.seed import load_demo_seed
from app.services.storage import get_storage
from coach_contracts.api import ApiError
from coach_contracts.conventions import SCHEMA_VERSION

logger = logging.getLogger(__name__)


def create_app(settings: Settings | None = None) -> FastAPI:
    """Construit l'application ; settings=None : configuration lue dans les variables d'environnement."""
    settings = settings or Settings.from_env()
    settings.check_for_api()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        engine = create_db_engine(settings.database_url)
        create_tables(engine)
        app.state.sessionmaker = sessionmaker(bind=engine, expire_on_commit=False)
        app.state.storage = get_storage(settings)
        if settings.demo_mode:
            with app.state.sessionmaker() as session:
                added = load_demo_seed(Repository(session))
            logger.info("Mode démo : %d compte(s) de démonstration ajouté(s)", added)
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

    @app.get("/health", tags=["système"])
    def health() -> dict[str, str]:
        """Indique que l'API répond (Docker, machine virtuelle, frontend)."""
        return {"status": "ok", "schema_version": SCHEMA_VERSION}

    app.include_router(auth.router)
    app.include_router(kine.router)
    app.include_router(videos.router)
    return app
