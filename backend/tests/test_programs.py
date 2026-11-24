"""M4.11 : programmes du patient (PUT et GET /kine/patients/{id}/program, GET /me/program)
et règle d'envoi : une vidéo seulement pour un exercice du programme."""

import uuid
from datetime import datetime
from pathlib import Path

import pytest

from coach_contracts.conventions import Exercise, Role

SQUAT = {"exercise": "squat", "sets": 3, "reps": 10, "frequency_per_week": 3, "instructions": "Dos droit."}
ARM = {"exercise": "arm_abduction", "sets": 2, "reps": 12, "frequency_per_week": 4, "instructions": ""}


def put_program(client, headers, patient_id, items):
    return client.put(f"/kine/patients/{patient_id}/program", json=items, headers=headers)


def upload(client, headers, content: bytes, exercise="squat"):
    files = {"file": ("video.mp4", content, "video/mp4")}
    return client.post("/videos", files=files, data={"exercise": exercise}, headers=headers)


# ---------------------------------------------------------------- Écrire et lire un programme
def test_kine_prescribes_and_patient_reads_the_program(client, accounts):
    kine = accounts.create(Role.KINE)
    patient = accounts.create(Role.PATIENT, kine=kine, program=())
    kine_headers, patient_headers = accounts.headers(kine), accounts.headers(patient)

    response = put_program(client, kine_headers, patient.id, [SQUAT, ARM])
    assert response.status_code == 200
    program = response.json()
    assert program["patient_id"] == str(patient.id)
    assert program["items"] == [SQUAT, ARM]
    assert datetime.fromisoformat(program["updated_at"]).tzinfo is not None  # date avec fuseau (C1)

    assert client.get("/me/program", headers=patient_headers).json() == program
    assert client.get(f"/kine/patients/{patient.id}/program", headers=kine_headers).json() == program


def test_program_is_replaced_entirely(client, accounts):
    kine = accounts.create(Role.KINE)
    patient = accounts.create(Role.PATIENT, kine=kine, program=())
    headers = accounts.headers(kine)
    first = put_program(client, headers, patient.id, [SQUAT, ARM]).json()

    second = put_program(client, headers, patient.id, [ARM]).json()
    assert second["items"] == [ARM]
    assert second["updated_at"] >= first["updated_at"]
    assert put_program(client, headers, patient.id, []).json()["items"] == []  # liste vide : plus aucun exercice


def test_missing_program_gives_not_found(client, accounts):
    kine = accounts.create(Role.KINE)
    patient = accounts.create(Role.PATIENT, kine=kine, program=())

    response = client.get("/me/program", headers=accounts.headers(patient))
    assert response.status_code == 404
    assert response.json()["code"] == "NOT_FOUND"
    assert "pas encore prescrit" in response.json()["detail"]
    assert client.get(f"/kine/patients/{patient.id}/program", headers=accounts.headers(kine)).status_code == 404


def test_demo_patients_have_their_program(start_api):
    with start_api(demo_mode=True) as (client, _):
        token = client.post("/auth/login", json={"email": "patient1@demo.local", "password": "demo-patient-2026"})
        headers = {"Authorization": f"Bearer {token.json()['access_token']}"}
        items = client.get("/me/program", headers=headers).json()["items"]
        assert [item["exercise"] for item in items] == ["squat"]


# ---------------------------------------------------------------- Droits
def test_kine_cannot_touch_the_program_of_another_kines_patient(client, accounts):
    kine, other_kine = accounts.create(Role.KINE), accounts.create(Role.KINE)
    not_mine = accounts.create(Role.PATIENT, kine=other_kine, program=(Exercise.ARM_ABDUCTION,))
    headers = accounts.headers(kine)

    for patient_id in (not_mine.id, uuid.uuid4()):  # patient d'un autre kiné, ou inexistant : même réponse
        for response in (
            put_program(client, headers, patient_id, [SQUAT]),
            client.get(f"/kine/patients/{patient_id}/program", headers=headers),
        ):
            assert response.status_code == 404
            assert response.json() == {"code": "NOT_FOUND", "detail": "Patient introuvable parmi vos patients"}
    other_headers = accounts.headers(other_kine)
    program = client.get(f"/kine/patients/{not_mine.id}/program", headers=other_headers).json()
    assert [item["exercise"] for item in program["items"]] == ["arm_abduction"]  # inchangé


@pytest.mark.parametrize(
    "role, method, path",
    [
        (Role.PATIENT, "PUT", "/kine/patients/{id}/program"),
        (Role.PATIENT, "GET", "/kine/patients/{id}/program"),
        (Role.KINE, "GET", "/me/program"),
        (Role.ADMIN, "GET", "/me/program"),
        (Role.ADMIN, "PUT", "/kine/patients/{id}/program"),
    ],
)
def test_each_program_route_checks_the_role(client, accounts, role, method, path):
    patient = accounts.create(Role.PATIENT, kine=accounts.create(Role.KINE))
    user = patient if role == Role.PATIENT else accounts.create(role)
    response = client.request(method, path.format(id=patient.id), json=[SQUAT], headers=accounts.headers(user))
    assert response.status_code == 403
    assert response.json()["code"] == "FORBIDDEN"


@pytest.mark.parametrize(
    "body",
    [
        [SQUAT | {"sets": 0}],
        [SQUAT | {"reps": 51}],
        [SQUAT | {"exercise": "pompes"}],
        SQUAT,  # un objet au lieu d'une liste
    ],
)
def test_invalid_program_is_refused(client, accounts, body):
    kine = accounts.create(Role.KINE)
    patient = accounts.create(Role.PATIENT, kine=kine)
    response = put_program(client, accounts.headers(kine), patient.id, body)
    assert response.status_code == 422
    assert response.json()["code"] == "VALIDATION_ERROR"


# ---------------------------------------------------------------- Règle d'envoi : le kiné prescrit d'abord
@pytest.mark.parametrize(
    "program, exercise",
    [((), "squat"), ((Exercise.SQUAT,), "arm_abduction"), ((Exercise.ARM_ABDUCTION,), "squat")],
)
def test_upload_outside_the_program_is_refused(client, accounts, settings, mp4, program, exercise):
    patient = accounts.create(Role.PATIENT, program=program)
    response = upload(client, accounts.headers(patient), mp4(10.0), exercise=exercise)
    assert response.status_code == 409
    assert response.json()["code"] == "EXERCISE_NOT_IN_PROGRAM"
    assert not [p for p in Path(settings.storage_dir).rglob("*") if p.is_file()]  # rien n'est stocké


def test_prescribe_then_film(client, accounts, mp4):
    kine = accounts.create(Role.KINE)
    patient = accounts.create(Role.PATIENT, kine=kine, program=())
    patient_headers = accounts.headers(patient)
    assert upload(client, patient_headers, mp4(10.0)).status_code == 409  # pas encore de programme

    put_program(client, accounts.headers(kine), patient.id, [SQUAT])
    assert upload(client, patient_headers, mp4(10.0)).status_code == 201
    assert upload(client, patient_headers, mp4(10.0), exercise="arm_abduction").status_code == 409
