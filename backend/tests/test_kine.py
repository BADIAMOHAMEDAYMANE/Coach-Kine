"""M4.5 : comptes et liens kiné–patient (GET et POST /kine/patients)."""

from app.models import UsageEventType

from coach_contracts.conventions import Role


def add_patient(client, headers, email, full_name="Nouveau Patient"):
    return client.post("/kine/patients", json={"email": email, "full_name": full_name}, headers=headers)


def test_new_patient_is_created_and_linked(client, accounts):
    kine = accounts.create(Role.KINE)
    headers = accounts.headers(kine)

    response = add_patient(client, headers, "Nouveau@Demo.Local")
    assert response.status_code == 201
    created = response.json()
    assert created["email"] == "nouveau@demo.local"
    assert created["role"] == "patient"
    assert client.get("/kine/patients", headers=headers).json() == [created]


def test_patient_created_by_a_kine_cannot_log_in_yet(client, accounts):
    headers = accounts.headers(accounts.create(Role.KINE))
    add_patient(client, headers, "sans-mot-de-passe@demo.local")
    for password in ("", "mot-de-passe-123", "!"):
        response = client.post("/auth/login", json={"email": "sans-mot-de-passe@demo.local", "password": password})
        assert response.status_code in (401, 422)


def test_existing_patient_is_linked_without_being_modified(client, accounts):
    kine = accounts.create(Role.KINE)
    patient = accounts.create(Role.PATIENT)
    response = add_patient(client, accounts.headers(kine), patient.email, full_name="Autre Nom")
    assert response.status_code == 201
    assert response.json()["id"] == str(patient.id)
    assert response.json()["full_name"] == patient.full_name
    assert accounts.kine_of(patient.id) == kine.id


def test_impossible_links_are_refused(client, accounts):
    kine = accounts.create(Role.KINE)
    other_kine = accounts.create(Role.KINE)
    mine = accounts.create(Role.PATIENT, kine=kine)
    followed_elsewhere = accounts.create(Role.PATIENT, kine=other_kine)
    headers = accounts.headers(kine)

    for email in (mine.email, followed_elsewhere.email, other_kine.email, accounts.create(Role.ADMIN).email):
        response = add_patient(client, headers, email)
        assert response.status_code == 409, email
        assert response.json()["code"] == "CONFLICT"
    assert accounts.kine_of(followed_elsewhere.id) == other_kine.id


def test_kine_sees_only_his_patients(client, accounts):
    kine = accounts.create(Role.KINE)
    other_kine = accounts.create(Role.KINE)
    mine = [accounts.create(Role.PATIENT, kine=kine) for _ in range(2)]
    accounts.create(Role.PATIENT, kine=other_kine)
    accounts.create(Role.PATIENT)

    listed = client.get("/kine/patients", headers=accounts.headers(kine)).json()
    assert {p["id"] for p in listed} == {str(p.id) for p in mine}
    assert [p["full_name"] for p in listed] == sorted(p["full_name"] for p in listed)


def test_invalid_email_is_refused(client, accounts):
    response = add_patient(client, accounts.headers(accounts.create(Role.KINE)), "pas-un-email")
    assert response.status_code == 422
    assert response.json()["code"] == "VALIDATION_ERROR"


def test_link_is_counted_for_admin_statistics(client, accounts):
    kine = accounts.create(Role.KINE)
    patient_id = add_patient(client, accounts.headers(kine), "compte@demo.local").json()["id"]
    linked = [e for e in accounts.events() if e.event_type == UsageEventType.PATIENT_LINKED]
    assert [(str(e.user_id), e.kine_id) for e in linked] == [(patient_id, kine.id)]  # un événement, pas deux


def test_refused_link_is_not_counted(client, accounts):
    kine = accounts.create(Role.KINE)
    headers = accounts.headers(kine)
    add_patient(client, headers, "compte@demo.local")
    assert add_patient(client, headers, "compte@demo.local").status_code == 409
    assert len([e for e in accounts.events() if e.event_type == UsageEventType.PATIENT_LINKED]) == 1
