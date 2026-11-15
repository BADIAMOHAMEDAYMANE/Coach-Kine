"""M4.3 (application, configuration, base, format des erreurs) et M4.7 (CORS)."""

import pytest
from app.config import ConfigError, Settings
from app.main import create_app
from fastapi.testclient import TestClient
from sqlalchemy import inspect

from coach_contracts.conventions import SCHEMA_VERSION

C2_ROUTES = {"/health", "/auth/login", "/me", "/kine/patients", "/videos"}
C3_TABLES = {"users", "patient_links", "programs", "videos", "analyses", "comments", "usage_events"}


def test_health_answers(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "schema_version": SCHEMA_VERSION}


def test_openapi_publishes_the_routes_of_this_sprint(client):
    assert C2_ROUTES <= set(client.get("/openapi.json").json()["paths"])


def test_tables_are_created_at_startup(client):
    with client.app.state.sessionmaker() as session:
        assert C3_TABLES <= set(inspect(session.get_bind()).get_table_names())


def test_settings_are_read_from_environment(monkeypatch, tmp_path, settings):
    monkeypatch.setenv("DATABASE_URL", "sqlite://")
    monkeypatch.setenv("JWT_SECRET", settings.jwt_secret)
    monkeypatch.setenv("STORAGE_DIR", str(tmp_path))
    with TestClient(create_app()) as client:
        assert client.get("/health").status_code == 200
        assert client.app.state.settings.storage_dir == str(tmp_path)


def test_short_jwt_secret_is_refused():
    with pytest.raises(ConfigError, match="JWT_SECRET"):
        create_app(Settings(database_url="sqlite://", jwt_secret="change-me"))


# ---------------------------------------------------------------- Format ApiError pour toutes les erreurs
def test_unknown_route_uses_api_error_format(client):
    response = client.get("/inconnue")
    assert response.status_code == 404
    assert response.json() == {"code": "NOT_FOUND", "detail": "Ressource introuvable"}


def test_wrong_method_uses_api_error_format(client):
    response = client.delete("/health")
    assert response.status_code == 405
    assert response.json()["code"] == "METHOD_NOT_ALLOWED"


def test_validation_error_uses_api_error_format(client):
    response = client.post("/auth/login", json={"email": "pas-un-email", "password": "court"})
    assert response.status_code == 422
    body = response.json()
    assert body["code"] == "VALIDATION_ERROR"
    assert "email" in body["detail"]


def test_internal_error_uses_api_error_format(settings):
    app = create_app(settings)

    @app.get("/panne")
    def broken():
        raise RuntimeError("panne simulée")

    with TestClient(app, raise_server_exceptions=False) as client:
        response = client.get("/panne")
    assert response.status_code == 500
    assert response.json() == {"code": "INTERNAL_ERROR", "detail": "Erreur interne du serveur"}


# ---------------------------------------------------------------- CORS (M4.7)
def test_cors_allows_the_frontend_origin(client, settings):
    (frontend,) = settings.allowed_origins
    preflight = client.options(
        "/videos",
        headers={
            "Origin": frontend,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "authorization",
        },
    )
    assert preflight.status_code == 200
    assert preflight.headers["access-control-allow-origin"] == frontend
    assert client.get("/health", headers={"Origin": frontend}).headers["access-control-allow-origin"] == frontend


def test_cors_refuses_other_origins(client):
    response = client.get("/health", headers={"Origin": "https://pirate.example"})
    assert "access-control-allow-origin" not in response.headers
