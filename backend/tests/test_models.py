"""Schéma de la base (contrat C3) : tables, contraintes, formats JSON des contrats, compatibilité PostgreSQL."""

import json
import uuid
from datetime import UTC, datetime
from pathlib import Path

import pytest
from app.db import Base, create_db_engine
from app.models import Analysis, Comment, PatientLink, Program, UsageEvent, UsageEventType, User, Video
from pydantic import ValidationError
from sqlalchemy import select, text
from sqlalchemy.dialects import postgresql
from sqlalchemy.exc import IntegrityError, StatementError
from sqlalchemy.orm import Session
from sqlalchemy.schema import CreateTable

from coach_contracts.analysis import AnalysisResult
from coach_contracts.api import ProgramItem
from coach_contracts.conventions import Exercise, Role, Status
from coach_contracts.seed import SeedData

EXAMPLES = Path(__file__).resolve().parents[2] / "contracts" / "examples"
C3_TABLES = {"users", "patient_links", "programs", "videos", "analyses", "comments", "usage_events"}


def example(name: str) -> dict:
    return json.loads((EXAMPLES / name).read_text(encoding="utf-8"))


@pytest.fixture
def engine():
    engine = create_db_engine("sqlite://")
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def session(engine):
    with Session(engine) as session:
        yield session


def make_user(session: Session, role: Role, email: str | None = None) -> User:
    user = User(email=email or f"{uuid.uuid4().hex[:8]}@demo.local", password_hash="hash", full_name="Nom", role=role)
    session.add(user)
    session.flush()
    return user


def make_video(session: Session, patient: User) -> Video:
    video_id = uuid.uuid4()
    key = f"{patient.id}/{video_id}.mp4"
    video = Video(id=video_id, patient_id=patient.id, exercise=Exercise.SQUAT, storage_key=key)
    session.add(video)
    session.flush()
    return video


def test_tables_are_those_of_the_contract():
    assert set(Base.metadata.tables) == C3_TABLES


def test_round_trip_keeps_contract_formats(engine, session):
    kine = make_user(session, Role.KINE)
    patient = make_user(session, Role.PATIENT)
    session.add(PatientLink(patient_id=patient.id, kine_id=kine.id))
    item = ProgramItem(exercise=Exercise.SQUAT, sets=3, reps=10, frequency_per_week=3)
    session.add(Program(patient_id=patient.id, items=[item]))
    video = make_video(session, patient)
    video.analysis = Analysis(result=example("analysis_result_done.json"))
    video.comments.append(Comment(kine_id=kine.id, text="Bien."))
    session.add(UsageEvent(user_id=patient.id, kine_id=kine.id, event_type=UsageEventType.VIDEO_UPLOADED))
    session.commit()

    with Session(engine) as fresh:
        stored = fresh.get(Video, video.id)
        assert stored.status == Status.PENDING
        assert stored.uploaded_at.tzinfo == UTC  # SQLite perd le fuseau : il est rétabli en UTC
        assert isinstance(stored.analysis.result, AnalysisResult)
        assert stored.analysis.result.repetitions == 3
        assert stored.analysis.model_version == "squat-classifier@1"  # extrait du résultat (C3)
        assert [c.text for c in stored.comments] == ["Bien."]
        program = fresh.get(Program, patient.id)
        assert program.items == [item]

    with engine.connect() as connection:
        # Les énumérations sont stockées par leur valeur du contrat C1, pas par le nom Python
        assert connection.execute(text("select role from users order by role")).scalars().all() == ["kine", "patient"]
        assert connection.execute(text("select status from videos")).scalar_one() == "pending"


def test_email_is_normalized_and_unique(session):
    user = make_user(session, Role.KINE, email="  Kine@Demo.LOCAL ")
    assert user.email == "kine@demo.local"
    with pytest.raises(IntegrityError):
        make_user(session, Role.PATIENT, email="KINE@demo.local")


