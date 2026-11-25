"""POST /videos (envoi), GET /videos (liste filtrée par rôle), GET /videos/{id} (détail du résultat)
et POST /videos/{id}/comments (commentaire du kiné).

Tâches M4.6, M4.8, M4.9, M4.10 et M4.11. Règle de M4.11 : un patient n'envoie une vidéo que pour un exercice
de son programme (le kiné prescrit d'abord, le patient se filme ensuite).

Le navigateur envoie la vidéo directement ici (multipart : champs « file » et « exercise »), jamais via Next.js.
La vidéo va dans le stockage (STORAGE_BACKEND) ; la base ne garde que sa clé (contrat C3).
Après la réponse, l'analyse tourne en tâche de fond : le statut passe de pending à processing, puis done ou failed.
"""

import io
import uuid
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, Request, UploadFile

from app.auth import KineUser, PatientOrKineUser, PatientUser
from app.errors import ERROR_RESPONSES, ApiException
from app.models import UsageEventType
from app.repository import RepositoryDep
from app.services import video_check
from app.services.analysis import AnalysisRunner
from app.services.catalog import Catalogs
from app.services.storage import VideoStorage
from coach_contracts.api import ApiError, CommentIn, CommentOut, VideoDetail, VideoOut
from coach_contracts.conventions import ACCEPTED_VIDEO_EXTENSIONS, MAX_VIDEO_MB, MAX_VIDEO_SECONDS, Exercise, Role

router = APIRouter(prefix="/videos", tags=["vidéos"])


def get_storage(request: Request) -> VideoStorage:
    return request.app.state.storage


StorageDep = Annotated[VideoStorage, Depends(get_storage)]


def get_analysis(request: Request) -> AnalysisRunner:
    return request.app.state.analysis


AnalysisDep = Annotated[AnalysisRunner, Depends(get_analysis)]


def get_catalogs(request: Request) -> Catalogs:
    return request.app.state.catalogs


CatalogsDep = Annotated[Catalogs, Depends(get_catalogs)]

_UPLOAD_ERRORS = {
    **ERROR_RESPONSES,
    409: {"model": ApiError, "description": "Exercice absent du programme du patient (EXERCISE_NOT_IN_PROGRAM)"},
    413: {"model": ApiError, "description": f"Vidéo de plus de {MAX_VIDEO_MB} Mo (VIDEO_TOO_LARGE)"},
    415: {"model": ApiError, "description": "Ni MP4 ni MOV, ou fichier illisible (UNSUPPORTED_FORMAT)"},
    422: {"model": ApiError, "description": f"Plus de {MAX_VIDEO_SECONDS} s (VIDEO_TOO_LONG) ou champ invalide"},
}


@router.post("", response_model=VideoOut, status_code=201, responses=_UPLOAD_ERRORS)
def upload_video(
    file: Annotated[UploadFile, File(description="Vidéo MP4 ou MOV, 60 s et 50 Mo au plus")],
    exercise: Annotated[Exercise, Form(description="Exercice filmé")],
    patient: PatientUser,
    repo: RepositoryDep,
    storage: StorageDep,
    analysis: AnalysisDep,
    background: BackgroundTasks,
) -> VideoOut:
    """Envoi d'une vidéo par le patient connecté (réponse : statut « pending »).

    L'exercice doit figurer dans son programme (GET /me/program), sinon 409 EXERCISE_NOT_IN_PROGRAM.
    L'analyse démarre juste après la réponse ; suivre son statut avec GET /videos.
    """
    if exercise not in repo.program_exercises(patient.id):
        raise ApiException(
            409,
            "EXERCISE_NOT_IN_PROGRAM",
            "Cet exercice ne fait pas partie de votre programme : demandez-le à votre kinésithérapeute.",
        )

    extension = video_check.video_extension(file.filename)
    if extension is None:
        accepted = ", ".join(ACCEPTED_VIDEO_EXTENSIONS)
        raise ApiException(415, "UNSUPPORTED_FORMAT", f"Format non accepté : vidéos {accepted} uniquement")

    data = video_check.read_at_most(file.file, video_check.MAX_BYTES)
    if data is None:
        raise ApiException(413, "VIDEO_TOO_LARGE", f"Vidéo trop lourde : {MAX_VIDEO_MB} Mo au maximum")

    duration_s = video_check.mp4_duration_s(data)
    if duration_s is None:
        raise ApiException(415, "UNSUPPORTED_FORMAT", "Fichier vidéo illisible : envoyer une vidéo MP4 ou MOV")
    if video_check.is_too_long(duration_s):
        shown = f"{duration_s:.1f}".replace(".", ",")
        raise ApiException(422, "VIDEO_TOO_LONG", f"Vidéo de {shown} s : {MAX_VIDEO_SECONDS} s au maximum")

    video_id = uuid.uuid4()
    key = f"{patient.id}/{video_id}{extension}"
    storage.save(key, io.BytesIO(data), video_check.CONTENT_TYPES[extension])
    try:
        video = repo.add_video(
            video_id=video_id, patient_id=patient.id, exercise=exercise, storage_key=key, duration_s=duration_s
        )
        repo.add_event(UsageEventType.VIDEO_UPLOADED, user_id=patient.id, kine_id=repo.kine_of(patient.id))
        repo.commit()
    except Exception:
        repo.rollback()
        storage.delete(key)  # pas de fichier orphelin dans le stockage si la base refuse
        raise
    background.add_task(analysis.run, video.id)
    return VideoOut.model_validate(video, from_attributes=True)


