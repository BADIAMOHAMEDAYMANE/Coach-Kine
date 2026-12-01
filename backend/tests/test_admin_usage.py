"""M4.12 : statistiques d'usage de l'espace admin (GET /admin/usage), calculées depuis usage_events seulement."""

from datetime import UTC, date, datetime, timedelta

import pytest
from app.models import UsageEvent, UsageEventType
from app.services.usage import PeriodError, resolve_period, week_start

from coach_contracts.api import UsageStats
from coach_contracts.conventions import Role

LOGIN, LINKED = UsageEventType.LOGIN, UsageEventType.PATIENT_LINKED
UPLOADED, ANALYSED = UsageEventType.VIDEO_UPLOADED, UsageEventType.ANALYSIS_DONE

# Période fixe de deux semaines, du lundi 4 au dimanche 17 mars 2024 (dans le passé : aucun événement réel)
START, END = date(2024, 3, 4), date(2024, 3, 17)
DEMO_KINE = "9d8c7b6a-5e4f-4a3b-8c2d-1e0f9a8b7c6d"  # kine@demo.local (seed.json)


def at(day: date, hour: int = 12, minute: int = 0, second: int = 0) -> datetime:
    return datetime(day.year, day.month, day.day, hour, minute, second, tzinfo=UTC)


def add_events(accounts, *events: tuple) -> None:
    """Événements datés écrits directement en base : (type, user_id, kine_id, date[, valeur])."""
    with accounts.repo() as repo:
        for event_type, user_id, kine_id, occurred_at, *value in events:
            repo.session.add(
                UsageEvent(
                    event_type=event_type,
                    user_id=user_id,
                    kine_id=kine_id,
                    occurred_at=occurred_at,
                    value=value[0] if value else 1.0,
                )
            )
        repo.commit()


def get_usage(client, headers, **period):
    return client.get("/admin/usage", params=period, headers=headers)


def upload(client, headers, content: bytes):
    files = {"file": ("video.mp4", content, "video/mp4")}
    response = client.post("/videos", files=files, data={"exercise": "squat"}, headers=headers)
    assert response.status_code == 201, response.text


# ---------------------------------------------------------------- Droits
def test_only_the_admin_reads_usage(client, accounts):
    response = client.get("/admin/usage")
    assert response.status_code == 401
    assert response.json()["code"] == "UNAUTHORIZED"

    for role in (Role.PATIENT, Role.KINE):
        response = get_usage(client, accounts.headers(accounts.create(role)))
        assert response.status_code == 403
        assert response.json() == {"code": "FORBIDDEN", "detail": "Accès réservé au rôle : admin"}

    assert get_usage(client, accounts.headers(accounts.create(Role.ADMIN))).status_code == 200


def test_disabled_admin_is_refused(client, accounts):
    admin = accounts.create(Role.ADMIN)
    headers = accounts.headers(admin)
    with accounts.repo() as repo:
        repo.get_user(admin.id).active = False
        repo.commit()
    response = get_usage(client, headers)
    assert response.status_code == 403
    assert response.json()["code"] == "ACCOUNT_DISABLED"


# ---------------------------------------------------------------- Parcours réel par l'API
def test_usage_follows_what_users_do(client, accounts, mp4):
    kine = accounts.create(Role.KINE)
    first = accounts.create(Role.PATIENT, kine=kine)
    accounts.create(Role.PATIENT, kine=kine)  # rattaché, ne se connecte jamais
    accounts.headers(kine)
    patient_headers = accounts.headers(first)
    upload(client, patient_headers, mp4(20.0))  # analysée aussitôt par le stub (AI_MODE=stub)
    upload(client, patient_headers, mp4(40.0))

    response = get_usage(client, accounts.headers(accounts.create(Role.ADMIN)))
    assert response.status_code == 200
    stats = response.json()
    assert stats["active_users"] == 2  # le kiné et le patient qui s'est connecté ; pas l'admin
    assert stats["videos_uploaded"] == 2
    assert stats["minutes_analyzed"] == pytest.approx(1.0)  # 20 s + 40 s
    assert stats["by_kine"] == [{"kine_id": str(kine.id), "patients": 2, "videos": 2}]
    this_week = week_start(date.fromisoformat(stats["period_end"])).isoformat()
    assert stats["by_week"][-1] == {"week_start": this_week, "videos": 2, "minutes_analyzed": pytest.approx(1.0)}
    assert all(week["videos"] == 0 for week in stats["by_week"][:-1])


