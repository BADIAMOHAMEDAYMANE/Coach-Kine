"""M4.14 : commande python -m app.create_user (comptes en ligne avec DEMO_MODE=0)."""

import json

import pytest
from app import create_user
from app.seed import SEED_FILE

from coach_contracts.conventions import Role

PASSWORD = "Un-mot-de-passe-solide"


@pytest.fixture
def database_url(settings, tmp_path) -> str:
    # Base partagée par la commande et l'API : une base SQLite en mémoire disparaîtrait avec le moteur de la commande.
    if settings.database_url.startswith("postgresql"):  # TEST_DATABASE_URL, vidée par la fixture settings
        return settings.database_url
    return f"sqlite:///{tmp_path / 'coach.db'}"


@pytest.fixture(autouse=True)
def isolated_env(monkeypatch, database_url):
    # Ni le .env du dépôt ni l'environnement du poste ne doivent influencer les tests
    monkeypatch.setattr(create_user, "load_dotenv", lambda: None)
    for name in ("STORAGE_BACKEND", "SUPABASE_URL", "SUPABASE_SERVICE_KEY", "AI_MODE", "DEMO_MODE"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("DATABASE_URL", database_url)


@pytest.fixture
def typed(monkeypatch):
    """Réponses tapées aux demandes de mot de passe : typed("a", "a") ; typed.prompts garde les demandes."""

    def set_answers(*answers: str) -> None:
        remaining = list(answers)

        def fake_getpass(prompt: str = "") -> str:
            set_answers.prompts.append(prompt)
            return remaining.pop(0)

        monkeypatch.setattr(create_user, "getpass", fake_getpass)

    set_answers.prompts = []
    return set_answers


@pytest.fixture
def api(start_api, database_url):
    """L'API sur la même base que la commande."""

    def start():
        return start_api(database_url=database_url)

    return start


def login(client, email: str, password: str):
    return client.post("/auth/login", json={"email": email, "password": password})


def test_new_account_can_log_in_through_the_api(typed, api, capsys):
    typed(PASSWORD, PASSWORD)
    assert create_user.main(["Kine@Exemple.fr ", "--role", "kine", "--name", " Camille Kiné "]) == 0

    out, err = capsys.readouterr()
    assert out.strip() == "Compte créé : kine@exemple.fr (kine)"
    assert PASSWORD not in out + err
    assert len(typed.prompts) == 2, "mot de passe demandé deux fois"
    with api() as (client, _):
        response = login(client, "kine@exemple.fr", PASSWORD)
        assert response.status_code == 200, response.text
        assert response.json()["role"] == "kine"
        me = client.get("/me", headers={"Authorization": f"Bearer {response.json()['access_token']}"}).json()
        assert me["full_name"] == "Camille Kiné"


def test_patient_added_by_kine_gets_a_password(typed, api, capsys):
    # Parcours en ligne (M1.16) : compte du kiné par la commande, patient ajouté par le kiné, mot de passe du patient
    typed(PASSWORD, PASSWORD)
    assert create_user.main(["kine@exemple.fr", "--role", "kine", "--name", "Camille Kiné"]) == 0
    with api() as (client, _):
        token = login(client, "kine@exemple.fr", PASSWORD).json()["access_token"]
        added = client.post(
            "/kine/patients",
            json={"email": "patient@exemple.fr", "full_name": "Sam Patient"},
            headers={"Authorization": f"Bearer {token}"},
        )
        assert added.status_code == 201, added.text
        assert login(client, "patient@exemple.fr", PASSWORD).status_code == 401
    capsys.readouterr()

    typed(PASSWORD, PASSWORD)
    assert create_user.main(["patient@exemple.fr"]) == 0

    assert capsys.readouterr().out.strip() == "Mot de passe changé : patient@exemple.fr (patient)"
    with api() as (client, _):
        response = login(client, "patient@exemple.fr", PASSWORD)
        assert response.status_code == 200, response.text
        assert response.json()["role"] == "patient"


def test_new_password_replaces_the_old_one(typed, api):
    with api() as (_, accounts):
        admin = accounts.create(Role.ADMIN)
    typed(PASSWORD, PASSWORD)
    # Mêmes rôle et nom que le compte : la commande peut être relancée telle quelle
    assert create_user.main([admin.email, "--role", "admin", "--name", admin.full_name]) == 0

    with api() as (client, accounts):
        assert login(client, admin.email, accounts.password).status_code == 401
        assert login(client, admin.email, PASSWORD).status_code == 200


def test_patient_without_kine_gets_a_note(typed, capsys):
    typed(PASSWORD, PASSWORD)
    assert create_user.main(["patient@exemple.fr", "--role", "patient", "--name", "Sam Patient"]) == 0
    assert "À noter : patient sans kiné" in capsys.readouterr().out


def test_disabled_account_gets_a_note(typed, api, capsys):
    with api() as (_, accounts):
        kine = accounts.create(Role.KINE, active=False)
    typed(PASSWORD, PASSWORD)
    assert create_user.main([kine.email]) == 0
    assert "À noter : compte désactivé" in capsys.readouterr().out


@pytest.mark.parametrize(
    ("answers", "message"),
    [
        ((PASSWORD, PASSWORD + "!"), "les deux saisies diffèrent"),
        (("court-11car",), "trop court"),
        (("é" * 37,), "trop long"),  # 37 caractères, 74 octets : bcrypt n'en lit que 72
    ],
)
def test_bad_password_creates_nothing(typed, api, capsys, answers, message):
    typed(*answers)
    assert create_user.main(["kine@exemple.fr", "--role", "kine", "--name", "Camille Kiné"]) == 1

    out, err = capsys.readouterr()
    assert message in err
    assert out == ""
    with api() as (client, _):
        assert login(client, "kine@exemple.fr", answers[0]).status_code == 401


def test_public_demo_password_is_refused(typed, capsys):
    demo_password = json.loads(SEED_FILE.read_text(encoding="utf-8"))["users"][0]["password"]
    typed(demo_password, demo_password)
    assert create_user.main(["admin@exemple.fr", "--role", "admin", "--name", "Admin"]) == 1
    assert "mot de passe public" in capsys.readouterr().err


def test_unknown_account_needs_role_and_name(typed, capsys):
    typed()
    assert create_user.main(["inconnu@exemple.fr", "--role", "kine"]) == 1
    assert "pour le créer, indiquer --role et --name" in capsys.readouterr().err
    assert typed.prompts == [], "aucun mot de passe demandé pour rien"


@pytest.mark.parametrize(
    ("options", "message"),
    [(["--role", "admin"], "ne change pas le rôle"), (["--name", "Autre Nom"], "ne change pas le nom")],
)
def test_existing_account_keeps_its_role_and_name(typed, api, capsys, options, message):
    with api() as (_, accounts):
        kine = accounts.create(Role.KINE)
    typed(PASSWORD, PASSWORD)
    assert create_user.main([kine.email, *options]) == 1

    assert message in capsys.readouterr().err
    assert typed.prompts == []
    with api() as (client, accounts):
        assert login(client, kine.email, accounts.password).status_code == 200


def test_cancel_during_password_entry(monkeypatch, api, capsys):
    def interrupted(prompt=""):
        raise KeyboardInterrupt

    monkeypatch.setattr(create_user, "getpass", interrupted)
    assert create_user.main(["kine@exemple.fr", "--role", "kine", "--name", "Camille Kiné"]) == 1
    assert "Annulé : aucun changement." in capsys.readouterr().err
    with api() as (_, accounts), accounts.repo() as repo:
        assert repo.get_user_by_email("kine@exemple.fr") is None


@pytest.mark.parametrize("email", ["pas-un-email", "a b@exemple.fr", "x@" + "e" * 320 + ".fr"])
def test_invalid_email_is_refused(typed, capsys, email):
    typed()
    assert create_user.main([email, "--role", "kine", "--name", "Camille Kiné"]) == 1
    assert "adresse e-mail invalide" in capsys.readouterr().err


def test_unknown_role_is_refused(capsys):
    with pytest.raises(SystemExit) as exit_info:
        create_user.main(["kine@exemple.fr", "--role", "superadmin", "--name", "Camille Kiné"])
    assert exit_info.value.code == 2
    assert "invalid choice" in capsys.readouterr().err


def test_missing_database_url(monkeypatch, capsys):
    monkeypatch.delenv("DATABASE_URL")
    assert create_user.main(["kine@exemple.fr"]) == 1
    assert "Configuration KO" in capsys.readouterr().err
