"""Outils communs aux tests de l'API : application sur SQLite en mémoire, stockage local temporaire, comptes.

TEST_DATABASE_URL rejoue les mêmes tests sur PostgreSQL (M4.13), par exemple sur un conteneur jetable :
    docker run -d --rm --name coach-test-db -e POSTGRES_PASSWORD=test -p 55432:5432 postgres:16
    TEST_DATABASE_URL=postgresql://postgres:test@localhost:55432/postgres python -m pytest
La base est vidée avant chaque test : ne jamais y mettre l'adresse d'une base qui contient des données.
"""

import os
import struct
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import replace

import pytest
from app import auth
from app.config import Settings
from app.db import Base, create_db_engine
from app.main import create_app
from app.models import UsageEvent, User
from app.repository import Repository
from fastapi.testclient import TestClient

from coach_contracts.api import ProgramItem
from coach_contracts.conventions import Exercise, Role

TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL", "").strip()
JWT_SECRET = "secret-de-test-assez-long-pour-hs256-0123456789"
PASSWORD = "mot-de-passe-123"
FRONTEND = "http://localhost:3000"


@pytest.fixture(autouse=True)
def fast_bcrypt(monkeypatch):
    # Coût minimal de bcrypt : mêmes vérifications, tests beaucoup plus rapides
    monkeypatch.setattr(auth, "BCRYPT_ROUNDS", 4)


@pytest.fixture
def settings(tmp_path) -> Settings:
    if TEST_DATABASE_URL:
        # Même point de départ que la base SQLite en mémoire : aucune table, l'application les crée au démarrage
        engine = create_db_engine(TEST_DATABASE_URL)
        Base.metadata.drop_all(engine)
        engine.dispose()
    return Settings(
        database_url=TEST_DATABASE_URL or "sqlite://",
        storage_dir=str(tmp_path / "storage"),
        jwt_secret=JWT_SECRET,
        allowed_origins=(FRONTEND,),
    )


@pytest.fixture
def client(settings):
    with TestClient(create_app(settings)) as client:
        yield client


class Accounts:
    """Crée des comptes directement en base, puis s'y connecte par l'API."""

    password = PASSWORD

    def __init__(self, client: TestClient) -> None:
        self.client = client

    @contextmanager
    def repo(self) -> Iterator[Repository]:
        with self.client.app.state.sessionmaker() as session:
            yield Repository(session)

    def create(
        self,
        role: Role,
        *,
        email: str | None = None,
        active: bool = True,
        kine: User | None = None,
        program: tuple[Exercise, ...] = tuple(Exercise),
    ) -> User:
        """Compte de test ; un patient reçoit un programme avec ces exercices (les deux par défaut, () : aucun)."""
        with self.repo() as repo:
            user = repo.add_user(
                email=email or f"{role.value}-{uuid.uuid4().hex[:8]}@demo.local",
                full_name=f"{role.value.capitalize()} {uuid.uuid4().hex[:4]}",
                role=role,
                password_hash=auth.hash_password(PASSWORD),
            )
            user.active = active
            if kine is not None:
                repo.link_patient(user.id, kine.id)
            if role == Role.PATIENT and program:
                items = [ProgramItem(exercise=e, sets=3, reps=10, frequency_per_week=3) for e in program]
                repo.set_program(user.id, items)
            repo.commit()
            return user

    def kine_of(self, patient_id: uuid.UUID) -> uuid.UUID | None:
        with self.repo() as repo:
            return repo.kine_of(patient_id)

    def events(self) -> list[UsageEvent]:
        with self.repo() as repo:
            return list(repo.events())

    def headers(self, user: User) -> dict[str, str]:
        response = self.client.post("/auth/login", json={"email": user.email, "password": PASSWORD})
        assert response.status_code == 200, response.text
        return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture
def accounts(client) -> Accounts:
    return Accounts(client)


@pytest.fixture
def start_api(settings):
    """Démarre l'API avec une IA de test et d'autres réglages : with start_api(analyzer) as (client, accounts): …"""

    @contextmanager
    def start(analyzer=None, **changes) -> Iterator[tuple[TestClient, Accounts]]:
        with TestClient(create_app(replace(settings, **changes), analyzer=analyzer)) as client:
            yield client, Accounts(client)

    return start


def _box(kind: bytes, payload: bytes) -> bytes:
    return struct.pack(">I4s", 8 + len(payload), kind) + payload


def fake_mp4(duration_s: float, *, version: int = 0, padding: int = 16) -> bytes:
    """Petit fichier MP4 / QuickTime dont l'en-tête annonce cette durée (moov après mdat, comme un téléphone)."""
    timescale = 600
    duration = round(duration_s * timescale)
    if version == 1:
        mvhd = bytes([1, 0, 0, 0]) + struct.pack(">QQIQ", 0, 0, timescale, duration)
    else:
        mvhd = bytes([0, 0, 0, 0]) + struct.pack(">IIII", 0, 0, timescale, duration)
    mvhd += bytes(80)  # suite de l'en-tête (débit, volume, matrice…), non lue
    ftyp = _box(b"ftyp", b"isom" + bytes(4) + b"isommp42")
    return ftyp + _box(b"mdat", bytes(padding)) + _box(b"moov", _box(b"mvhd", mvhd))


@pytest.fixture
def mp4():
    return fake_mp4