def test_usage_reveals_no_content(client, accounts, mp4):
    kine = accounts.create(Role.KINE)
    patient = accounts.create(Role.PATIENT, kine=kine)
    upload(client, accounts.headers(patient), mp4(20.0))

    response = get_usage(client, accounts.headers(accounts.create(Role.ADMIN)))
    assert set(response.json()) == set(UsageStats.model_fields)  # le format du contrat C2, rien de plus
    for user in (kine, patient):
        assert user.full_name not in response.text
        assert user.email not in response.text
    assert str(patient.id) not in response.text  # seuls les identifiants des kinés apparaissent


def test_default_period_is_the_last_four_weeks(client, accounts):
    headers = accounts.headers(accounts.create(Role.ADMIN))
    before = datetime.now(UTC).date()
    stats = get_usage(client, headers).json()
    after = datetime.now(UTC).date()

    end, start = date.fromisoformat(stats["period_end"]), date.fromisoformat(stats["period_start"])
    assert end in (before, after)  # aujourd'hui (UTC)
    assert start == week_start(end) - timedelta(weeks=3)
    assert start.weekday() == 0  # un lundi
    assert [week["week_start"] for week in stats["by_week"]] == [
        (start + timedelta(weeks=n)).isoformat() for n in range(4)
    ]


def test_demo_links_are_counted(start_api):
    with start_api(demo_mode=True) as (client, _):
        token = client.post("/auth/login", json={"email": "admin@demo.local", "password": "demo-admin-2026"})
        stats = get_usage(client, {"Authorization": f"Bearer {token.json()['access_token']}"}).json()
        assert stats["by_kine"] == [{"kine_id": DEMO_KINE, "patients": 2, "videos": 0}]
        assert stats["active_users"] == 0  # seul l'admin s'est connecté


# ---------------------------------------------------------------- Règles de comptage sur une période fixe
@pytest.fixture
def history(client, accounts):
    """Deux kinés et leurs patients ; événements autour de la période START–END (semaines du 4 et du 11 mars)."""
    kine, other_kine, late_kine = (accounts.create(Role.KINE) for _ in range(3))
    p1, p2, p3, p4 = (accounts.create(Role.PATIENT) for _ in range(4))
    admin = accounts.create(Role.ADMIN)
    week2 = START + timedelta(weeks=1)
    add_events(
        accounts,
        # Rattachements : comptés s'ils ont eu lieu avant la fin de la période
        (LINKED, p1.id, kine.id, at(START - timedelta(days=30))),
        (LINKED, p2.id, kine.id, at(END, 23, 59, 59)),  # dernier instant de la période : compté
        (LINKED, p3.id, other_kine.id, at(START - timedelta(days=10))),
        (LINKED, None, other_kine.id, at(START - timedelta(days=5))),  # patient supprimé : plus compté
        (LINKED, p4.id, late_kine.id, at(END + timedelta(days=1), 0)),  # après la période : pas compté
        # Connexions : p1 au premier instant de la période ; p2 juste avant et juste après ; l'admin pendant
        (LOGIN, p1.id, None, at(START, 0)),
        (LOGIN, p2.id, None, at(START - timedelta(days=1), 23, 59, 59)),
        (LOGIN, p2.id, None, at(END + timedelta(days=1), 0)),
        (LOGIN, admin.id, None, at(START + timedelta(days=3))),
        # Vidéos : p1 au premier instant de la période, puis le mardi suivant ; p3 au dernier instant
        # (actif sans connexion) ; une vidéo d'un patient supprimé (comptée, sans kiné) ; p4 juste après la période
        (UPLOADED, p1.id, kine.id, at(START, 0)),
        (UPLOADED, p1.id, kine.id, at(week2 + timedelta(days=1))),
        (UPLOADED, p3.id, other_kine.id, at(END, 23, 59, 59)),
        (UPLOADED, None, None, at(week2 + timedelta(days=2))),
        (UPLOADED, p4.id, late_kine.id, at(END + timedelta(days=1), 0)),
        # Analyses terminées : durée en secondes
        (ANALYSED, p1.id, kine.id, at(START + timedelta(days=1)), 30.0),
        (ANALYSED, p1.id, kine.id, at(week2 + timedelta(days=1)), 60.0),
        (ANALYSED, p4.id, late_kine.id, at(END + timedelta(days=1), 0), 99.0),
    )
    return {"kine": kine, "other_kine": other_kine, "headers": accounts.headers(admin)}


