"""Format unique des erreurs de l'API : ApiError {code, detail} (contrat C2), pour toutes les réponses 4xx et 5xx.

Codes renvoyés par le backend (liste aussi dans backend/README.md, pour le frontend) :
VALIDATION_ERROR (422), INVALID_CREDENTIALS (401), UNAUTHORIZED (401), ACCOUNT_DISABLED (403), FORBIDDEN (403),
NOT_FOUND (404), METHOD_NOT_ALLOWED (405), CONFLICT (409), VIDEO_TOO_LARGE (413), UNSUPPORTED_FORMAT (415),
VIDEO_TOO_LONG (422), INTERNAL_ERROR (500).
"""

import logging
from collections.abc import Mapping

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from coach_contracts.api import ApiError

logger = logging.getLogger(__name__)

# Codes des erreurs levées par le routage lui-même (adresse inconnue, mauvaise méthode…)
_HTTP_CODES = {
    400: ("BAD_REQUEST", "Requête invalide"),
    401: ("UNAUTHORIZED", "Authentification requise"),
    403: ("FORBIDDEN", "Accès refusé"),
    404: ("NOT_FOUND", "Ressource introuvable"),
    405: ("METHOD_NOT_ALLOWED", "Méthode non autorisée pour cette adresse"),
}

# Réponses d'erreur décrites dans la documentation OpenAPI (/docs)
ERROR_RESPONSES: dict[int | str, dict] = {
    401: {"model": ApiError, "description": "Jeton absent, invalide ou expiré (UNAUTHORIZED)"},
    403: {"model": ApiError, "description": "Rôle non autorisé (FORBIDDEN) ou compte désactivé (ACCOUNT_DISABLED)"},
    422: {"model": ApiError, "description": "Requête invalide (VALIDATION_ERROR)"},
}


class ApiException(Exception):
    """Erreur métier, convertie en réponse ApiError."""

    def __init__(self, status_code: int, code: str, detail: str, headers: Mapping[str, str] | None = None) -> None:
        super().__init__(detail)
        self.status_code = status_code
        self.code = code
        self.detail = detail
        self.headers = dict(headers or {})


def unauthorized(detail: str) -> ApiException:
    return ApiException(401, "UNAUTHORIZED", detail, headers={"WWW-Authenticate": "Bearer"})


def error_response(status_code: int, code: str, detail: str, headers: Mapping[str, str] | None = None) -> JSONResponse:
    body = ApiError(code=code, detail=detail).model_dump()
    return JSONResponse(body, status_code=status_code, headers=dict(headers or {}))


def install_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(ApiException, _api_exception)
    app.add_exception_handler(StarletteHTTPException, _http_exception)
    app.add_exception_handler(RequestValidationError, _validation_error)
    app.add_exception_handler(Exception, _internal_error)


async def _api_exception(_request: Request, exc: ApiException) -> JSONResponse:
    return error_response(exc.status_code, exc.code, exc.detail, exc.headers)


async def _http_exception(_request: Request, exc: StarletteHTTPException) -> JSONResponse:
    code, default_detail = _HTTP_CODES.get(exc.status_code, (f"HTTP_{exc.status_code}", "Erreur HTTP"))
    # Les textes anglais par défaut de Starlette (« Not Found »…) sont remplacés par un texte en français.
    detail = default_detail if exc.status_code in _HTTP_CODES else str(exc.detail)
    return error_response(exc.status_code, code, detail, getattr(exc, "headers", None))


async def _validation_error(_request: Request, exc: RequestValidationError) -> JSONResponse:
    problems = []
    for error in exc.errors()[:3]:
        location = ".".join(str(part) for part in error.get("loc", ())[1:]) or "requête"
        problems.append(f"{location} : {error.get('msg', 'valeur invalide')}")
    return error_response(422, "VALIDATION_ERROR", "Requête invalide — " + " ; ".join(problems))


async def _internal_error(_request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Erreur interne", exc_info=exc)
    return error_response(500, "INTERNAL_ERROR", "Erreur interne du serveur")
