"""Connexion à la base : PostgreSQL du Compose en local, Supabase PostgreSQL en ligne, SQLite dans les tests.

Seule DATABASE_URL change d'un environnement à l'autre ; le schéma (contrat C3) reste le même.
"""

from collections.abc import Iterator
from functools import lru_cache
from typing import Any

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine, make_url
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings


class Base(DeclarativeBase):
    """Classe mère des tables du contrat C3 (app/models.py)."""


def normalize_database_url(url: str) -> str:
    """Force le pilote psycopg 3.

    Supabase fournit des adresses « postgresql://… » (ou « postgres://… ») que SQLAlchemy associerait
    au pilote psycopg2, qui n'est pas installé.
    """
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url.removeprefix(prefix)
    return url


def engine_options(url: str) -> dict[str, Any]:
    """Options du moteur SQLAlchemy selon la base visée."""
    if make_url(url).get_backend_name() != "postgresql":
        return {}
    return {
        # Le pooler Supabase coupe les connexions inactives : on les vérifie avant usage.
        "pool_pre_ping": True,
        # Le pooler en mode transaction (port 6543) ne gère pas les requêtes préparées côté serveur.
        "connect_args": {"prepare_threshold": None},
    }


def create_db_engine(url: str) -> Engine:
    url = normalize_database_url(url)
    return create_engine(url, **engine_options(url))


@lru_cache
def get_engine() -> Engine:
    return create_db_engine(get_settings().database_url)


@lru_cache
def get_sessionmaker() -> sessionmaker[Session]:
    return sessionmaker(bind=get_engine(), expire_on_commit=False)


def get_session() -> Iterator[Session]:
    """Dépendance FastAPI : une session par requête, fermée à la fin."""
    with get_sessionmaker()() as session:
        yield session
