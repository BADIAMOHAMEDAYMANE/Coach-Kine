"""M4.6 (envoi des vidéos avec contrôles) et M4.8 (un patient ne voit que ses vidéos)."""

from pathlib import Path

import pytest
from app.models import UsageEventType, Video
from app.repository import Repository
from app.services import video_check
from sqlalchemy import select

from coach_contracts.conventions import Role


def upload(client, headers, content: bytes, filename="squat.mp4", exercise="squat"):
    files = {"file": (filename, content, "video/mp4")}
    return client.post("/videos", files=files, data={"exercise": exercise}, headers=headers)


def stored_files(settings) -> list[Path]:
    return [p for p in Path(settings.storage_dir).rglob("*") if p.is_file()]


# ---------------------------------------------------------------- POST /videos (M4.6)
def test_valid_video_is_stored_and_waits_for_analysis(client, accounts, settings, mp4):
    kine = accounts.create(Role.KINE)
    patient = accounts.create(Role.PATIENT, kine=kine)

    response = upload(client, accounts.headers(patient), mp4(12.0))
    assert response.status_code == 201
    video = response.json()
    assert video["patient_id"] == str(patient.id)
    assert video["exercise"] == "squat"
    assert video["status"] == "pending"
    assert video["duration_s"] == pytest.approx(12.0)

    # La vidéo est dans le stockage ; la base ne garde que sa clé (C3)
    (path,) = stored_files(settings)
    assert path.read_bytes() == mp4(12.0)
    with client.app.state.sessionmaker() as session:
        key = session.scalar(select(Video.storage_key))
    assert Path(settings.storage_dir, key) == path
    assert key == f"{patient.id}/{video['id']}.mp4"

    uploads = [e for e in accounts.events() if e.event_type == UsageEventType.VIDEO_UPLOADED]
    assert [(e.user_id, e.kine_id) for e in uploads] == [(patient.id, kine.id)]


def test_mov_video_is_accepted(client, accounts, mp4):
    patient = accounts.create(Role.PATIENT)
    content = mp4(30.0, version=1)  # en-tête version 1 (dates et durée sur 64 bits)
    response = upload(client, accounts.headers(patient), content, filename="BRAS.MOV", exercise="arm_abduction")
    assert response.status_code == 201
    assert response.json()["exercise"] == "arm_abduction"


@pytest.mark.parametrize(
    "filename, kind, status, code",
    [
        ("squat.avi", "video", 415, "UNSUPPORTED_FORMAT"),
        ("squat.mp4", "garbage", 415, "UNSUPPORTED_FORMAT"),
        ("squat.mp4", "too_long", 422, "VIDEO_TOO_LONG"),
    ],
)
def test_invalid_videos_are_refused_and_not_stored(client, accounts, settings, mp4, filename, kind, status, code):
    content = {"video": mp4(10.0), "garbage": b"ceci n'est pas une video" * 10, "too_long": mp4(61.0)}[kind]
    response = upload(client, accounts.headers(accounts.create(Role.PATIENT)), content, filename=filename)
    assert response.status_code == status
    assert response.json()["code"] == code
    assert stored_files(settings) == []


def test_duration_limit_uses_the_same_rounding_as_the_ai(client, accounts, mp4):
    response = upload(client, accounts.headers(accounts.create(Role.PATIENT)), mp4(60.04))
    assert response.status_code == 201


def test_too_large_video_is_refused(client, accounts, settings, mp4, monkeypatch):
    monkeypatch.setattr(video_check, "MAX_BYTES", 100)  # au lieu de 50 Mo
    response = upload(client, accounts.headers(accounts.create(Role.PATIENT)), mp4(10.0, padding=200))
    assert response.status_code == 413
    assert response.json()["code"] == "VIDEO_TOO_LARGE"
    assert stored_files(settings) == []


@pytest.mark.parametrize("form", [{}, {"exercise": "saut"}])
def test_exercise_is_required_and_checked(client, accounts, mp4, form):
    headers = accounts.headers(accounts.create(Role.PATIENT))
    response = client.post("/videos", files={"file": ("a.mp4", mp4(5.0))}, data=form, headers=headers)
    assert response.status_code == 422
    assert response.json()["code"] == "VALIDATION_ERROR"


def test_upload_requires_a_patient_account(client, accounts, mp4):
    assert upload(client, {}, mp4(5.0)).status_code == 401
    assert upload(client, accounts.headers(accounts.create(Role.KINE)), mp4(5.0)).status_code == 403


def test_no_orphan_file_when_the_database_fails(client, accounts, settings, mp4, monkeypatch):
    headers = accounts.headers(accounts.create(Role.PATIENT))

    def failing_add_video(self, **kwargs):
        raise RuntimeError("base indisponible")

    monkeypatch.setattr(Repository, "add_video", failing_add_video)
    with pytest.raises(RuntimeError, match="base indisponible"):
        upload(client, headers, mp4(5.0))
    assert stored_files(settings) == []  # le fichier déjà déposé a été supprimé


# ---------------------------------------------------------------- GET /videos : qui voit quoi (M4.8)
def test_each_patient_sees_only_his_own_videos(client, accounts, mp4):
    alice, bob = accounts.create(Role.PATIENT), accounts.create(Role.PATIENT)
    alice_headers, bob_headers = accounts.headers(alice), accounts.headers(bob)
    alice_ids = [upload(client, alice_headers, mp4(5.0 + i)).json()["id"] for i in range(2)]
    bob_ids = [upload(client, bob_headers, mp4(8.0)).json()["id"]]

    alice_sees = client.get("/videos", headers=alice_headers).json()
    bob_sees = client.get("/videos", headers=bob_headers).json()
    assert [v["id"] for v in alice_sees] == alice_ids[::-1]  # les plus récentes d'abord
    assert [v["id"] for v in bob_sees] == bob_ids
    assert {v["patient_id"] for v in alice_sees} == {str(alice.id)}


def test_kine_sees_only_the_videos_of_his_patients(client, accounts, mp4):
    kine, other_kine = accounts.create(Role.KINE), accounts.create(Role.KINE)
    mine = accounts.create(Role.PATIENT, kine=kine)
    not_mine = accounts.create(Role.PATIENT, kine=other_kine)
    unlinked = accounts.create(Role.PATIENT)
    expected = upload(client, accounts.headers(mine), mp4(5.0)).json()["id"]
    for patient in (not_mine, unlinked):
        upload(client, accounts.headers(patient), mp4(5.0))

    assert [v["id"] for v in client.get("/videos", headers=accounts.headers(kine)).json()] == [expected]
    lonely_kine = accounts.create(Role.KINE)
    assert client.get("/videos", headers=accounts.headers(lonely_kine)).json() == []


def test_admin_never_sees_videos(client, accounts, mp4):
    upload(client, accounts.headers(accounts.create(Role.PATIENT)), mp4(5.0))
    response = client.get("/videos", headers=accounts.headers(accounts.create(Role.ADMIN)))
    assert response.status_code == 403
    assert response.json()["code"] == "FORBIDDEN"


def test_video_list_requires_a_token(client):
    assert client.get("/videos").status_code == 401
