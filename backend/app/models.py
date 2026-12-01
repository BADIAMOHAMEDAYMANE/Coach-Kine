"""Tables de la base (contrat C3) : source de vérité du schéma. Plan lisible : backend/README.md.

Mêmes tables en local (PostgreSQL du Compose), en ligne (Supabase PostgreSQL) et dans les tests (SQLite).
Règles du contrat C3 :
- les vidéos ne sont pas en base : seule leur clé dans le stockage y figure (videos.storage_key) ;
- analyses.result_json stocke l'AnalysisResult (C4) tel quel ; analyses.model_version en est extrait ;
- usage_events est la seule source de l'espace admin : des identifiants et des chiffres, aucun contenu.
Les colonnes JSON sont validées par les modèles de coach_contracts, jamais redéfinis ici.
"""

import uuid
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from pydantic import TypeAdapter
from sqlalchemy import (
    JSON,
    CheckConstraint,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Index,
    String,
    Text,
    TypeDecorator,
    Uuid,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.engine import Dialect, Engine
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates
from sqlalchemy.types import TypeEngine

from app.db import Base
from coach_contracts.analysis import AnalysisResult
from coach_contracts.api import ProgramItem
from coach_contracts.conventions import Exercise, Role, Status


# ---------------------------------------------------------------- Types de colonnes
class UTCDateTime(TypeDecorator[datetime]):
    """Date avec fuseau, toujours en UTC (C1). SQLite ne conserve pas le fuseau : il est rétabli à la lecture."""

    impl = DateTime(timezone=True)
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect: Dialect) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            raise ValueError("date sans fuseau horaire : utiliser datetime.now(UTC)")
        return value.astimezone(UTC)

    def process_result_value(self, value: datetime | None, dialect: Dialect) -> datetime | None:
        if value is None:
            return None
        return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


class ContractJSON(TypeDecorator[Any]):
    """JSON validé par un format de coach_contracts à l'écriture comme à la lecture (JSONB sous PostgreSQL)."""

    impl = JSON
    cache_ok = True

    def __init__(self, schema: Any) -> None:
        super().__init__()
        self.schema = schema  # attribut nommé comme le paramètre : sert à la clé de cache de SQLAlchemy
        self._adapter = TypeAdapter(schema)

    def load_dialect_impl(self, dialect: Dialect) -> TypeEngine[Any]:
        return dialect.type_descriptor(JSONB() if dialect.name == "postgresql" else JSON())

    def process_bind_param(self, value: Any, dialect: Dialect) -> Any:
        if value is None:
            return None
        return self._adapter.dump_python(self._adapter.validate_python(value), mode="json")

    def process_result_value(self, value: Any, dialect: Dialect) -> Any:
        return None if value is None else self._adapter.validate_python(value)


def _enum(enum_class: type[StrEnum], name: str) -> Enum:
    """Énumération stockée par sa valeur (« patient », pas « PATIENT ») dans un VARCHAR + CHECK.

    Pas de type ENUM PostgreSQL : schéma identique sous SQLite, et une nouvelle valeur ne demande
    qu'une modification de contrainte.
    """
    return Enum(
        enum_class,
        name=name,
        native_enum=False,
        create_constraint=True,
        length=32,
        validate_strings=True,
        values_callable=lambda members: [member.value for member in members],
    )


def _now() -> datetime:
    return datetime.now(UTC)


_PROGRAM_ITEMS = TypeAdapter(list[ProgramItem])


# ---------------------------------------------------------------- Comptes et liens
class User(Base):
    """Compte patient, kiné ou admin. Un compte n'est jamais supprimé par l'application : il est désactivé."""

    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(320), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    full_name: Mapped[str] = mapped_column(String(200))
    role: Mapped[Role] = mapped_column(_enum(Role, "role"))
    active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=_now)

    @validates("email")
    def _normalize_email(self, _key: str, email: str) -> str:
        # Unicité insensible à la casse : « Kine@Demo.local » et « kine@demo.local » sont le même compte.
        return email.strip().lower()


class PatientLink(Base):
    """Rattachement d'un patient à son kiné. Un seul kiné par patient : patient_id est la clé primaire."""

    __tablename__ = "patient_links"
    __table_args__ = (CheckConstraint("patient_id <> kine_id", name="distinct_users"),)

    patient_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    kine_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=_now)


