"""M4.9 : analyse en tâche de fond (AI_MODE=stub), statuts pending → processing → done | failed."""

import json
import uuid
from pathlib import Path

import pytest
from app.models import Analysis, UsageEventType, Video
from app.services.analysis import INTERNAL_ERROR_DETAIL, INTERRUPTED_DETAIL, load_analyzer
from sqlalchemy import select

from coach_contracts.analysis import AnalysisFailure, AnalysisResult, FailureCode
from coach_contracts.conventions import Exercise, Role, Status

EXAMPLES = Path(__file__).resolve().parents[2] / "contracts" / "examples"


def example(name: str) -> AnalysisResult:
    return AnalysisResult.model_validate(json.loads((EXAMPLES / name).read_text(encoding="utf-8")))


def upload(client, headers, content: bytes, exercise="squat"):
    files = {"file": ("video.mp4", content, "video/mp4")}
    response = client.post("/videos", files=files, data={"exercise": exercise}, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()


def stored_analysis(client, video_id: str) -> tuple[Status, Analysis | None]:
    with client.app.state.sessionmaker() as session:
        video = session.get(Video, uuid.UUID(video_id))
        return video.status, video.analysis


def failing_result(exercise: Exercise) -> AnalysisResult:
    return AnalysisResult(
        exercise=exercise,
        status=Status.FAILED,
        fps=30,
        duration_s=12.0,
        repetitions=0,
        correct=0,
        failure=AnalysisFailure(code=FailureCode.NO_PERSON_DETECTED, detail="Aucune personne détectée."),
    )


# ---------------------------------------------------------------- Avec le stub (AI_MODE=stub, par défaut)
def test_upload_is_analysed_with_the_stub(client, accounts, mp4):
    kine = accounts.create(Role.KINE)
    patient = accounts.create(Role.PATIENT, kine=kine)
    headers = accounts.headers(patient)

    video = upload(client, headers, mp4(14.0))
    assert video["status"] == "pending"  # la réponse part avant l'analyse

    status, analysis = stored_analysis(client, video["id"])
    assert status == Status.DONE
    assert analysis.result == example("analysis_result_done.json")  # exemple officiel du contrat C4
    assert analysis.model_version == "squat-classifier@1"
    assert client.get("/videos", headers=headers).json()[0]["status"] == "done"

    done = [e for e in accounts.events() if e.event_type == UsageEventType.ANALYSIS_DONE]
    assert [(e.user_id, e.kine_id, e.value) for e in done] == [(patient.id, kine.id, pytest.approx(14.0))]


def test_stub_answers_for_the_filmed_exercise(client, accounts, mp4):
    video = upload(client, accounts.headers(accounts.create(Role.PATIENT)), mp4(10.0), exercise="arm_abduction")
    status, analysis = stored_analysis(client, video["id"])
    assert status == Status.DONE
    assert analysis.result == example("analysis_result_done_arm_abduction.json")


def test_backend_finds_the_ai_block():
    # ai/ est à la racine du dépôt, à côté de backend/ : le backend l'importe sans réglage particulier
    stub = load_analyzer("stub")
    assert stub("ignorée.mp4", Exercise.SQUAT).repetitions == 3


# ---------------------------------------------------------------- Statuts avec une IA de test
def test_status_is_processing_while_the_ai_works(start_api, mp4):
    seen = {}

    def spying_analyzer(video_path: str, exercise: Exercise) -> AnalysisResult:
        with client.app.state.sessionmaker() as session:
            seen["status"] = session.scalar(select(Video.status))
        seen["content"] = Path(video_path).read_bytes()
        return example("analysis_result_done.json")

    with start_api(spying_analyzer) as (client, accounts):
        video = upload(client, accounts.headers(accounts.create(Role.PATIENT)), mp4(14.0))
        assert seen == {"status": Status.PROCESSING, "content": mp4(14.0)}  # l'IA lit la vidéo envoyée
        assert stored_analysis(client, video["id"])[0] == Status.DONE


def test_failure_reported_by_the_ai_is_stored(start_api, mp4):
    with start_api(lambda path, exercise: failing_result(exercise)) as (client, accounts):
        video = upload(client, accounts.headers(accounts.create(Role.PATIENT)), mp4(12.0))
        status, analysis = stored_analysis(client, video["id"])
        assert status == Status.FAILED
        assert analysis.result.failure.code == FailureCode.NO_PERSON_DETECTED
        assert not [e for e in accounts.events() if e.event_type == UsageEventType.ANALYSIS_DONE]


@pytest.mark.parametrize(
    "analyzer",
    [
        pytest.param(lambda path, exercise: 1 / 0, id="IA qui plante"),
        pytest.param(lambda path, exercise: {"pas": "un résultat"}, id="résultat invalide"),
        pytest.param(lambda path, exercise: example("analysis_result_done_arm_abduction.json"), id="mauvais exercice"),
    ],
)
def test_unexpected_problems_never_leave_a_video_stuck(start_api, mp4, analyzer):
    with start_api(analyzer) as (client, accounts):
        video = upload(client, accounts.headers(accounts.create(Role.PATIENT)), mp4(12.0))
        status, analysis = stored_analysis(client, video["id"])
        assert status == Status.FAILED
        assert analysis.result.failure.code == FailureCode.INTERNAL_ERROR
        assert analysis.result.failure.detail == INTERNAL_ERROR_DETAIL
        assert analysis.result.duration_s == pytest.approx(12.0)


def test_missing_video_file_gives_a_failed_analysis(client, accounts, settings, mp4):
    video = upload(client, accounts.headers(accounts.create(Role.PATIENT)), mp4(12.0))
    with accounts.repo() as repo:  # nouvelle vidéo en attente, dont le fichier n'existe pas
        missing = repo.add_video(
            video_id=uuid.uuid4(),
            patient_id=uuid.UUID(video["patient_id"]),
            exercise=Exercise.SQUAT,
            storage_key="absent/video.mp4",
            duration_s=5.0,
        )
        repo.commit()
    client.app.state.analysis.run(missing.id)
    status, analysis = stored_analysis(client, str(missing.id))
    assert status == Status.FAILED
    assert analysis.result.failure.code == FailureCode.INTERNAL_ERROR


def test_a_video_is_analysed_only_once(start_api, mp4):
    calls = []

    def counting_analyzer(path, exercise):
        calls.append(path)
        return example("analysis_result_done.json")

    with start_api(counting_analyzer) as (client, accounts):
        video = upload(client, accounts.headers(accounts.create(Role.PATIENT)), mp4(12.0))
        client.app.state.analysis.run(uuid.UUID(video["id"]))  # déjà analysée : rien ne se passe
        assert len(calls) == 1


# ---------------------------------------------------------------- Démarrage
def test_analyses_interrupted_by_a_restart_are_declared_failed(start_api, tmp_path, mp4):
    database = f"sqlite:///{tmp_path / 'restart.db'}"
    with start_api(lambda path, exercise: example("analysis_result_done.json"), database_url=database) as (
        client,
        accounts,
    ):
        patient = accounts.create(Role.PATIENT)
        done = upload(client, accounts.headers(patient), mp4(12.0))
        with accounts.repo() as repo:  # vidéos laissées en attente et en cours par un arrêt brutal
            for status in (Status.PENDING, Status.PROCESSING):
                video = repo.add_video(
                    video_id=uuid.uuid4(),
                    patient_id=patient.id,
                    exercise=Exercise.SQUAT,
                    storage_key=f"{patient.id}/{status.value}.mp4",
                    duration_s=8.0,
                )
                video.status = status
            repo.commit()

    with start_api(database_url=database) as (client, accounts):
        with client.app.state.sessionmaker() as session:
            videos = session.scalars(select(Video)).all()
            assert {v.status for v in videos} == {Status.DONE, Status.FAILED}
            interrupted = [v for v in videos if v.status == Status.FAILED]
            assert len(interrupted) == 2
            assert {v.analysis.result.failure.detail for v in interrupted} == {INTERRUPTED_DETAIL}
            assert next(v for v in videos if str(v.id) == done["id"]).status == Status.DONE


def test_api_stays_up_when_the_ai_cannot_be_loaded(start_api, monkeypatch, mp4):
    def broken_import(ai_mode):
        raise ModuleNotFoundError("No module named 'mediapipe'")

    monkeypatch.setattr("app.main.load_analyzer", broken_import)
    with start_api(ai_mode="local") as (client, accounts):
        assert client.get("/health").status_code == 200
        video = upload(client, accounts.headers(accounts.create(Role.PATIENT)), mp4(12.0))
        status, analysis = stored_analysis(client, video["id"])
        assert status == Status.FAILED
        assert analysis.result.failure.code == FailureCode.INTERNAL_ERROR
