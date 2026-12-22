"""M4.4 : connexion, jeton JWT, mots de passe hachés, contrôle du rôle, GET /me."""

import uuid
from datetime import UTC, datetime, timedelta

import jwt
import pytest
from app.auth import UNUSABLE_PASSWORD, create_access_token, hash_password, read_access_token, verify_password
from app.models import UsageEventType, User
from sqlalchemy import select

from coach_contracts.conventions import Role


def login(client, email, password):
    return client.post("/auth/login", json={"email": email, "password": password})


def test_login_returns_a_token_for_the_account(client, accounts, settings):
    patient = accounts.create(Role.PATIENT)
    response = login(client, patient.email, accounts.password)
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["role"] == "patient"
    assert read_access_token(body["access_token"], settings) == patient.id


def test_login_ignores_email_case(client, accounts):
    kine = accounts.create(Role.KINE, email="kine.casse@demo.local")
    assert login(client, "Kine.Casse@DEMO.local", accounts.password).status_code == 200
    assert kine.email == "kine.casse@demo.local"


@pytest.mark.parametrize("wrong", ["mauvais-mot-de-passe", "inconnu"])
def test_wrong_credentials_give_the_same_answer(client, accounts, wrong):
    patient = accounts.create(Role.PATIENT)
    email, password = (patient.email, wrong) if wrong != "inconnu" else ("inconnu@demo.local", accounts.password)
    response = login(client, email, password)
    assert response.status_code == 401
    assert response.json() == {"code": "INVALID_CREDENTIALS", "detail": "E-mail ou mot de passe incorrect"}


def test_disabled_account_cannot_log_in(client, accounts):
    patient = accounts.create(Role.PATIENT, active=False)
    response = login(client, patient.email, accounts.password)
    assert response.status_code == 403
    assert response.json()["code"] == "ACCOUNT_DISABLED"


def test_passwords_are_stored_hashed(client, accounts):
    patient = accounts.create(Role.PATIENT)
    with client.app.state.sessionmaker() as session:
        stored = session.scalar(select(User.password_hash).where(User.id == patient.id))
    assert stored != accounts.password
    assert stored.startswith("$2")
    assert verify_password(accounts.password, stored)


def test_login_is_counted_for_admin_statistics(client, accounts):
    patient = accounts.create(Role.PATIENT)
    accounts.headers(patient)
    events = accounts.events()
    assert [(e.event_type, e.user_id) for e in events] == [(UsageEventType.LOGIN, patient.id)]


# ---------------------------------------------------------------- GET /me et jeton
def test_me_returns_the_connected_account(client, accounts):
    kine = accounts.create(Role.KINE)
    response = client.get("/me", headers=accounts.headers(kine))
    assert response.status_code == 200
    assert response.json() == {
        "id": str(kine.id),
        "email": kine.email,
        "full_name": kine.full_name,
        "role": "kine",
        "active": True,
    }


def test_me_requires_a_token(client):
    response = client.get("/me")
    assert response.status_code == 401
    assert response.json()["code"] == "UNAUTHORIZED"
    assert response.headers["www-authenticate"] == "Bearer"


def test_expired_forged_or_malformed_tokens_are_refused(client, accounts, settings):
    patient = accounts.create(Role.PATIENT)
    expired = create_access_token(patient.id, settings, now=datetime.now(UTC) - timedelta(days=1))
    forged = jwt.encode({"sub": str(patient.id), "exp": datetime.now(UTC) + timedelta(hours=1)}, "x" * 48)
    unknown_account = create_access_token(uuid.uuid4(), settings)
    for token in (expired, forged, unknown_account, "pas-un-jeton"):
        response = client.get("/me", headers={"Authorization": f"Bearer {token}"})
        assert response.status_code == 401, token
        assert response.json()["code"] == "UNAUTHORIZED"


def test_token_of_an_account_disabled_afterwards_is_refused(client, accounts, settings):
    patient = accounts.create(Role.PATIENT, active=False)
    token = create_access_token(patient.id, settings)
    response = client.get("/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 403
    assert response.json()["code"] == "ACCOUNT_DISABLED"


# ---------------------------------------------------------------- Contrôle du rôle
@pytest.mark.parametrize(
    "role, method, path",
    [
        (Role.PATIENT, "GET", "/kine/patients"),
        (Role.ADMIN, "GET", "/kine/patients"),
        (Role.KINE, "POST", "/videos"),
        (Role.ADMIN, "GET", "/videos"),
    ],
)
def test_each_route_checks_the_role(client, accounts, role, method, path):
    user = accounts.create(role)
    response = client.request(method, path, headers=accounts.headers(user))
    assert response.status_code == 403
    assert response.json()["code"] == "FORBIDDEN"


# ---------------------------------------------------------------- Mots de passe
def test_password_longer_than_bcrypt_limit_is_refused():
    with pytest.raises(ValueError, match="72"):
        hash_password("é" * 40)  # 80 octets
    assert verify_password("é" * 40, hash_password("court-mais-ok")) is False


def test_unusable_password_never_matches():
    assert verify_password("n'importe-quoi", UNUSABLE_PASSWORD) is False
