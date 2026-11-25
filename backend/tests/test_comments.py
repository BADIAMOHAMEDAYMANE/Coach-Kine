"""M4.11 : commentaires du kiné (POST /videos/{id}/comments), lus par le patient dans GET /videos/{id}."""

import uuid
from datetime import datetime

import pytest

from coach_contracts.conventions import Role


def upload(client, headers, content: bytes) -> str:
    files = {"file": ("video.mp4", content, "video/mp4")}
    response = client.post("/videos", files=files, data={"exercise": "squat"}, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()["id"]


def comment(client, headers, video_id, text):
    return client.post(f"/videos/{video_id}/comments", json={"text": text}, headers=headers)


@pytest.fixture
def team(accounts):
    """Un kiné, son patient, et un autre kiné."""
    kine = accounts.create(Role.KINE)
    return kine, accounts.create(Role.PATIENT, kine=kine), accounts.create(Role.KINE)


def test_kine_comments_and_patient_reads_it(client, accounts, team, mp4):
    kine, patient, _ = team
    patient_headers = accounts.headers(patient)
    video_id = upload(client, patient_headers, mp4(12.0))

    response = comment(client, accounts.headers(kine), video_id, "  Bien mieux. Gardez le dos droit.  ")
    assert response.status_code == 201
    created = response.json()
    assert (created["video_id"], created["kine_id"]) == (video_id, str(kine.id))
    assert created["text"] == "Bien mieux. Gardez le dos droit."  # espaces de début et de fin retirés
    assert datetime.fromisoformat(created["created_at"]).tzinfo is not None

    assert client.get(f"/videos/{video_id}", headers=patient_headers).json()["comments"] == [created]


def test_only_the_patients_kine_can_comment(client, accounts, team, mp4):
    kine, patient, other_kine = team
    video_id = upload(client, accounts.headers(patient), mp4(12.0))

    for target in (video_id, uuid.uuid4()):  # vidéo d'un patient d'un autre kiné, ou inexistante : même réponse
        response = comment(client, accounts.headers(other_kine), target, "Bonjour")
        assert response.status_code == 404
        assert response.json() == {"code": "NOT_FOUND", "detail": "Vidéo introuvable"}
    for user in (patient, accounts.create(Role.ADMIN)):
        assert comment(client, accounts.headers(user), video_id, "Bonjour").json()["code"] == "FORBIDDEN"
    assert comment(client, {}, video_id, "Bonjour").status_code == 401


@pytest.mark.parametrize("text", ["", "   ", "x" * 2001])
def test_empty_or_too_long_comment_is_refused(client, accounts, team, mp4, text):
    kine, patient, _ = team
    video_id = upload(client, accounts.headers(patient), mp4(12.0))
    response = comment(client, accounts.headers(kine), video_id, text)
    assert response.status_code == 422
    assert response.json()["code"] == "VALIDATION_ERROR"
