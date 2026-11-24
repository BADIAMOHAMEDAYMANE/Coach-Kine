"""Programmes d'exercices prescrits par le kiné (tâche M4.11).

- PUT /kine/patients/{id}/program : le kiné écrit ou remplace le programme d'un de ses patients (C2) ;
- GET /kine/patients/{id}/program : le kiné relit ce programme avant de le modifier
  (route ajoutée par le backend, à inscrire dans le contrat C2 avec M5) ;
- GET /me/program : le patient lit son programme (C2).

Le corps du PUT est la liste des lignes du programme (ProgramItem, C2) : patient_id et updated_at
sont remplis par le serveur. Un patient ne peut envoyer de vidéo que pour un exercice de son programme
(règle appliquée par POST /videos).
"""

import uuid

from fastapi import APIRouter

from app.auth import KineUser, PatientUser
from app.errors import ERROR_RESPONSES, ApiException
from app.repository import Repository, RepositoryDep
from coach_contracts.api import ApiError, Program, ProgramItem

router = APIRouter(tags=["programmes"])

_NOT_FOUND = {404: {"model": ApiError, "description": "Patient introuvable ou sans programme (NOT_FOUND)"}}


def _program(repo: Repository, patient_id: uuid.UUID, missing: str) -> Program:
    program = repo.get_program(patient_id)
    if program is None:
        raise ApiException(404, "NOT_FOUND", missing)
    return Program.model_validate(program, from_attributes=True)


def _my_patient(repo: Repository, kine_id: uuid.UUID, patient_id: uuid.UUID) -> None:
    # Le patient d'un autre kiné répond comme un patient inexistant : son existence n'est pas révélée
    if repo.patient_of(kine_id, patient_id) is None:
        raise ApiException(404, "NOT_FOUND", "Patient introuvable parmi vos patients")


@router.get("/me/program", response_model=Program, responses={**ERROR_RESPONSES, **_NOT_FOUND})
def my_program(patient: PatientUser, repo: RepositoryDep) -> Program:
    """Programme du patient connecté ; 404 si son kiné ne lui en a pas encore prescrit."""
    return _program(repo, patient.id, "Aucun programme : votre kinésithérapeute ne vous en a pas encore prescrit")


@router.get("/kine/patients/{patient_id}/program", response_model=Program, responses={**ERROR_RESPONSES, **_NOT_FOUND})
def patient_program(patient_id: uuid.UUID, kine: KineUser, repo: RepositoryDep) -> Program:
    """Programme d'un de vos patients (pour le relire avant de le modifier)."""
    _my_patient(repo, kine.id, patient_id)
    return _program(repo, patient_id, "Aucun programme pour ce patient")


@router.put("/kine/patients/{patient_id}/program", response_model=Program, responses={**ERROR_RESPONSES, **_NOT_FOUND})
def set_patient_program(
    patient_id: uuid.UUID, items: list[ProgramItem], kine: KineUser, repo: RepositoryDep
) -> Program:
    """Écrit ou remplace en entier le programme d'un de vos patients.

    Corps : la liste des exercices, ex. `[{"exercise": "squat", "sets": 3, "reps": 10, "frequency_per_week": 3,
    "instructions": "Dos droit"}]`. Une liste vide retire tous les exercices.
    """
    _my_patient(repo, kine.id, patient_id)
    repo.set_program(patient_id, items)
    repo.commit()
    return _program(repo, patient_id, "Aucun programme pour ce patient")
