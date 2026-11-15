"""Couche unique d'accès à la base (tâche M4.8) : aucune requête SQL en dehors de ce fichier.

Les routes (app/routers/), l'authentification et le chargement des comptes de démo passent par Repository.
Si l'accès à la base doit changer (autre base, API REST), seul ce fichier est modifié.
Les droits (qui voit quoi) sont appliqués ici, dans les requêtes elles-mêmes : un patient ne peut
pas obtenir les vidéos d'un autre, même par erreur dans une route.
"""

import uuid
from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_session
from app.models import PatientLink, Program, UsageEvent, UsageEventType, User, Video
from coach_contracts.api import ProgramItem
from coach_contracts.conventions import Exercise, Role


class Repository:
    def __init__(self, session: Session) -> None:
        self.session = session

    # ------------------------------------------------------------ Transactions
    def commit(self) -> None:
        self.session.commit()

    def rollback(self) -> None:
        self.session.rollback()

    def flush(self) -> None:
        self.session.flush()

    # ------------------------------------------------------------ Comptes
    def get_user(self, user_id: uuid.UUID) -> User | None:
        return self.session.get(User, user_id)

    def get_user_by_email(self, email: str) -> User | None:
        return self.session.scalar(select(User).where(User.email == email.strip().lower()))

    def add_user(
        self, *, email: str, full_name: str, role: Role, password_hash: str, user_id: uuid.UUID | None = None
    ) -> User:
        user = User(
            id=user_id or uuid.uuid4(), email=email, full_name=full_name, role=role, password_hash=password_hash
        )
        self.session.add(user)
        self.session.flush()
        return user

    # ------------------------------------------------------------ Liens kiné–patient
    def kine_of(self, patient_id: uuid.UUID) -> uuid.UUID | None:
        link = self.session.get(PatientLink, patient_id)
        return link.kine_id if link else None

    def link_patient(self, patient_id: uuid.UUID, kine_id: uuid.UUID) -> None:
        self.session.add(PatientLink(patient_id=patient_id, kine_id=kine_id))
        self.session.flush()

    def patients_of(self, kine_id: uuid.UUID) -> list[User]:
        query = (
            select(User)
            .join(PatientLink, PatientLink.patient_id == User.id)
            .where(PatientLink.kine_id == kine_id)
            .order_by(User.full_name, User.email)
        )
        return list(self.session.scalars(query))

    # ------------------------------------------------------------ Programmes
    def get_program(self, patient_id: uuid.UUID) -> Program | None:
        return self.session.get(Program, patient_id)

    def set_program(self, patient_id: uuid.UUID, items: list[ProgramItem]) -> Program:
        program = self.get_program(patient_id)
        if program is None:
            program = Program(patient_id=patient_id, items=items)
            self.session.add(program)
        else:
            program.items = items
        self.session.flush()
        return program

    # ------------------------------------------------------------ Vidéos
    def add_video(
        self, *, video_id: uuid.UUID, patient_id: uuid.UUID, exercise: Exercise, storage_key: str, duration_s: float
    ) -> Video:
        video = Video(
            id=video_id, patient_id=patient_id, exercise=exercise, storage_key=storage_key, duration_s=duration_s
        )
        self.session.add(video)
        self.session.flush()
        return video

    def videos_of_patient(self, patient_id: uuid.UUID) -> list[Video]:
        """Vidéos d'un patient, les plus récentes d'abord."""
        query = select(Video).where(Video.patient_id == patient_id).order_by(Video.uploaded_at.desc())
        return list(self.session.scalars(query))

    def videos_of_kine(self, kine_id: uuid.UUID) -> list[Video]:
        """Vidéos des patients rattachés à ce kiné, les plus récentes d'abord."""
        query = (
            select(Video)
            .join(PatientLink, PatientLink.patient_id == Video.patient_id)
            .where(PatientLink.kine_id == kine_id)
            .order_by(Video.uploaded_at.desc())
        )
        return list(self.session.scalars(query))

    # ------------------------------------------------------------ Statistiques d'usage
    def add_event(
        self,
        event_type: UsageEventType,
        *,
        user_id: uuid.UUID | None,
        kine_id: uuid.UUID | None = None,
        value: float = 1.0,
    ) -> None:
        self.session.add(UsageEvent(event_type=event_type, user_id=user_id, kine_id=kine_id, value=value))

    def events(self) -> Iterator[UsageEvent]:
        """Tous les événements d'usage (pour les tests et, plus tard, les statistiques admin)."""
        yield from self.session.scalars(select(UsageEvent).order_by(UsageEvent.occurred_at))


def get_repository(session: Annotated[Session, Depends(get_session)]) -> Repository:
    """Dépendance FastAPI : la couche d'accès à la base de la requête."""
    return Repository(session)


RepositoryDep = Annotated[Repository, Depends(get_repository)]