def test_database_rejects_unknown_enum_value(engine):
    with engine.begin() as connection, pytest.raises(IntegrityError):
        connection.execute(
            text(
                "insert into users (id, email, password_hash, full_name, role, active, created_at) "
                "values ('00000000000000000000000000000001', 'x@demo.local', 'h', 'X', 'doctor', 1, '2026-11-15')"
            )
        )


def test_foreign_keys_are_enforced(session):
    session.add(Video(patient_id=uuid.uuid4(), exercise=Exercise.SQUAT, storage_key="inconnu/video.mp4"))
    with pytest.raises(IntegrityError):
        session.flush()


def test_one_kine_per_patient(session):
    patient = make_user(session, Role.PATIENT)
    session.add(PatientLink(patient_id=patient.id, kine_id=make_user(session, Role.KINE).id))
    session.flush()
    session.add(PatientLink(patient_id=patient.id, kine_id=make_user(session, Role.KINE).id))
    with pytest.raises(IntegrityError):
        session.flush()


def test_invalid_contract_json_is_rejected(session):
    bad_result = example("analysis_result_done.json") | {"correct": 3}  # ne compte plus les répétitions correctes
    with pytest.raises(ValidationError):
        Analysis(result=bad_result)
    with pytest.raises(ValidationError):
        Program(items=[{"exercise": "squat", "sets": 0, "reps": 10, "frequency_per_week": 3}])


def test_naive_datetime_is_rejected(session):
    patient = make_user(session, Role.PATIENT)
    naive = datetime(2026, 11, 15)  # sans fuseau horaire
    session.add(Video(patient_id=patient.id, exercise=Exercise.SQUAT, storage_key="a/b.mp4", uploaded_at=naive))
    with pytest.raises(StatementError):
        session.flush()


def test_deleting_a_video_deletes_its_analysis_and_comments(engine, session):
    kine = make_user(session, Role.KINE)
    video = make_video(session, make_user(session, Role.PATIENT))
    video.analysis = Analysis(result=example("analysis_result_done.json"))
    video.comments.append(Comment(kine_id=kine.id, text="Bien."))
    session.commit()

    session.delete(video)
    session.commit()
    assert session.scalars(select(Analysis)).all() == []
    assert session.scalars(select(Comment)).all() == []


def test_usage_events_survive_account_deletion(engine, session):
    patient = make_user(session, Role.PATIENT)
    session.add(UsageEvent(user_id=patient.id, event_type=UsageEventType.LOGIN))
    session.commit()
    with engine.begin() as connection:
        connection.execute(text("delete from users"))
    session.expire_all()
    (event,) = session.scalars(select(UsageEvent)).all()
    assert event.user_id is None  # compté, mais anonyme


def test_demo_seed_fits_the_schema(session):
    # Les données de démo (C7) doivent pouvoir être chargées telles quelles (M4.7)
    seed = SeedData.model_validate(example("seed.json"))
    for user in seed.users:
        session.add(User(id=user.id, email=user.email, password_hash="hash", full_name=user.full_name, role=user.role))
    session.flush()
    session.add_all(PatientLink(patient_id=link.patient_id, kine_id=link.kine_id) for link in seed.links)
    session.add_all(Program(patient_id=p.patient_id, items=p.items) for p in seed.programs)
    session.commit()
    assert len(session.scalars(select(User)).all()) == len(seed.users)


def test_postgresql_schema_uses_native_types():
    dialect = postgresql.dialect()
    ddl = {name: str(CreateTable(table).compile(dialect=dialect)) for name, table in Base.metadata.tables.items()}
    assert "id UUID NOT NULL" in ddl["users"]
    assert "TIMESTAMP WITH TIME ZONE" in ddl["users"]
    assert "result_json JSONB NOT NULL" in ddl["analyses"]
    assert "items JSONB NOT NULL" in ddl["programs"]
    assert "CONSTRAINT ck_users_role CHECK (role IN ('patient', 'kine', 'admin'))" in ddl["users"]
    assert "ON DELETE SET NULL" in ddl["usage_events"]
