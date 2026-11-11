import io

import pytest
from app import check_connections


@pytest.fixture(autouse=True)
def isolated_env(monkeypatch, tmp_path):
    # Le .env du dépôt ne doit pas influencer les tests : base SQLite en mémoire, stockage local temporaire.
    monkeypatch.setattr(check_connections, "load_dotenv", lambda: None)
    for name in ("STORAGE_BACKEND", "SUPABASE_URL", "SUPABASE_SERVICE_KEY", "SUPABASE_BUCKET"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("DATABASE_URL", "sqlite://")
    monkeypatch.setenv("STORAGE_DIR", str(tmp_path / "storage"))


class CorruptingStorage:
    """Stockage qui relit un autre contenu que celui envoyé."""

    def __init__(self):
        self.deleted = []

    def save(self, key, data, content_type):
        pass

    def open(self, key):
        return io.BytesIO(b"autre contenu")

    def delete(self, key):
        self.deleted.append(key)


def test_all_checks_pass_with_sqlite_and_local_storage(capsys, tmp_path):
    assert check_connections.main() == 0
    out = capsys.readouterr().out
    assert "Base OK" in out
    assert "Stockage OK" in out
    assert not [p for p in (tmp_path / "storage").rglob("*") if p.is_file()], "fichier de test non supprimé"


def test_storage_fails_when_content_read_back_differs(monkeypatch, capsys):
    storage = CorruptingStorage()
    monkeypatch.setattr(check_connections, "get_storage", lambda settings: storage)

    assert check_connections.main() == 1
    out = capsys.readouterr().out
    assert "Stockage KO" in out
    assert "contenu relu différent du contenu envoyé" in out
    assert len(storage.deleted) == 1, "le fichier de test doit être supprimé même en cas d'échec"


def test_configuration_fails_without_database_url(monkeypatch, capsys):
    monkeypatch.delenv("DATABASE_URL")
    assert check_connections.main() == 1
    assert "Configuration KO" in capsys.readouterr().out
