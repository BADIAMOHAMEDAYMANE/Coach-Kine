"""Stub du contrat C4 (propriétaire : M3) — utilisé par le backend jusqu'au Sprint 3.

Renvoie toujours l'exemple officiel du contrat, adapté à l'exercice demandé.
"""

import json
from pathlib import Path

from coach_contracts.analysis import AnalysisResult
from coach_contracts.conventions import Exercise

_EXAMPLES = Path(__file__).resolve().parents[1] / "contracts" / "examples"


def analyze(video_path: str, exercise: Exercise) -> AnalysisResult:
    if exercise == Exercise.SQUAT:
        data = json.loads((_EXAMPLES / "analysis_result_done.json").read_text(encoding="utf-8"))
    else:
        data = json.loads((_EXAMPLES / "analysis_result_failed.json").read_text(encoding="utf-8"))
    return AnalysisResult.model_validate(data)