class Program(Base):
    """Programme d'un patient : liste de ProgramItem (C2), remplacée en entier à chaque mise à jour."""

    __tablename__ = "programs"

    patient_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    items: Mapped[list[ProgramItem]] = mapped_column(ContractJSON(list[ProgramItem]))
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime, default=_now, onupdate=_now)

    @validates("items")
    def _check_items(self, _key: str, items: Any) -> list[ProgramItem]:
        return _PROGRAM_ITEMS.validate_python(items)


# ---------------------------------------------------------------- Vidéos, analyses, commentaires
class Video(Base):
    """Vidéo envoyée par un patient. Le fichier est dans le stockage (local ou Supabase), pas en base."""

    __tablename__ = "videos"
    __table_args__ = (
        CheckConstraint("duration_s IS NULL OR duration_s >= 0", name="duration_s_positive"),
        Index("ix_videos_patient_id_uploaded_at", "patient_id", "uploaded_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    patient_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    exercise: Mapped[Exercise] = mapped_column(_enum(Exercise, "exercise"))
    status: Mapped[Status] = mapped_column(_enum(Status, "status"), default=Status.PENDING)
    storage_key: Mapped[str] = mapped_column(String(255), unique=True)
    duration_s: Mapped[float | None] = mapped_column(Float)
    uploaded_at: Mapped[datetime] = mapped_column(UTCDateTime, default=_now)

    analysis: Mapped["Analysis | None"] = relationship(
        back_populates="video", cascade="all, delete-orphan", passive_deletes=True
    )
    comments: Mapped[list["Comment"]] = relationship(
        back_populates="video", cascade="all, delete-orphan", passive_deletes=True, order_by="Comment.created_at"
    )


class Analysis(Base):
    """Résultat de l'IA pour une vidéo (une analyse par vidéo), stocké tel quel (C4)."""

    __tablename__ = "analyses"

    video_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("videos.id", ondelete="CASCADE"), primary_key=True)
    result: Mapped[AnalysisResult] = mapped_column("result_json", ContractJSON(AnalysisResult))
    model_version: Mapped[str | None] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=_now)

    video: Mapped[Video] = relationship(back_populates="analysis")

    @validates("result")
    def _check_result(self, _key: str, result: Any) -> AnalysisResult:
        # model_version est toujours extrait du résultat : les deux ne peuvent pas diverger.
        result = AnalysisResult.model_validate(result)
        self.model_version = result.model_version
        return result


class Comment(Base):
    """Commentaire d'un kiné sur une vidéo (texte limité à 2 000 caractères par CommentIn, C2)."""

    __tablename__ = "comments"
    __table_args__ = (Index("ix_comments_video_id_created_at", "video_id", "created_at"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    video_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("videos.id", ondelete="CASCADE"))
    kine_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    text: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=_now)

    video: Mapped[Video] = relationship(back_populates="comments")


# ---------------------------------------------------------------- Statistiques d'usage (espace admin)
class UsageEventType(StrEnum):
    """Événements comptés pour UsageStats (C2). Valeur : 1, sauf durée en secondes pour ANALYSIS_DONE.

    user_id : le compte concerné (le patient, sauf pour LOGIN : le compte connecté) ; kine_id : le kiné du patient.
    """

    LOGIN = "LOGIN"  # utilisateurs actifs
    PATIENT_LINKED = "PATIENT_LINKED"  # patients par kiné (user_id : le patient, kine_id : son kiné)
    VIDEO_UPLOADED = "VIDEO_UPLOADED"  # utilisateurs actifs, vidéos par semaine et par kiné (kine_id du patient)
    ANALYSIS_DONE = "ANALYSIS_DONE"  # minutes analysées (valeur = durée de la vidéo en secondes)


class UsageEvent(Base):
    """Événement d'usage : identifiants et chiffres seulement, jamais de nom, de vidéo ni de résultat.

    kine_id permet de calculer by_kine sans lire les autres tables. Si un compte est supprimé,
    ses événements restent comptés, sans identifiant (SET NULL).
    """

    __tablename__ = "usage_events"
    __table_args__ = (CheckConstraint("value >= 0", name="value_positive"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    kine_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    event_type: Mapped[UsageEventType] = mapped_column(_enum(UsageEventType, "event_type"))
    value: Mapped[float] = mapped_column(Float, default=1.0)
    occurred_at: Mapped[datetime] = mapped_column(UTCDateTime, default=_now, index=True)


def create_tables(engine: Engine) -> None:
    """Crée les tables absentes (contrat C3). Ne modifie jamais une table existante : ce n'est pas une migration."""
    Base.metadata.create_all(engine)
