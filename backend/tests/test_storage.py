import io
import json

import httpx
import pytest
from app.config import Settings
from app.services.storage import LocalStorage, StorageError, SupabaseStorage, check_key, get_storage

KEY = "patient-1/video-1.mp4"


@pytest.mark.parametrize("key", ["", "../x.mp4", "a/../b.mp4", "/abs.mp4", "a\\b.mp4", "a//b.mp4", ".hidden"])
def test_invalid_keys_are_rejected(key):
    with pytest.raises(ValueError):
        check_key(key)


# --- Stockage local -------------------------------------------------------------------------------


def test_local_round_trip(tmp_path):
    storage = LocalStorage(tmp_path)
    storage.save(KEY, io.BytesIO(b"video"), "video/mp4")
    with storage.open(KEY) as stored:
        assert stored.read() == b"video"
    storage.delete(KEY)
    storage.delete(KEY)  # sans erreur si déjà supprimée
    with pytest.raises(FileNotFoundError):
        storage.open(KEY)


def test_local_rejects_path_traversal(tmp_path):
    with pytest.raises(ValueError):
        LocalStorage(tmp_path / "root").save("../outside.mp4", io.BytesIO(b"x"), "video/mp4")


class BrokenStream(io.RawIOBase):
    """Flux coupé après quelques octets, comme une écriture interrompue (VM arrêtée, disque plein)."""

    def __init__(self) -> None:
        self.started = False

    def readable(self) -> bool:
        return True

    def readinto(self, buffer) -> int:
        if self.started:
            raise OSError("écriture interrompue")
        self.started = True
        buffer[:5] = b"debut"
        return 5


def test_interrupted_save_leaves_no_partial_video(tmp_path):
    storage, broken = LocalStorage(tmp_path), BrokenStream()
    with pytest.raises(OSError):
        storage.save(KEY, broken, "video/mp4")
    with pytest.raises(FileNotFoundError):
        storage.open(KEY)  # pas de vidéo tronquée sous la clé
    assert list((tmp_path / "patient-1").iterdir()) == []  # ni fichier temporaire


def test_interrupted_overwrite_keeps_the_previous_video(tmp_path):
    storage = LocalStorage(tmp_path)
    storage.save(KEY, io.BytesIO(b"premiere"), "video/mp4")
    broken = BrokenStream()
    with pytest.raises(OSError):
        storage.save(KEY, broken, "video/mp4")
    with storage.open(KEY) as stored:
        assert stored.read() == b"premiere"
    assert [path.name for path in (tmp_path / "patient-1").iterdir()] == ["video-1.mp4"]


# --- Supabase Storage (réseau simulé) -------------------------------------------------------------


def make_supabase(handler):
    requests = []

    def record(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return handler(request)

    storage = SupabaseStorage("https://x.supabase.co/", "service-key", "videos", transport=httpx.MockTransport(record))
    return storage, requests


def test_supabase_save_uploads_to_private_bucket():
    storage, requests = make_supabase(lambda r: httpx.Response(200, json={"Key": f"videos/{KEY}"}))
    storage.save(KEY, io.BytesIO(b"video"), "video/mp4")

    (request,) = requests
    assert request.method == "POST"
    assert str(request.url) == f"https://x.supabase.co/storage/v1/object/videos/{KEY}"
    assert request.headers["apikey"] == "service-key"
    assert request.headers["authorization"] == "Bearer service-key"
    assert request.headers["content-type"] == "video/mp4"
    assert request.headers["x-upsert"] == "true"
    assert request.content == b"video"


def test_supabase_open_downloads_content():
    storage, requests = make_supabase(lambda r: httpx.Response(200, content=b"video"))
    with storage.open(KEY) as stored:
        assert stored.read() == b"video"
    assert requests[0].method == "GET"
    assert requests[0].url.path == f"/storage/v1/object/videos/{KEY}"


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(404, json={"message": "Object not found"}),
        httpx.Response(400, json={"statusCode": "404", "error": "not_found", "message": "Object not found"}),
    ],
)
def test_supabase_open_missing_file(response):
    storage, _ = make_supabase(lambda r: response)
    with pytest.raises(FileNotFoundError):
        storage.open(KEY)


def test_supabase_delete_sends_prefixes():
    storage, requests = make_supabase(lambda r: httpx.Response(200, json=[]))
    storage.delete(KEY)
    (request,) = requests
    assert request.method == "DELETE"
    assert request.url.path == "/storage/v1/object/videos"
    assert json.loads(request.content) == {"prefixes": [KEY]}


def test_supabase_errors_are_reported():
    storage, _ = make_supabase(lambda r: httpx.Response(403, json={"message": "invalid signature"}))
    with pytest.raises(StorageError, match="403"):
        storage.save(KEY, io.BytesIO(b"video"), "video/mp4")


# --- Choix du stockage ----------------------------------------------------------------------------


def test_get_storage_follows_storage_backend(tmp_path):
    local = get_storage(Settings(database_url="sqlite://", storage_dir=str(tmp_path)))
    assert isinstance(local, LocalStorage)

    supabase = get_storage(
        Settings(
            database_url="sqlite://",
            storage_backend="supabase",
            supabase_url="https://x.supabase.co",
            supabase_service_key="service-key",
        )
    )
    assert isinstance(supabase, SupabaseStorage)
    supabase.close()


# --- Chemin lisible par l'IA (M4.9) ---------------------------------------------------------------


def test_local_path_is_the_stored_file_itself(tmp_path):
    storage = LocalStorage(tmp_path)
    storage.save(KEY, io.BytesIO(b"video"), "video/mp4")
    with storage.local_path(KEY) as path:
        assert path == tmp_path / KEY
        assert path.read_bytes() == b"video"
    assert (tmp_path / KEY).exists()  # rien n'est supprimé
    with pytest.raises(FileNotFoundError), storage.local_path("absent/video.mp4"):
        pass


def test_supabase_local_path_is_a_temporary_copy():
    storage, _ = make_supabase(lambda r: httpx.Response(200, content=b"video"))
    with storage.local_path(KEY) as path:
        assert path.suffix == ".mp4"
        assert path.read_bytes() == b"video"
    assert not path.exists()  # copie supprimée à la sortie du bloc
