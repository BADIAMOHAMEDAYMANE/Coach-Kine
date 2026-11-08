"""Vérifie la base et le stockage configurés, par exemple après avoir saisi les accès Supabase.

Depuis backend/ : python -m app.check_connections
Lit le .env du dépôt s'il existe (sans écraser les variables déjà définies), ouvre une connexion à la base,
puis dépose, relit et supprime un petit fichier de test dans le stockage.
"""

import io
import sys
import uuid

from dotenv import load_dotenv
from sqlalchemy import text

from app.config import Settings
from app.db import create_db_engine
from app.services.storage import get_storage


def main() -> int:
    load_dotenv()
    try:
        settings = Settings.from_env()
    except Exception as exc:
        print(f"Configuration KO : {exc}")
        return 1

    ok = True
    try:
        engine = create_db_engine(settings.database_url)
        with engine.connect() as connection:
            connection.execute(text("select 1")).scalar_one()
            version = ".".join(str(part) for part in connection.dialect.server_version_info or ())
        engine.dispose()
        print(f"Base OK : {engine.dialect.name} {version} ({engine.url.host or 'fichier local'})")
    except Exception as exc:
        print(f"Base KO : {exc}")
        ok = False

    key = f"healthcheck/{uuid.uuid4()}.mp4"
    try:
        storage = get_storage(settings)
        storage.save(key, io.BytesIO(b"healthcheck"), "video/mp4")
        with storage.open(key) as stored:
            assert stored.read() == b"healthcheck", "contenu relu différent du contenu envoyé"
        storage.delete(key)
        if settings.storage_backend == "supabase":
            where = f"bucket « {settings.supabase_bucket} »"
        else:
            where = settings.storage_dir
        print(f"Stockage OK ({settings.storage_backend}, {where})")
    except Exception as exc:
        print(f"Stockage KO ({settings.storage_backend}) : {exc}")
        ok = False

    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
