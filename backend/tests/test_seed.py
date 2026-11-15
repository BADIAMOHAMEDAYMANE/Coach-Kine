"""M4.7 : chargement des comptes de démo (seed.json, contrat C7) quand DEMO_MODE=1."""

import json
import uuid
from dataclasses import replace

import pytest
from app.main import create_app
from app.models import Program, User
from app.repository import Repository
from app.seed import SEED_FILE, load_demo_seed
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from coach_contracts.conventions import Role

SEED = json.loads(SEED_FILE.read_text(encoding="utf-8"))


@pytest.fixture
def demo_settings(settings, tmp_path):
    # Base dans un fichier : elle survit au redémarrage de l'application
    return replace(settings, database_url=f"sqlite:///{tmp_path / 'demo.db'}", demo_mode=True)


def count(client, model) -> int:
    with client.app.state.sessionmaker() as session:
        return session.scalar(select(func.count()).select_from(model))


def test_demo_accounts_can_log_in(demo_settings):
    with TestClient(create_app(demo_settings)) as client:
        for user in SEED["users"]:
            response = client.post("/auth/login", json={"email": user["email"], "password": user["password"]})
            assert response.status_code == 200, user["email"]
            assert response.json()["role"] == user["role"]


def test_demo_links_and_programs_are_loaded(demo_settings):
    kine = next(u for u in SEED["users"] if u["role"] == "kine")
    with TestClient(create_app(demo_settings)) as client:
        token = client.post("/auth/login", json={"email": kine["email"], "password": kine["password"]}).json()
        patients = client.get("/kine/patients", headers={"Authorization": f"Bearer {token['access_token']}"}).json()
        assert {p["id"] for p in patients} == {link["patient_id"] for link in SEED["links"]}
        assert count(client, Program) == len(SEED["programs"])


def test_restarting_does_not_duplicate_demo_data(demo_settings):
    for _ in range(2):
        with TestClient(create_app(demo_settings)) as client:
            assert count(client, User) == len(SEED["users"])
            assert count(client, Program) == len(SEED["programs"])


def test_existing_accounts_are_never_modified(client, accounts):
    # Un compte déjà créé avec l'e-mail d'un compte de démo est gardé tel quel ; ses liens de démo sont ignorés
    kine_email = next(u["email"] for u in SEED["users"] if u["role"] == "kine")
    existing = accounts.create(Role.KINE, email=kine_email)
    with accounts.repo() as repo:
        added = load_demo_seed(repo)
    assert added == len(SEED["users"]) - 1
    with accounts.repo() as repo:
        assert repo.get_user_by_email(kine_email).id == existing.id
        assert all(repo.kine_of(uuid.UUID(link["patient_id"])) is None for link in SEED["links"])


def test_no_demo_data_without_demo_mode(client):
    assert count(client, User) == 0


def test_seed_loads_into_an_empty_database(client):
    with client.app.state.sessionmaker() as session:
        assert load_demo_seed(Repository(session)) == len(SEED["users"])
    assert count(client, User) == len(SEED["users"])
