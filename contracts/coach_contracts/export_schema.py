"""Exporte les contrats en un schéma JSON unique, source des types TypeScript du frontend.

    python -m coach_contracts.export_schema          # écrit contracts/schemas/coach_contracts.schema.json
    python -m coach_contracts.export_schema --check  # échoue si le fichier n'est pas à jour (CI)

Le frontend génère ensuite ses types avec `npm run gen:types` (json-schema-to-typescript).
"""

import json
import sys
from pathlib import Path

from pydantic.json_schema import models_json_schema

from .analysis import AnalysisFailure, AnalysisResult, Repetition
from .api import (
    ApiError,
    CommentIn,
    CommentOut,
    Feedback,
    LoginRequest,
    PatientCreate,
    Program,
    ProgramItem,
    TokenResponse,
    UsageStats,
    UserOut,
    VideoDetail,
    VideoOut,
)
from .catalog import CatalogEntry
from .seed import SeedData
from .webhook import AnalysisCompleted, WeeklyUsageReport

MODELS = [
    AnalysisResult,
    Repetition,
    AnalysisFailure,
    ApiError,
    LoginRequest,
    TokenResponse,
    UserOut,
    PatientCreate,
    ProgramItem,
    Program,
    Feedback,
    CommentIn,
    CommentOut,
    VideoOut,
    VideoDetail,
    UsageStats,
    CatalogEntry,
    SeedData,
    AnalysisCompleted,
    WeeklyUsageReport,
]
OUTPUT = Path(__file__).resolve().parents[1] / "schemas" / "coach_contracts.schema.json"


def build() -> str:
    _, schema = models_json_schema([(m, "serialization") for m in MODELS], title="CoachContracts")
    return json.dumps(schema, indent=2, ensure_ascii=False, sort_keys=True) + "\n"


def main(argv: list[str]) -> int:
    content = build()
    if "--check" in argv:
        if not OUTPUT.exists() or OUTPUT.read_text(encoding="utf-8") != content:
            print(f"{OUTPUT} n'est pas à jour : lancer python -m coach_contracts.export_schema")
            return 1
        print("schéma à jour")
        return 0
    OUTPUT.parent.mkdir(exist_ok=True)
    OUTPUT.write_text(content, encoding="utf-8")
    print("écrit :", OUTPUT)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
