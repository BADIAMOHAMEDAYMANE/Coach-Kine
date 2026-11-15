"""GET et POST /kine/patients : patients rattachés au kiné connecté (tâche M4.5)."""

from fastapi import APIRouter

from app.auth import UNUSABLE_PASSWORD, KineUser
from app.errors import ERROR_RESPONSES, ApiException
from app.models import UsageEventType
from app.repository import RepositoryDep
from coach_contracts.api import ApiError, PatientCreate, UserOut
from coach_contracts.conventions import Role

router = APIRouter(prefix="/kine", tags=["kiné"])


@router.get("/patients", response_model=list[UserOut], responses=ERROR_RESPONSES)
def list_patients(kine: KineUser, repo: RepositoryDep) -> list[UserOut]:
    """Patients rattachés au kiné connecté, par ordre alphabétique."""
    return [UserOut.model_validate(patient, from_attributes=True) for patient in repo.patients_of(kine.id)]


@router.post(
    "/patients",
    response_model=UserOut,
    status_code=201,
    responses={**ERROR_RESPONSES, 409: {"model": ApiError, "description": "Rattachement impossible (CONFLICT)"}},
)
def add_patient(body: PatientCreate, kine: KineUser, repo: RepositoryDep) -> UserOut:
    """Rattache un patient au kiné connecté, par e-mail ; crée le compte patient s'il n'existe pas.

    Un compte créé ici n'a pas encore de mot de passe : le patient ne peut pas se connecter tant que
    le contrat C2 ne prévoit pas comment il le choisit (point ouvert avec M5).
    """
    patient = repo.get_user_by_email(body.email)
    if patient is None:
        patient = repo.add_user(
            email=body.email, full_name=body.full_name, role=Role.PATIENT, password_hash=UNUSABLE_PASSWORD
        )
    else:
        current_kine = repo.kine_of(patient.id) if patient.role == Role.PATIENT else None
        if current_kine == kine.id:
            raise ApiException(409, "CONFLICT", "Ce patient vous est déjà rattaché")
        if patient.role != Role.PATIENT or current_kine is not None:
            raise ApiException(409, "CONFLICT", "Cet e-mail appartient à un compte qui ne peut pas vous être rattaché")

    repo.link_patient(patient.id, kine.id)
    repo.add_event(UsageEventType.PATIENT_LINKED, user_id=kine.id, kine_id=kine.id)
    repo.commit()
    return UserOut.model_validate(patient, from_attributes=True)
