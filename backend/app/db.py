"""Connexion à la base : PostgreSQL (Compose en local, conteneur de la VM en ligne), SQLite dans les tests.

Seule DATABASE_URL change d'un environnement à l'autre ; le schéma (contrat C3) reste le même.
Le moteur et la fabrique de sessions appartiennent à l'application (app.state, voir app/main.py).
"""

from collections.abc import Iterator
from typing import Any

from fastapi import Request
from sqlalchemy import MetaData, create_engine, event
from sqlalchemy.engine import Engine, make_url
from sqlalchemy.orm import DeclarativeBase, Session
from sqlalchemy.pool import StaticPool

# Noms explicites et stables pour les contraintes et index (ex. ck_users_role, fk_videos_patient_id_users) :
# identiques sous PostgreSQL et SQLite, et prêts pour un futur outil de migration.
NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    """Classe mère des tables du contrat C3 (app/models.py)."""

    metadata = MetaData(naming_convention=NAMING_CONVENTION)


def normalize_database_url(url: str) -> str:
    """Force le pilote psycopg 3.

    Les adresses « postgresql://… » (ou « postgres://… ») seraient sinon associées par SQLAlchemy
    au pilote psycopg2, qui n'est pas installé.
    """
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url.removeprefix(prefix)
    return url


def engine_options(url: str) -> dict[str, Any]:
    """Options du moteur SQLAlchemy selon la base visée."""
    parsed = make_url(url)
    if parsed.get_backend_name() == "sqlite":
        # Les requêtes FastAPI tournent dans plusieurs fils d'exécution.
        options: dict[str, Any] = {"connect_args": {"check_same_thread": False}}
        if parsed.database in (None, "", ":memory:"):
            # Base en mémoire (tests) : une seule connexion partagée, sinon chaque connexion verrait une base vide.
            options["poolclass"] = StaticPool
        return options
    if parsed.get_backend_name() == "postgresql":
        return {
            # Un proxy ou un pooler peut couper les connexions inactives : on les vérifie avant usage.
            "pool_pre_ping": True,
            # Compatible avec un pooler en mode transaction, qui ne gère pas les requêtes préparées côté serveur.
            "connect_args": {"prepare_threshold": None},
        }
    return {}


def create_db_engine(url: str) -> Engine:
    url = normalize_database_url(url)
    engine = create_engine(url, **engine_options(url))
    if engine.dialect.name == "sqlite":
        # SQLite n'applique les clés étrangères (et ON DELETE CASCADE) que si on le demande, à chaque connexion :
        # sans cela, les tests ne se comporteraient pas comme PostgreSQL.
        event.listen(engine, "connect", _enable_sqlite_foreign_keys)
    return engine


def _enable_sqlite_foreign_keys(dbapi_connection: Any, _connection_record: Any) -> None:
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


def get_session(request: Request) -> Iterator[Session]:
    """Dépendance FastAPI : une session par requête, fermée à la fin (annulée si rien n'est validé)."""
    with request.app.state.sessionmaker() as session:
        yield session
