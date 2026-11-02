"""C4 — Entrée et sortie du module d'analyse IA.

Entrée : analyze(video_path, exercise) -> AnalysisResult (voir le protocole `Analyzer`).
Les échecs prévisibles (pas de personne, vidéo trop longue…) ne lèvent pas d'exception :
ils renvoient un AnalysisResult au statut "failed" avec un `failure`.
"""

from enum import StrEnum
from typing import Literal, Protocol

from pydantic import BaseModel, Field, model_validator

from .conventions import CODE_PATTERN, SCHEMA_VERSION, Exercise, RepLabel, Status


class FailureCode(StrEnum):
    NO_PERSON_DETECTED = "NO_PERSON_DETECTED"
    LOW_VISIBILITY = "LOW_VISIBILITY"
    VIDEO_TOO_LONG = "VIDEO_TOO_LONG"
    UNSUPPORTED_FORMAT = "UNSUPPORTED_FORMAT"
    INTERNAL_ERROR = "INTERNAL_ERROR"


class AnalysisFailure(BaseModel):
    code: FailureCode
    detail: str


class Repetition(BaseModel):
    index: int = Field(ge=1)
    start_s: float = Field(ge=0)
    end_s: float = Field(gt=0)
    label: RepLabel
    errors: list[str] = Field(default_factory=list, description="Codes du catalogue C5 de l'exercice")
    key_angle_deg: float | None = Field(default=None, ge=0, le=180, description="Angle principal à l'instant clé")

    @model_validator(mode="after")
    def check(self):
        if self.end_s <= self.start_s:
            raise ValueError("end_s doit être supérieur à start_s")
        if self.label == RepLabel.INCORRECT and not self.errors:
            raise ValueError("une répétition incorrecte doit avoir au moins un code d'erreur")
        if self.label == RepLabel.CORRECT and self.errors:
            raise ValueError("une répétition correcte n'a pas de code d'erreur")
        for code in self.errors:
            if not _matches(code):
                raise ValueError(f"code d'erreur mal formé : {code!r}")
        return self


class AnalysisResult(BaseModel):
    schema_version: Literal["1.0"] = SCHEMA_VERSION
    exercise: Exercise
    status: Literal[Status.DONE, Status.FAILED]
    model_version: str | None = Field(default=None, description="<modèle MLflow>@<version>, ex. squat-classifier@3")
    fps: float = Field(gt=0)
    duration_s: float = Field(ge=0)
    repetitions: int = Field(ge=0)
    correct: int = Field(ge=0)
    reps: list[Repetition] = Field(default_factory=list)
    annotated_video: str | None = Field(default=None, description="Chemin relatif au stockage vidéo")
    failure: AnalysisFailure | None = None

    @model_validator(mode="after")
    def check(self):
        if self.status == Status.DONE:
            if self.failure is not None:
                raise ValueError("un résultat 'done' n'a pas de failure")
            if self.repetitions != len(self.reps):
                raise ValueError("repetitions doit valoir len(reps)")
            if self.correct != sum(r.label == RepLabel.CORRECT for r in self.reps):
                raise ValueError("correct doit compter les répétitions correctes")
        else:
            if self.failure is None:
                raise ValueError("un résultat 'failed' doit contenir failure")
            if self.reps or self.repetitions or self.correct:
                raise ValueError("un résultat 'failed' ne contient aucune répétition")
        return self


class Analyzer(Protocol):
    """Signature que doit respecter ai.core.analyze.analyze (et son stub)."""

    def __call__(self, video_path: str, exercise: Exercise) -> AnalysisResult: ...


def _matches(code: str) -> bool:
    import re

    return re.match(CODE_PATTERN, code) is not None
