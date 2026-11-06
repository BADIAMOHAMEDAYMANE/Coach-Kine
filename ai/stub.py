"""Stub du contrat C4 (propriétaire : M3) — utilisé par le backend jusqu'au Sprint 3.

Même signature que ai.core.analyze.analyze (protocole Analyzer), mais aucun calcul : la vidéo
n'est pas lue et le résultat ne dépend que de l'exercice demandé. Il renvoie l'exemple officiel
d'analyse réussie de cet exercice (contracts/examples/), pour que le backend et l'interface
affichent un vrai résultat pour le squat comme pour le bras.

L'exemple d'échec (analysis_result_failed.json) reste disponible pour les tests et le mode mock.
"""

import json
from pathlib import Path

from coach_contracts.analysis import AnalysisResult
from coach_contracts.conventions import Exercise

_EXAMPLES = Path(__file__).resolve().parents[1] / "contracts" / "examples"

# Exemple officiel d'analyse réussie, un par exercice
_DONE_EXAMPLES = {
    Exercise.SQUAT: "analysis_result_done.json",
    Exercise.ARM_ABDUCTION: "analysis_result_done_arm_abduction.json",
}


def analyze(video_path: str, exercise: Exercise) -> AnalysisResult:
    """Renvoie l'exemple officiel d'analyse réussie de l'exercice demandé (contrat C4)."""
    exercise = Exercise(exercise)
    data = json.loads((_EXAMPLES / _DONE_EXAMPLES[exercise]).read_text(encoding="utf-8"))
    return AnalysisResult.model_validate(data)
