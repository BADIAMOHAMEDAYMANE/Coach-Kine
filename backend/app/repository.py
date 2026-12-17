"""Couche unique d'accès à la base (tâche M4.8) : aucune requête SQL en dehors de ce fichier.

Les routes (app/routers/), l'authentification et le chargement des comptes de démo passent par Repository.
Si l'accès à la base doit changer (autre base, API REST), seul ce fichier est modifié.
Les droits (qui voit quoi) sont appliqués ici, dans les requêtes elles-mêmes : un patient ne peut
pas obtenir les vidéos d'un autre, même par erreur dans une route.
"""

import uuid
from collections.abc import Callable, Iterator
from contextlib import AbstractContextManager, contextmanager
from datetime import datetime
from typing import Annotated

from fastapi import Depends
from sqlalchemy import distinct, func, select, update
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.db import get_session
from app.models import Analysis, Comment, PatientLink, Program, UsageEvent, UsageEventType, User, Video
from coach_contracts.analysis import AnalysisResult
from coach_contracts.api import ProgramItem
from coach_contracts.conventions import Exercise, Role, Status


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
        """Rattache le patient au kiné et compte le rattachement (PATIENT_LINKED, statistiques admin).

        L'événement est enregistré ici, pas dans la route : tout rattachement est compté, y compris
        ceux des comptes de démo.
        """
        self.session.add(PatientLink(patient_id=patient_id, kine_id=kine_id))
        self.add_event(UsageEventType.PATIENT_LINKED, user_id=patient_id, kine_id=kine_id)
        self.session.flush()

    def patient_of(self, kine_id: uuid.UUID, patient_id: uuid.UUID) -> User | None:
        """Le patient s'il est rattaché à ce kiné, sinon None (patient d'un autre kiné ou inexistant)."""
        query = (
            select(User)
            .join(PatientLink, PatientLink.patient_id == User.id)
            .where(User.id == patient_id, PatientLink.kine_id == kine_id)
        )
        return self.session.scalar(query)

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

    def program_exercises(self, patient_id: uuid.UUID) -> set[Exercise]:
        """Exercices prescrits au patient (vide s'il n'a pas de programme)."""
        program = self.get_program(patient_id)
        return {item.exercise for item in program.items} if program else set()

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

    # ------------------------------------------------------------ Analyses (tâche de fond, M4.9)
    def get_video(self, video_id: uuid.UUID) -> Video | None:
        return self.session.get(Video, video_id)

    def claim_for_analysis(self, video_id: uuid.UUID) -> Video | None:
        """Passe la vidéo de « pending » à « processing » ; None si elle n'est plus en attente.

        Une seule requête UPDATE conditionnelle : une vidéo n'est jamais analysée deux fois.
        """
        claimed = self.session.execute(
            update(Video)
            .where(Video.id == video_id, Video.status == Status.PENDING)
            .values(status=Status.PROCESSING)
            .execution_options(synchronize_session=False)
        )
        if claimed.rowcount != 1:
            return None
        video = self.get_video(video_id)
        self.session.refresh(video)
        return video

    def save_analysis(self, video_id: uuid.UUID, result: AnalysisResult) -> Video | None:
        """Enregistre le résultat (C4) et le statut final, done ou failed ; None si la vidéo a été supprimée."""
        video = self.get_video(video_id)
        if video is None:
            return None
        if video.analysis is None:
            video.analysis = Analysis(result=result)
        else:
            video.analysis.result = result
        video.status = Status.DONE if result.status == Status.DONE else Status.FAILED
        if video.status == Status.DONE:
            # Minutes analysées (statistiques admin) : durée mesurée à l'envoi, à défaut celle du résultat
            seconds = video.duration_s if video.duration_s is not None else result.duration_s
            self.add_event(
                UsageEventType.ANALYSIS_DONE,
                user_id=video.patient_id,
                kine_id=self.kine_of(video.patient_id),
                value=seconds,
            )
        self.session.flush()
        return video

    def video_visible_to(self, user: User, video_id: uuid.UUID) -> Video | None:
        """La vidéo si ce compte a le droit de la voir (la sienne, ou celle d'un de ses patients), sinon None."""
        query = select(Video).where(Video.id == video_id)
        if user.role == Role.PATIENT:
            query = query.where(Video.patient_id == user.id)
        elif user.role == Role.KINE:
            query = query.join(PatientLink, PatientLink.patient_id == Video.patient_id).where(
                PatientLink.kine_id == user.id
            )
        else:
            return None  # l'admin ne voit aucune vidéo
        return self.session.scalar(query)

    def add_comment(self, *, video_id: uuid.UUID, kine_id: uuid.UUID, text: str) -> Comment:
        comment = Comment(video_id=video_id, kine_id=kine_id, text=text)
        self.session.add(comment)
        self.session.flush()
        return comment

    def unfinished_videos(self) -> list[Video]:
        """Vidéos dont l'analyse n'est pas terminée (en attente ou en cours)."""
        query = select(Video).where(Video.status.in_([Status.PENDING, Status.PROCESSING]))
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
        """Tous les événements d'usage, les plus anciens d'abord (pour les tests)."""
        yield from self.session.scalars(select(UsageEvent).order_by(UsageEvent.occurred_at))

    # ------------------------------------------------------------ Statistiques admin (M4.12)
    # Calculées depuis usage_events seulement (contrat C3) : des identifiants et des chiffres, aucun contenu.
    # Périodes : since inclus, until exclu (dates avec fuseau, UTC).
    def usage_events(self, event_type: UsageEventType, since: datetime, until: datetime) -> list[UsageEvent]:
        """Événements de ce type dans la période, les plus anciens d'abord."""
        query = (
            select(UsageEvent)
            .where(UsageEvent.event_type == event_type, UsageEvent.occurred_at >= since, UsageEvent.occurred_at < until)
            .order_by(UsageEvent.occurred_at)
        )
        return list(self.session.scalars(query))

    def active_users(self, since: datetime, until: datetime) -> int:
        """Comptes patient ou kiné qui se sont connectés ou ont envoyé une vidéo dans la période.

        La table users n'est lue que pour écarter les administrateurs : consulter les statistiques
        ne compte pas comme une utilisation du service.
        """
        query = (
            select(func.count(distinct(UsageEvent.user_id)))
            .join(User, User.id == UsageEvent.user_id)
            .where(
                UsageEvent.event_type.in_([UsageEventType.LOGIN, UsageEventType.VIDEO_UPLOADED]),
                UsageEvent.occurred_at >= since,
                UsageEvent.occurred_at < until,
                User.role != Role.ADMIN,
            )
        )
        return self.session.scalar(query) or 0

    def patients_by_kine(self, until: datetime) -> dict[uuid.UUID, int]:
        """Nombre de patients rattachés à chaque kiné avant until (événements PATIENT_LINKED).

        Un patient supprimé n'est plus compté : son identifiant est effacé de l'événement (SET NULL).
        """
        query = (
            select(UsageEvent.kine_id, func.count(distinct(UsageEvent.user_id)))
            .where(
                UsageEvent.event_type == UsageEventType.PATIENT_LINKED,
                UsageEvent.occurred_at < until,
                UsageEvent.kine_id.is_not(None),
            )
            .group_by(UsageEvent.kine_id)
        )
        return {kine_id: patients for kine_id, patients in self.session.execute(query) if patients}


def get_repository(session: Annotated[Session, Depends(get_session)]) -> Repository:
    """Dépendance FastAPI : la couche d'accès à la base de la requête."""
    return Repository(session)


RepositoryDep = Annotated[Repository, Depends(get_repository)]

# Ouvre une couche d'accès hors requête (tâche de fond, démarrage) : with scope() as repo: …
RepositoryScope = Callable[[], AbstractContextManager[Repository]]


def repository_scope(sessions: sessionmaker[Session]) -> RepositoryScope:
    @contextmanager
    def scope() -> Iterator[Repository]:
        with sessions() as session:
            yield Repository(session)

    return scope


@contextmanager
def open_repository(engine: Engine) -> Iterator[Repository]:
    """Couche d'accès hors de l'API, pour une commande lancée à la main (app.create_user) ; session fermée à la fin."""
    with Session(engine) as session:
        yield Repository(session)
