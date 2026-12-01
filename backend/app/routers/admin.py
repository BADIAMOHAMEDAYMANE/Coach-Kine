"""GET /admin/usage : statistiques d'usage pour l'administrateur (tâche M4.12).

Chiffres agrégés seulement (UsageStats, C2), calculés depuis la table usage_events (C3) : jamais de vidéo,
de résultat, de commentaire ni de nom de patient. Toutes les routes /admin/* sont réservées au rôle admin.
Calcul et règles de comptage : app/services/usage.py.
"""

from datetime import UTC, date, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.auth import require_role
from app.errors import ERROR_RESPONSES, ApiException
from app.repository import RepositoryDep
from app.services.usage import PeriodError, resolve_period, usage_stats
from coach_contracts.api import UsageStats
from coach_contracts.conventions import Role

router = APIRouter(prefix="/admin", tags=["administration"], dependencies=[Depends(require_role(Role.ADMIN))])

PeriodStart = Annotated[
    date | None, Query(description="Premier jour de la période (UTC, inclus). Par défaut : lundi d'il y a 3 semaines")
]
PeriodEnd = Annotated[
    date | None, Query(description="Dernier jour de la période (UTC, inclus). Par défaut : aujourd'hui")
]


@router.get("/usage", responses=ERROR_RESPONSES)
def usage(repo: RepositoryDep, start: PeriodStart = None, end: PeriodEnd = None) -> UsageStats:
    """Statistiques d'usage agrégées de la période (par défaut : les 4 dernières semaines, semaine en cours comprise).

    Exemple : `GET /admin/usage?start=2026-11-09&end=2026-11-15`. Période de 366 jours au plus ;
    semaines du lundi au dimanche. Aucun contenu : ni vidéo, ni résultat, ni commentaire, ni nom de patient.
    """
    try:
        start, end = resolve_period(start, end, today=datetime.now(UTC).date())
    except PeriodError as exc:
        raise ApiException(422, "VALIDATION_ERROR", str(exc)) from None
    return usage_stats(repo, start, end)
