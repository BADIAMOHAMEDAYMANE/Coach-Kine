import pytest
from app.config import ConfigError, Settings

DB = "postgresql+psycopg://coach:pw@db:5432/coach"


def test_defaults_use_local_storage():
    settings = Settings.from_env({"DATABASE_URL": DB})
    assert settings.database_url == DB
    assert settings.storage_backend == "local"
    assert settings.supabase_bucket == "videos"


def test_database_url_is_required():
    with pytest.raises(ConfigError, match="DATABASE_URL"):
        Settings.from_env({"DATABASE_URL": "  "})


def test_unknown_storage_backend_is_rejected():
    with pytest.raises(ConfigError, match="STORAGE_BACKEND"):
        Settings.from_env({"DATABASE_URL": DB, "STORAGE_BACKEND": "s3"})


def test_supabase_storage_requires_url_and_key():
    with pytest.raises(ConfigError, match="SUPABASE_SERVICE_KEY"):
        Settings.from_env({"DATABASE_URL": DB, "STORAGE_BACKEND": "supabase", "SUPABASE_URL": "https://x.supabase.co"})


def test_supabase_settings_are_read():
    settings = Settings.from_env(
        {
            "DATABASE_URL": DB,
            "STORAGE_BACKEND": "Supabase",
            "SUPABASE_URL": "https://x.supabase.co/",
            "SUPABASE_SERVICE_KEY": "secret",
            "SUPABASE_BUCKET": "videos-test",
        }
    )
    assert settings.storage_backend == "supabase"
    assert settings.supabase_url == "https://x.supabase.co"
    assert settings.supabase_bucket == "videos-test"


# ---------------------------------------------------------------- Variables du serveur d'API (M4.3, M4.4, M4.7)
def test_api_settings_are_read():
    settings = Settings.from_env(
        {
            "DATABASE_URL": DB,
            "JWT_SECRET": "s" * 40,
            "JWT_EXPIRE_MINUTES": "30",
            "ALLOWED_ORIGINS": "http://localhost:3000, https://coach.vercel.app/ ,",
            "DEMO_MODE": "1",
        }
    )
    assert settings.jwt_expire_minutes == 30
    assert settings.allowed_origins == ("http://localhost:3000", "https://coach.vercel.app")
    assert settings.demo_mode is True
    settings.check_for_api()


def test_api_settings_defaults():
    settings = Settings.from_env({"DATABASE_URL": DB})
    assert settings.jwt_expire_minutes == 120
    assert settings.allowed_origins == ()
    assert settings.demo_mode is False


@pytest.mark.parametrize(
    "name, value",
    [("JWT_EXPIRE_MINUTES", "deux heures"), ("JWT_EXPIRE_MINUTES", "0"), ("DEMO_MODE", "peut-être")],
)
def test_invalid_api_settings_are_rejected(name, value):
    with pytest.raises(ConfigError, match=name):
        Settings.from_env({"DATABASE_URL": DB, name: value})


@pytest.mark.parametrize("secret", ["", "change-me"])
def test_api_requires_a_long_jwt_secret(secret):
    with pytest.raises(ConfigError, match="JWT_SECRET"):
        Settings.from_env({"DATABASE_URL": DB, "JWT_SECRET": secret}).check_for_api()


# ---------------------------------------------------------------- IA choisie par AI_MODE (M4.9)
def test_ai_mode_defaults_to_stub():
    assert Settings.from_env({"DATABASE_URL": DB}).ai_mode == "stub"
    assert Settings.from_env({"DATABASE_URL": DB, "AI_MODE": " Local "}).ai_mode == "local"


def test_unknown_ai_mode_is_rejected():
    with pytest.raises(ConfigError, match="AI_MODE"):
        Settings.from_env({"DATABASE_URL": DB, "AI_MODE": "cloud"})
