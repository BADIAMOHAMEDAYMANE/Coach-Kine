"""M4.10 : GET /videos/{id}, résultat de l'IA avec les messages du catalogue C5, droits d'accès."""

import json
import uuid
from datetime import UTC, datetime
from pathlib import Path

import pytest
from app.models import Comment
from app.services import catalog as catalog_service
from app.services.catalog import UNKNOWN_ADVICE, UNKNOWN_MESSAGE

from coach_contracts.analysis import AnalysisFailure, AnalysisResult, FailureCode
from coach_contracts.api import VideoDetail
from coach_contracts.catalog import load_catalog
from coach_contracts.conventions import Exercise, Role, Status

ROOT = Path(__file__).resolve().parents[2]
EXAMPLES = ROOT / "contracts" / "examples"
CATALOGS = ROOT / "data" / "catalogs"


def example(name: str) -> dict:
    return json.loads((EXAMPLES / name).read_text(encoding="utf-8"))


def upload(client, headers, content: bytes, exercise="squat") -> str:
    files = {"file": ("video.mp4", content, "video/mp4")}
    response = client.post("/videos", files=files, data={"exercise": exercise}, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()["id"]


def detail(client, headers, video_id) -> dict:
    response = client.get(f"/videos/{video_id}", headers=headers)
    assert response.status_code == 200, response.text
    return VideoDetail.model_validate(response.json()).model_dump(mode="json")  # conforme au contrat C2


def result_with_error(code: str) -> AnalysisResult:
    data = example("analysis_result_done.json")
    data["reps"][1]["errors"] = [code]
    return AnalysisResult.model_validate(data)


# ---------------------------------------------------------------- Contenu
def test_patient_reads_the_result_with_the_catalog_messages(client, accounts, mp4):
    headers = accounts.headers(accounts.create(Role.PATIENT))
    video_id = upload(client, headers, mp4(14.0))

    body = detail(client, headers, video_id)
    assert body["status"] == "done"
    assert AnalysisResult.model_validate(body["analysis"]) == AnalysisResult.model_validate(
        example("analysis_result_done.json")
    )
    # Mêmes messages que l'exemple officiel du contrat (video_detail.json), tirés de data/catalogs/squat.csv
    assert body["feedback"] == example("video_detail.json")["feedback"]
    assert body["comments"] == []
    assert body["annotated_video_url"] is None


def test_arm_messages_come_from_the_arm_catalog(client, accounts, mp4):
    headers = accounts.headers(accounts.create(Role.PATIENT))
    body = detail(client, headers, upload(client, headers, mp4(10.0), exercise="arm_abduction"))

    arm = load_catalog(CATALOGS / "arm_abduction.csv")
    expected = [
        {"rep_index": rep["index"], "code": code, "message_fr": arm[code].message_fr, "advice_fr": arm[code].advice_fr}
        for rep in example("analysis_result_done_arm_abduction.json")["reps"]
        for code in rep["errors"]
    ]
    assert expected  # l'exemple du bras contient au moins une erreur
    assert body["feedback"] == expected


def test_kine_reads_his_patients_videos_with_comments_in_order(client, accounts, mp4):
    kine = accounts.create(Role.KINE)
    patient = accounts.create(Role.PATIENT, kine=kine)
    video_id = upload(client, accounts.headers(patient), mp4(12.0))
    with client.app.state.sessionmaker() as session:
        for text, day in (("Deuxième", 21), ("Premier", 20)):
            created = datetime(2026, 11, day, 18, 0, tzinfo=UTC)
            session.add(Comment(video_id=uuid.UUID(video_id), kine_id=kine.id, text=text, created_at=created))
        session.commit()

    body = detail(client, accounts.headers(kine), video_id)
    assert [c["text"] for c in body["comments"]] == ["Premier", "Deuxième"]
    assert {c["kine_id"] for c in body["comments"]} == {str(kine.id)}
    assert body["comments"][0]["created_at"] == "2026-11-20T18:00:00Z"


def test_pending_video_has_no_analysis_yet(client, accounts):
    patient = accounts.create(Role.PATIENT)
    with accounts.repo() as repo:  # vidéo encore en attente d'analyse
        video = repo.add_video(
            video_id=uuid.uuid4(),
            patient_id=patient.id,
            exercise=Exercise.SQUAT,
            storage_key=f"{patient.id}/attente.mp4",
            duration_s=9.0,
        )
        repo.commit()
    body = detail(client, accounts.headers(patient), video.id)
    assert (body["status"], body["analysis"], body["feedback"]) == ("pending", None, [])


def test_failed_analysis_is_returned_without_feedback(start_api, mp4):
    def no_person(path, exercise):
        return AnalysisResult(
            exercise=exercise,
            status=Status.FAILED,
            fps=30,
            duration_s=12.0,
            repetitions=0,
            correct=0,
            failure=AnalysisFailure(code=FailureCode.NO_PERSON_DETECTED, detail="Aucune personne détectée."),
        )

    with start_api(no_person) as (client, accounts):
        headers = accounts.headers(accounts.create(Role.PATIENT))
        body = detail(client, headers, upload(client, headers, mp4(12.0)))
        assert body["status"] == "failed"
        assert body["analysis"]["failure"] == {"code": "NO_PERSON_DETECTED", "detail": "Aucune personne détectée."}
        assert body["feedback"] == []


# ---------------------------------------------------------------- Codes absents du catalogue
def test_code_missing_from_the_catalog_gets_a_generic_message(start_api, mp4):
    with start_api(lambda path, exercise: result_with_error("NEW_ERROR")) as (client, accounts):
        headers = accounts.headers(accounts.create(Role.PATIENT))
        body = detail(client, headers, upload(client, headers, mp4(12.0)))
        assert body["feedback"] == [
            {"rep_index": 2, "code": "NEW_ERROR", "message_fr": UNKNOWN_MESSAGE, "advice_fr": UNKNOWN_ADVICE}
        ]


def test_api_stays_up_without_catalogs(start_api, mp4, tmp_path, monkeypatch):
    monkeypatch.setattr(catalog_service, "CATALOG_DIR", tmp_path / "absent")
    with start_api() as (client, accounts):
        headers = accounts.headers(accounts.create(Role.PATIENT))
        body = detail(client, headers, upload(client, headers, mp4(12.0)))
        assert [(f["code"], f["message_fr"]) for f in body["feedback"]] == [("SHALLOW_SQUAT", UNKNOWN_MESSAGE)]


# ---------------------------------------------------------------- Droits d'accès
def test_only_the_patient_and_his_kine_can_read_a_video(client, accounts, mp4):
    kine, other_kine = accounts.create(Role.KINE), accounts.create(Role.KINE)
    patient = accounts.create(Role.PATIENT, kine=kine)
    other_patient = accounts.create(Role.PATIENT, kine=other_kine)
    video_id = upload(client, accounts.headers(patient), mp4(12.0))

    for user in (patient, kine):
        assert client.get(f"/videos/{video_id}", headers=accounts.headers(user)).status_code == 200
    for user in (other_patient, other_kine):  # même réponse qu'une vidéo inexistante
        response = client.get(f"/videos/{video_id}", headers=accounts.headers(user))
        assert response.status_code == 404
        assert response.json() == {"code": "NOT_FOUND", "detail": "Vidéo introuvable"}


@pytest.mark.parametrize(
    "who, path, status, code",
    [
        ("admin", "{id}", 403, "FORBIDDEN"),
        ("anonymous", "{id}", 401, "UNAUTHORIZED"),
        ("patient", str(uuid.uuid4()), 404, "NOT_FOUND"),
        ("patient", "pas-un-identifiant", 422, "VALIDATION_ERROR"),
    ],
)
def test_access_errors(client, accounts, mp4, who, path, status, code):
    patient = accounts.create(Role.PATIENT)
    video_id = upload(client, accounts.headers(patient), mp4(12.0))
    headers = {
        "admin": lambda: accounts.headers(accounts.create(Role.ADMIN)),
        "anonymous": dict,
        "patient": lambda: accounts.headers(patient),
    }[who]()
    response = client.get("/videos/" + path.format(id=video_id), headers=headers)
    assert response.status_code == status
    assert response.json()["code"] == code
