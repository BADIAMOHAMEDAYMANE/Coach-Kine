"""POST /auth/login et GET /me (tâche M4.4)."""

from fastapi import APIRouter

from app.auth import CurrentUser, SettingsDep, create_access_token, spend_password_check_time, verify_password
from app.errors import ERROR_RESPONSES, ApiException
from app.models import UsageEventType
from app.repository import RepositoryDep
from coach_contracts.api import ApiError, LoginRequest, TokenResponse, UserOut

router = APIRouter(tags=["authentification"])


@router.post(
    "/auth/login",
    response_model=TokenResponse,
    responses={
        401: {"model": ApiError, "description": "E-mail ou mot de passe incorrect (INVALID_CREDENTIALS)"},
        403: {"model": ApiError, "description": "Compte désactivé (ACCOUNT_DISABLED)"},
    },
)
def login(body: LoginRequest, repo: RepositoryDep, settings: SettingsDep) -> TokenResponse:
    """Échange e-mail et mot de passe contre un jeton, à envoyer ensuite dans `Authorization: Bearer <jeton>`."""
    user = repo.get_user_by_email(body.email)
    if user is None:
        spend_password_check_time(body.password)
        raise ApiException(401, "INVALID_CREDENTIALS", "E-mail ou mot de passe incorrect")
    if not verify_password(body.password, user.password_hash):
        raise ApiException(401, "INVALID_CREDENTIALS", "E-mail ou mot de passe incorrect")
    if not user.active:
        raise ApiException(403, "ACCOUNT_DISABLED", "Ce compte est désactivé")

    repo.add_event(UsageEventType.LOGIN, user_id=user.id)
    repo.commit()
    return TokenResponse(access_token=create_access_token(user.id, settings), role=user.role)


@router.get("/me", response_model=UserOut, responses=ERROR_RESPONSES)
def me(user: CurrentUser) -> UserOut:
    """Compte connecté."""
    return UserOut.model_validate(user, from_attributes=True)
