import pytest
from app.db import create_db_engine, engine_options, normalize_database_url
from sqlalchemy import text
from sqlalchemy.pool import StaticPool

SUPABASE_POOLER = "postgres.abcd:pw@aws-0-eu-central-1.pooler.supabase.com:6543/postgres"


@pytest.mark.parametrize("scheme", ["postgres://", "postgresql://", "postgresql+psycopg://"])
def test_supabase_urls_use_psycopg3(scheme):
    assert normalize_database_url(scheme + SUPABASE_POOLER) == "postgresql+psycopg://" + SUPABASE_POOLER


def test_sqlite_url_is_unchanged():
    assert normalize_database_url("sqlite://") == "sqlite://"


def test_postgres_engine_is_compatible_with_supabase_pooler():
    options = engine_options("postgresql+psycopg://" + SUPABASE_POOLER)
    assert options["connect_args"] == {"prepare_threshold": None}
    assert options["pool_pre_ping"] is True
    # Création du moteur sans connexion : vérifie seulement le pilote choisi.
    assert create_db_engine("postgresql://" + SUPABASE_POOLER).dialect.driver == "psycopg"


def test_sqlite_engine_runs_queries():
    with create_db_engine("sqlite://").connect() as connection:
        assert connection.execute(text("select 1")).scalar_one() == 1


def test_sqlite_options_allow_several_threads():
    # Base en mémoire (tests) : une seule connexion partagée ; fichier : connexions ordinaires
    assert engine_options("sqlite://")["poolclass"] is StaticPool
    assert "poolclass" not in engine_options("sqlite:///coach.db")
    for url in ("sqlite://", "sqlite:///coach.db"):
        assert engine_options(url)["connect_args"] == {"check_same_thread": False}


def test_sqlite_enforces_foreign_keys():
    with create_db_engine("sqlite://").connect() as connection:
        assert connection.execute(text("pragma foreign_keys")).scalar_one() == 1
