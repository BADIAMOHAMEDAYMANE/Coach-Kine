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
