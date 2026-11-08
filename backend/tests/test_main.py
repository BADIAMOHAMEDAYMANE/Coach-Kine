from app.main import app
from fastapi.testclient import TestClient

from coach_contracts.conventions import SCHEMA_VERSION

client = TestClient(app)


def test_health_answers_without_database():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "schema_version": SCHEMA_VERSION}


def test_openapi_is_published():
    # Le détail de l'API est publié sur /docs (contrat C2)
    assert client.get("/openapi.json").status_code == 200