@router.get("", response_model=list[VideoOut], responses=ERROR_RESPONSES)
def list_videos(user: PatientOrKineUser, repo: RepositoryDep) -> list[VideoOut]:
    """Patient : ses vidéos. Kiné : celles de ses patients. Admin : refusé (aucune vidéo). Plus récentes d'abord."""
    videos = repo.videos_of_patient(user.id) if user.role == Role.PATIENT else repo.videos_of_kine(user.id)
    return [VideoOut.model_validate(video, from_attributes=True) for video in videos]


@router.get(
    "/{video_id}",
    response_model=VideoDetail,
    responses={
        **ERROR_RESPONSES,
        404: {"model": ApiError, "description": "Vidéo inexistante ou d'un autre patient (NOT_FOUND)"},
    },
)
def get_video(video_id: uuid.UUID, user: PatientOrKineUser, repo: RepositoryDep, catalogs: CatalogsDep) -> VideoDetail:
    """Détail d'une vidéo : résultat de l'IA (C4), messages de correction (C5) et commentaires du kiné.

    Patient : ses vidéos ; kiné : celles de ses patients ; admin : refusé. La vidéo d'un autre patient
    répond 404, comme une vidéo inexistante : son existence n'est pas révélée.
    Tant que l'analyse n'est pas terminée (pending, processing), analysis est null.
    """
    video = repo.video_visible_to(user, video_id)
    if video is None:
        raise ApiException(404, "NOT_FOUND", "Vidéo introuvable")
    result = video.analysis.result if video.analysis else None
    return VideoDetail(
        **VideoOut.model_validate(video, from_attributes=True).model_dump(),
        analysis=result,
        feedback=catalogs.feedback(result) if result else [],
        annotated_video_url=None,  # la vidéo annotée n'est pas encore servie par l'API
        comments=[CommentOut.model_validate(comment, from_attributes=True) for comment in video.comments],
    )


@router.post(
    "/{video_id}/comments",
    response_model=CommentOut,
    status_code=201,
    responses={
        **ERROR_RESPONSES,
        404: {"model": ApiError, "description": "Vidéo inexistante ou d'un patient d'un autre kiné (NOT_FOUND)"},
    },
)
def add_comment(video_id: uuid.UUID, body: CommentIn, kine: KineUser, repo: RepositoryDep) -> CommentOut:
    """Commentaire du kiné sur la vidéo d'un de ses patients (1 à 2 000 caractères).

    Le patient le lit dans GET /videos/{id} (champ comments).
    """
    if repo.video_visible_to(kine, video_id) is None:
        raise ApiException(404, "NOT_FOUND", "Vidéo introuvable")
    text = body.text.strip()
    if not text:
        raise ApiException(422, "VALIDATION_ERROR", "Le commentaire est vide")
    comment = repo.add_comment(video_id=video_id, kine_id=kine.id, text=text)
    repo.commit()
    return CommentOut.model_validate(comment, from_attributes=True)