def test_counting_rules(client, history):
    response = get_usage(client, history["headers"], start=START.isoformat(), end=END.isoformat())
    assert response.status_code == 200
    assert response.json() == {
        "period_start": "2024-03-04",
        "period_end": "2024-03-17",
        "active_users": 2,  # p1 (connexion) et p3 (vidéo) ; ni p2 (hors période), ni l'admin
        "videos_uploaded": 4,
        "minutes_analyzed": pytest.approx(1.5),  # 30 s + 60 s
        "by_kine": [  # le plus actif d'abord ; late_kine absent (patient rattaché après la période)
            {"kine_id": str(history["kine"].id), "patients": 2, "videos": 2},
            {"kine_id": str(history["other_kine"].id), "patients": 1, "videos": 1},
        ],
        "by_week": [
            {"week_start": "2024-03-04", "videos": 1, "minutes_analyzed": pytest.approx(0.5)},
            {"week_start": "2024-03-11", "videos": 3, "minutes_analyzed": pytest.approx(1.0)},
        ],
    }


def test_period_not_starting_on_a_monday(client, history):
    # Du mercredi 6 au mardi 12 mars : la vidéo du lundi 4 n'est pas comptée ; semaines datées de leur lundi
    stats = get_usage(client, history["headers"], start="2024-03-06", end="2024-03-12").json()
    assert stats["videos_uploaded"] == 1
    assert [(week["week_start"], week["videos"]) for week in stats["by_week"]] == [("2024-03-04", 0), ("2024-03-11", 1)]


def test_period_before_any_event_is_empty(client, history):
    stats = get_usage(client, history["headers"], start="2023-01-02", end="2023-01-08").json()
    assert stats["active_users"] == stats["videos_uploaded"] == 0
    assert stats["minutes_analyzed"] == 0
    assert stats["by_kine"] == []
    assert stats["by_week"] == [{"week_start": "2023-01-02", "videos": 0, "minutes_analyzed": 0}]


# ---------------------------------------------------------------- Période demandée
@pytest.mark.parametrize(
    ("period", "detail"),
    [
        ({"start": "2024-03-17", "end": "2024-03-04"}, "date de début (start) est après la date de fin"),
        ({"start": "2023-01-01", "end": "2024-01-02"}, "366 jours au plus"),  # 367 jours
        ({"start": "2024-13-01"}, "start"),
        ({"end": "hier"}, "end"),
    ],
)
def test_invalid_period_is_refused(client, accounts, period, detail):
    response = get_usage(client, accounts.headers(accounts.create(Role.ADMIN)), **period)
    assert response.status_code == 422
    assert response.json()["code"] == "VALIDATION_ERROR"
    assert detail in response.json()["detail"]


def test_one_year_is_accepted(client, accounts):
    stats = get_usage(client, accounts.headers(accounts.create(Role.ADMIN)), start="2024-01-01", end="2024-12-31")
    assert stats.status_code == 200  # 366 jours (année bissextile)
    assert len(stats.json()["by_week"]) == 53


@pytest.mark.parametrize(
    ("start", "end", "today", "expected"),
    [
        (None, None, date(2026, 11, 18), (date(2026, 10, 26), date(2026, 11, 18))),  # mercredi : 4 semaines
        (None, date(2026, 11, 15), date(2026, 12, 1), (date(2026, 10, 19), date(2026, 11, 15))),
        (date(2026, 11, 1), None, date(2026, 11, 18), (date(2026, 11, 1), date(2026, 11, 18))),
        (date(2026, 11, 18), date(2026, 11, 18), date(2026, 12, 1), (date(2026, 11, 18), date(2026, 11, 18))),
    ],
)
def test_resolve_period(start, end, today, expected):
    assert resolve_period(start, end, today) == expected


def test_start_after_today_without_end_is_refused():
    with pytest.raises(PeriodError):
        resolve_period(date(2026, 12, 2), None, today=date(2026, 12, 1))


def test_kine_without_patient_or_video_is_not_listed(client, accounts):
    accounts.headers(accounts.create(Role.KINE))  # connecté, mais ni patient ni vidéo
    stats = get_usage(client, accounts.headers(accounts.create(Role.ADMIN))).json()
    assert stats["active_users"] == 1
    assert stats["by_kine"] == []
