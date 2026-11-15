"""Authentification (tâche M4.4) : mots de passe hachés (bcrypt), jeton JWT, contrôle du rôle à chaque route.

Le rôle est relu en base à chaque requête (pas dans le jeton) : un compte désactivé ou un rôle modifié
prend effet immédiatement, sans attendre l'expiration du jeton.
"""

import uuid
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from functools import cache
from typing import Annotated

import bcrypt
import jwt
from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import Settings
from app.errors import ApiException, unauthorized
from app.models import User
from app.repository import RepositoryDep
from coach_contracts.conventions import Role

ALGORITHM = "HS256"
BCRYPT_ROUNDS = 12  # coût du hachage (abaissé dans les tests pour aller plus vite)
MAX_PASSWORD_BYTES = 72  # bcrypt n'utilise que les 72 premiers octets : au-delà, refus explicite
# Valeur qui ne correspond à aucun mot de passe : compte créé sans mot de passe (patient ajouté par un kiné)
UNUSABLE_PASSWORD = "!"

_bearer = HTTPBearer(auto_error=False, description="Jeton renvoyé par POST /auth/login")


# ---------------------------------------------------------------- Mots de passe
def hash_password(password: str) -> str:
    data = password.encode()
    if len(data) > MAX_PASSWORD_BYTES:
        raise ValueError(f"mot de passe trop long ({MAX_PASSWORD_BYTES} octets au plus)")
    return bcrypt.hashpw(data, bcrypt.gensalt(rounds=BCRYPT_ROUNDS)).decode()


def verify_password(password: str, password_hash: str) -> bool:
    data = password.encode()
    if len(data) > MAX_PASSWORD_BYTES or not password_hash.startswith("$2"):
        return False
    try:
        return bcrypt.checkpw(data, password_hash.encode())
    except ValueError:  # empreinte mal formée
        return False


@cache
def _dummy_hash() -> str:
    return hash_password("mot-de-passe-factice")


def spend_password_check_time(password: str) -> None:
    """Même durée de vérification qu'un vrai compte : on ne devine pas les e-mails existants au temps de réponse."""
    verify_password(password, _dummy_hash())


# ---------------------------------------------------------------- Jetons
def create_access_token(user_id: uuid.UUID, settings: Settings, now: datetime | None = None) -> str:
    now = now or datetime.now(UTC)
    payload = {"sub": str(user_id), "iat": now, "exp": now + timedelta(minutes=settings.jwt_expire_minutes)}
    return jwt.encode(payload, settings.jwt_secret, algorithm=ALGORITHM)


def read_access_token(token: str, settings: Settings) -> uuid.UUID:
    """Identifiant du compte ; jwt.InvalidTokenError ou ValueError si le jeton est invalide ou expiré."""
    payload = jwt.decode(token, settings.jwt_secret, algorithms=[ALGORITHM], options={"require": ["exp", "sub"]})
    return uuid.UUID(payload["sub"])


# ---------------------------------------------------------------- Dépendances FastAPI
def get_settings_dep(request: Request) -> Settings:
    return request.app.state.settings


SettingsDep = Annotated[Settings, Depends(get_settings_dep)]


def current_user(
    repo: RepositoryDep,
    settings: SettingsDep,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> User:
    if credentials is None:
        raise unauthorized("Jeton d'accès manquant : se connecter avec POST /auth/login")
    try:
        user_id = read_access_token(credentials.credentials, settings)
    except (jwt.InvalidTokenError, ValueError):
        raise unauthorized("Jeton d'accès invalide ou expiré : se reconnecter") from None
    user = repo.get_user(user_id)
    if user is None:
        raise unauthorized("Compte introuvable : se reconnecter")
    if not user.active:
        raise ApiException(403, "ACCOUNT_DISABLED", "Ce compte est désactivé")
    return user


CurrentUser = Annotated[User, Depends(current_user)]


def require_role(*roles: Role) -> Callable[[User], User]:
    """Dépendance qui n'accepte que les rôles indiqués (403 FORBIDDEN sinon)."""
    allowed = ", ".join(role.value for role in roles)

    def check(user: CurrentUser) -> User:
        if user.role not in roles:
            raise ApiException(403, "FORBIDDEN", f"Accès réservé au rôle : {allowed}")
        return user

    return check


PatientUser = Annotated[User, Depends(require_role(Role.PATIENT))]
KineUser = Annotated[User, Depends(require_role(Role.KINE))]
PatientOrKineUser = Annotated[User, Depends(require_role(Role.PATIENT, Role.KINE))]
