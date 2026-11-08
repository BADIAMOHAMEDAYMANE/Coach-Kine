"""Configuration du backend, lue uniquement dans les variables d'environnement (contrat C1).

Le même code tourne en local (Docker Compose) et en ligne (Space Hugging Face + Supabase) :
seules les valeurs changent (voir .env.example et infra/README.md).
"""

import os
from collections.abc import Mapping
from dataclasses import dataclass
from functools import lru_cache

STORAGE_BACKENDS = ("local", "supabase")


class ConfigError(RuntimeError):
    """Variable d'environnement absente ou invalide."""


@dataclass(frozen=True)
class Settings:
    database_url: str
    storage_backend: str = "local"
    storage_dir: str = "storage"
    supabase_url: str = ""
    supabase_service_key: str = ""
    supabase_bucket: str = "videos"

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> "Settings":
        env = os.environ if env is None else env

        def read(name: str, default: str = "") -> str:
            return env.get(name, "").strip() or default

        database_url = read("DATABASE_URL")
        if not database_url:
            raise ConfigError("DATABASE_URL est absente (voir .env.example)")

        storage_backend = read("STORAGE_BACKEND", "local").lower()
        if storage_backend not in STORAGE_BACKENDS:
            raise ConfigError(f"STORAGE_BACKEND doit valoir {' ou '.join(STORAGE_BACKENDS)}, pas {storage_backend!r}")

        settings = cls(
            database_url=database_url,
            storage_backend=storage_backend,
            storage_dir=read("STORAGE_DIR", "storage"),
            supabase_url=read("SUPABASE_URL").rstrip("/"),
            supabase_service_key=read("SUPABASE_SERVICE_KEY"),
            supabase_bucket=read("SUPABASE_BUCKET", "videos"),
        )
        if storage_backend == "supabase" and not (settings.supabase_url and settings.supabase_service_key):
            raise ConfigError("STORAGE_BACKEND=supabase exige SUPABASE_URL et SUPABASE_SERVICE_KEY")
        return settings


@lru_cache
def get_settings() -> Settings:
    """Configuration de l'application, lue une seule fois."""
    return Settings.from_env()
