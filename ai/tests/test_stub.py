"""Tests du stub C4 (ai/stub.py) : même signature et même format que le vrai analyze()."""

import pytest

from ai.stub import analyze
from coach_contracts.analysis import AnalysisResult
from coach_contracts.conventions import Exercise, RepLabel, Status


@pytest.mark.parametrize("exercise", list(Exercise))
def test_stub_returns_a_done_result_for_the_requested_exercise(exercise):
    result = analyze("video_absente.mp4", exercise)
    assert isinstance(result, AnalysisResult)
    assert result.exercise == exercise
    assert result.status == Status.DONE
    assert result.failure is None
    assert result.repetitions == len(result.reps)
    assert result.repetitions > 0


@pytest.mark.parametrize("exercise", list(Exercise))
def test_stub_shows_correct_and_incorrect_repetitions(exercise):
    # L'interface doit pouvoir afficher les deux cas pour chaque exercice
    labels = {rep.label for rep in analyze("video_absente.mp4", exercise).reps}
    assert labels == {RepLabel.CORRECT, RepLabel.INCORRECT}
