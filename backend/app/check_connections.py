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
from app.services.storage import StorageError, get_storage

HEALTHCHECK_CONTENT = b"healthcheck"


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
        storage.save(key, io.BytesIO(HEALTHCHECK_CONTENT), "video/mp4")
        with storage.open(key) as stored:
            content = stored.read()
        # Suppression avant la comparaison : le fichier de test ne reste pas dans le stockage en cas d'échec.
        storage.delete(key)
        # Pas d'assert : il serait ignoré avec python -O (alerte SonarQube, tâche M4.23).
        if content != HEALTHCHECK_CONTENT:
            raise StorageError("contenu relu différent du contenu envoyé")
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
