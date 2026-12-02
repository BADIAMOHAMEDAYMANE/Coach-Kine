"""Stockage des vidéos derrière une interface unique (save, open, local_path, delete).

- STORAGE_BACKEND=local : dossier STORAGE_DIR (Docker Compose en local ; sur la VM Azure, volume « videos » monté
  sur /storage, qui survit aux mises à jour, M4.13) ;
- STORAGE_BACKEND=supabase : bucket privé de Supabase Storage (ancien plan 0006, gardé en secours).

Les vidéos ne sont jamais en base : seule leur clé dans le stockage y figure (contrat C3).
"""

import io
import os
import re
import shutil
import tempfile
import uuid
from collections.abc import Iterator
from contextlib import AbstractContextManager, contextmanager
from pathlib import Path, PurePath
from typing import BinaryIO, Protocol

import httpx

from app.config import Settings

# Segments séparés par « / », commençant par une lettre ou un chiffre : exclut « .. », les chemins absolus
# et les antislashs, donc toute sortie du dossier de stockage.
_KEY_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*(/[A-Za-z0-9][A-Za-z0-9._-]*)*")


class StorageError(RuntimeError):
    """Le service de stockage a refusé l'opération."""


def check_key(key: str) -> str:
    """Vérifie une clé de stockage (ex. « <patient_id>/<video_id>.mp4 »)."""
    if not _KEY_PATTERN.fullmatch(key):
        raise ValueError(f"clé de stockage invalide : {key!r}")
    return key


class VideoStorage(Protocol):
    def save(self, key: str, data: BinaryIO, content_type: str) -> None:
        """Enregistre le fichier sous cette clé (remplace un fichier existant)."""

    def open(self, key: str) -> BinaryIO:
        """Ouvre le fichier en lecture ; FileNotFoundError s'il n'existe pas. À fermer par l'appelant."""

    def local_path(self, key: str) -> AbstractContextManager[Path]:
        """Chemin d'un fichier lisible sur le disque, le temps du bloc « with » (l'IA lit un chemin, contrat C4).

        FileNotFoundError si la vidéo n'existe pas.
        """

    def delete(self, key: str) -> None:
        """Supprime le fichier ; aucune erreur s'il n'existe pas."""


class LocalStorage:
    """Dossier local (STORAGE_DIR)."""

    def __init__(self, root: str | Path) -> None:
        self.root = Path(root)

    def _path(self, key: str) -> Path:
        return self.root / check_key(key)

    def save(self, key: str, data: BinaryIO, content_type: str) -> None:
        # Fichier temporaire du même dossier, puis renommage (atomique sur un même disque) : une écriture interrompue
        # (VM Spot arrêtée, disque plein) ne laisse jamais de vidéo tronquée sous la clé. Le nom temporaire commence
        # par « . », refusé par check_key : il ne peut ni écraser ni être lu comme une vidéo.
        path = self._path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        partial = path.with_name(f".{path.name}.{uuid.uuid4().hex}.part")
        try:
            with partial.open("wb") as target:
                shutil.copyfileobj(data, target)
            os.replace(partial, path)
        finally:
            partial.unlink(missing_ok=True)

    def open(self, key: str) -> BinaryIO:
        return self._path(key).open("rb")

    @contextmanager
    def local_path(self, key: str) -> Iterator[Path]:
        # Le fichier est déjà sur le disque : aucune copie
        path = self._path(key)
        if not path.is_file():
            raise FileNotFoundError(key)
        yield path

    def delete(self, key: str) -> None:
        self._path(key).unlink(missing_ok=True)


class SupabaseStorage:
    """Bucket Supabase Storage, par son API REST en HTTPS (port 443, autorisé depuis le Space Hugging Face).

    La clé de service donne un accès complet au bucket privé : elle ne quitte jamais le backend.
    """

    def __init__(self, url: str, service_key: str, bucket: str, transport: httpx.BaseTransport | None = None) -> None:
        self.bucket = bucket
        self._client = httpx.Client(
            base_url=f"{url.rstrip('/')}/storage/v1/object",
            headers={"apikey": service_key, "Authorization": f"Bearer {service_key}"},
            # Vidéos jusqu'à 50 Mo : délai large pour l'envoi et la lecture.
            timeout=httpx.Timeout(120.0, connect=10.0),
            transport=transport,
        )

    def save(self, key: str, data: BinaryIO, content_type: str) -> None:
        response = self._client.post(
            f"/{self.bucket}/{check_key(key)}",
            content=data.read(),
            headers={"Content-Type": content_type, "x-upsert": "true"},
        )
        _raise_for_status(response, key)

    def open(self, key: str) -> BinaryIO:
        response = self._client.get(f"/{self.bucket}/{check_key(key)}")
        if _is_not_found(response):
            raise FileNotFoundError(key)
        _raise_for_status(response, key)
        return io.BytesIO(response.content)

    @contextmanager
    def local_path(self, key: str) -> Iterator[Path]:
        # Copie temporaire, supprimée à la sortie du bloc « with »
        with tempfile.TemporaryDirectory(prefix="coach-video-") as folder:
            path = Path(folder) / f"video{PurePath(key).suffix}"
            with self.open(key) as source, path.open("wb") as target:
                shutil.copyfileobj(source, target)
            yield path

    def delete(self, key: str) -> None:
        response = self._client.request("DELETE", f"/{self.bucket}", json={"prefixes": [check_key(key)]})
        _raise_for_status(response, key)

    def close(self) -> None:
        self._client.close()


def _is_not_found(response: httpx.Response) -> bool:
    # Selon sa version, Supabase Storage répond 404, ou 400 avec « statusCode": "404" » dans le corps.
    if response.status_code == 404:
        return True
    if response.status_code != 400:
        return False
    try:
        body = response.json()
    except ValueError:
        return False
    return isinstance(body, dict) and str(body.get("statusCode")) == "404"


def _raise_for_status(response: httpx.Response, key: str) -> None:
    if not response.is_success:
        raise StorageError(f"Supabase Storage : HTTP {response.status_code} pour {key!r} : {response.text[:200]}")


def get_storage(settings: Settings) -> VideoStorage:
    """Stockage choisi par STORAGE_BACKEND."""
    if settings.storage_backend == "supabase":
        return SupabaseStorage(settings.supabase_url, settings.supabase_service_key, settings.supabase_bucket)
    return LocalStorage(settings.storage_dir)
