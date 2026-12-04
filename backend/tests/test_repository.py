"""M4.8 : l'accès à la base est regroupé dans une couche unique (app/repository.py)."""

import ast
from pathlib import Path

import pytest

APP = Path(__file__).resolve().parents[1] / "app"
# Fichiers qui préparent la base sans l'interroger : connexion, schéma, démarrage, script de vérification
SETUP_FILES = {"db.py", "models.py", "main.py", "check_connections.py", "repository.py"}
CODE_FILES = sorted(p for p in APP.rglob("*.py") if p.name not in SETUP_FILES)


def imported_modules(path: Path) -> set[str]:
    modules = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            modules.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            modules.add(node.module)
    return modules


@pytest.mark.parametrize("path", CODE_FILES, ids=lambda p: str(p.relative_to(APP)))
def test_no_sql_outside_the_repository(path):
    # Routes, authentification, chargement de démo… passent par Repository : aucune requête SQLAlchemy directe
    assert not any(module.startswith("sqlalchemy") for module in imported_modules(path))


def test_routes_are_checked():
    assert {"routers/admin.py", "routers/auth.py", "routers/kine.py", "routers/videos.py", "auth.py", "seed.py"} <= {
        p.relative_to(APP).as_posix() for p in CODE_FILES
    }
