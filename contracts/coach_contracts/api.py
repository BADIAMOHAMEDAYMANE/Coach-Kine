"""C2 — Schémas des requêtes et réponses de l'API REST (FastAPI).

Ces modèles sont utilisés tels quels par le backend (response_model=...) et par le client
du frontend. La liste des routes est dans docs/contrats/C2-api.md ; FastAPI publie le
détail sur /docs (OpenAPI).
"""

from datetime import date
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, Field

from .analysis import AnalysisResult
from .conventions import Exercise, Role, Status

EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


class ApiError(BaseModel):
    """Format unique de toutes les erreurs HTTP (4xx, 5xx)."""

    code: str = Field(description="ex. NOT_FOUND, FORBIDDEN, VALIDATION_ERROR")
    detail: str


# ---------------------------------------------------------------- Authentification et comptes
class LoginRequest(BaseModel):
    email: str = Field(pattern=EMAIL_PATTERN)
    password: str = Field(min_length=8)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: Role


class UserOut(BaseModel):
    id: UUID
    email: str
    full_name: str
    role: Role
    active: bool = True


class PatientCreate(BaseModel):
    """Le kiné ajoute un patient par e-mail."""

    email: str = Field(pattern=EMAIL_PATTERN)
    full_name: str = Field(min_length=1)


# ---------------------------------------------------------------- Programmes
class ProgramItem(BaseModel):
    exercise: Exercise
    sets: int = Field(ge=1, le=10)
    reps: int = Field(ge=1, le=50)
    frequency_per_week: int = Field(ge=1, le=14)
    instructions: str = ""


class Program(BaseModel):
    patient_id: UUID
    items: list[ProgramItem]
    updated_at: AwareDatetime


# ---------------------------------------------------------------- Vidéos, résultats, commentaires
class Feedback(BaseModel):
    """Message du catalogue C5 associé à une erreur d'une répétition."""

    rep_index: int = Field(ge=1)
    code: str
    message_fr: str
    advice_fr: str


class CommentIn(BaseModel):
    text: str = Field(min_length=1, max_length=2000)


class CommentOut(BaseModel):
    id: UUID
    video_id: UUID
    kine_id: UUID
    text: str
    created_at: AwareDatetime


class VideoOut(BaseModel):
    id: UUID
    patient_id: UUID
    exercise: Exercise
    status: Status
    uploaded_at: AwareDatetime
    duration_s: float | None = None


class VideoDetail(VideoOut):
    analysis: AnalysisResult | None = None
    feedback: list[Feedback] = Field(default_factory=list)
    annotated_video_url: str | None = None
    comments: list[CommentOut] = Field(default_factory=list)


# ---------------------------------------------------------------- Statistiques admin (agrégées uniquement)
class KineUsage(BaseModel):
    kine_id: UUID
    patients: int = Field(ge=0)
    videos: int = Field(ge=0)


class WeekUsage(BaseModel):
    week_start: date
    videos: int = Field(ge=0)
    minutes_analyzed: float = Field(ge=0)


class UsageStats(BaseModel):
    """Aucun contenu : ni vidéo, ni résultat, ni commentaire, ni nom de patient."""

    period_start: date
    period_end: date
    active_users: int = Field(ge=0)
    videos_uploaded: int = Field(ge=0)
    minutes_analyzed: float = Field(ge=0)
    by_kine: list[KineUsage] = Field(default_factory=list)
    by_week: list[WeekUsage] = Field(default_factory=list)
