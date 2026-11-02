"""C6 — Événements envoyés par le backend aux workflows n8n.

Règle de confidentialité : uniquement des identifiants et des chiffres, jamais de nom,
d'e-mail, de commentaire ni de contenu vidéo. n8n récupère le reste par l'API si besoin.
"""

from typing import Literal
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, Field

from .api import UsageStats
from .conventions import SCHEMA_VERSION, Exercise, Status


class AnalysisCompleted(BaseModel):
    """Workflow W1 : notifier le kiné qu'une analyse de son patient est terminée."""

    schema_version: Literal["1.0"] = SCHEMA_VERSION
    event: Literal["analysis.completed"] = "analysis.completed"
    occurred_at: AwareDatetime
    video_id: UUID
    patient_id: UUID
    kine_id: UUID | None = None
    exercise: Exercise
    status: Literal[Status.DONE, Status.FAILED]
    repetitions: int = Field(ge=0)
    correct: int = Field(ge=0)


class WeeklyUsageReport(BaseModel):
    """Workflow W2 : rapport d'usage hebdomadaire envoyé aux administrateurs."""

    schema_version: Literal["1.0"] = SCHEMA_VERSION
    event: Literal["usage.weekly_report"] = "usage.weekly_report"
    occurred_at: AwareDatetime
    stats: UsageStats
