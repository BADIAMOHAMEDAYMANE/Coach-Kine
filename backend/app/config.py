"""Configuration du backend, lue uniquement dans les variables d'environnement (contrat C1).

Le même code tourne en local (Docker Compose) et en ligne : seules les valeurs changent
(voir .env.example et infra/README.md).
"""

import os
from collections.abc import Mapping
from dataclasses import dataclass
from functools import lru_cache

STORAGE_BACKENDS = ("local", "supabase")
# stub : ai/stub.py, exemple officiel du contrat C4 (jusqu'au Sprint 3) ; local : vraie IA (ai/core/analyze.py)
AI_MODES = ("stub", "local")
MIN_JWT_SECRET_LENGTH = 32  # longueur minimale recommandée pour HS256 (RFC 7518, § 3.2)
_TRUE = ("1", "true", "yes", "on")
_FALSE = ("", "0", "false", "no", "off")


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
    jwt_secret: str = ""
    jwt_expire_minutes: int = 120
    allowed_origins: tuple[str, ...] = ()
    demo_mode: bool = False
    ai_mode: str = "stub"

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

        ai_mode = read("AI_MODE", "stub").lower()
        if ai_mode not in AI_MODES:
            raise ConfigError(f"AI_MODE doit valoir {' ou '.join(AI_MODES)}, pas {ai_mode!r}")

        settings = cls(
            database_url=database_url,
            storage_backend=storage_backend,
            storage_dir=read("STORAGE_DIR", "storage"),
            supabase_url=read("SUPABASE_URL").rstrip("/"),
            supabase_service_key=read("SUPABASE_SERVICE_KEY"),
            supabase_bucket=read("SUPABASE_BUCKET", "videos"),
            jwt_secret=read("JWT_SECRET"),
            jwt_expire_minutes=_positive_int(read("JWT_EXPIRE_MINUTES", "120"), "JWT_EXPIRE_MINUTES"),
            allowed_origins=_origins(read("ALLOWED_ORIGINS")),
            demo_mode=_boolean(read("DEMO_MODE"), "DEMO_MODE"),
            ai_mode=ai_mode,
        )
        if storage_backend == "supabase" and not (settings.supabase_url and settings.supabase_service_key):
            raise ConfigError("STORAGE_BACKEND=supabase exige SUPABASE_URL et SUPABASE_SERVICE_KEY")
        return settings

    def check_for_api(self) -> None:
        """Contrôles propres au serveur d'API (le script check_connections n'en a pas besoin)."""
        if len(self.jwt_secret) < MIN_JWT_SECRET_LENGTH:
            raise ConfigError(
                f"JWT_SECRET doit faire au moins {MIN_JWT_SECRET_LENGTH} caractères ; en générer une avec : "
                'python -c "import secrets; print(secrets.token_urlsafe(48))"'
            )


def _positive_int(value: str, name: str) -> int:
    try:
        number = int(value)
    except ValueError:
        raise ConfigError(f"{name} doit être un nombre entier, pas {value!r}") from None
    if number <= 0:
        raise ConfigError(f"{name} doit être positif, pas {number}")
    return number


def _boolean(value: str, name: str) -> bool:
    if value.lower() in _TRUE:
        return True
    if value.lower() in _FALSE:
        return False
    raise ConfigError(f"{name} doit valoir 1 ou 0, pas {value!r}")


def _origins(value: str) -> tuple[str, ...]:
    # « http://localhost:3000, https://coach.vercel.app/ » : séparées par des virgules, sans « / » final
    return tuple(origin.strip().rstrip("/") for origin in value.split(",") if origin.strip())


@lru_cache
def get_settings() -> Settings:
    """Configuration de l'application, lue une seule fois."""
    return Settings.from_env()
