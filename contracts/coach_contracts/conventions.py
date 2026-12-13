"""C1 — Conventions générales partagées par tous les blocs.

Règles qui ne sont pas des schémas mais que tout le monde applique :
- identifiants : UUID v4 ;
- dates : ISO 8601 avec fuseau, en UTC (ex. 2026-11-12T14:03:00Z) ;
- unités : degrés pour les angles, secondes pour les durées, mètres pour les distances 3D ;
- codes (erreurs, événements) : anglais, MAJUSCULES_AVEC_SOULIGNÉS ;
- identifiants de code en anglais, commentaires et documentation en français ;
- fichiers texte en UTF-8, CSV séparés par « ; ».
"""

from enum import StrEnum

SCHEMA_VERSION = "1.0"

FPS = 30
MAX_VIDEO_SECONDS = 60
MAX_VIDEO_MB = 50  # disque de 30 Go de la VM (décision 0010) ; contrôlé par le frontend et l'API (VIDEO_TOO_LARGE)
ACCEPTED_VIDEO_EXTENSIONS = (".mp4", ".mov")

CODE_PATTERN = r"^[A-Z][A-Z0-9_]*$"


class Role(StrEnum):
    PATIENT = "patient"
    KINE = "kine"
    ADMIN = "admin"


class Exercise(StrEnum):
    SQUAT = "squat"
    ARM_ABDUCTION = "arm_abduction"


class Status(StrEnum):
    """Statut d'une vidéo et de son analyse."""

    PENDING = "pending"
    PROCESSING = "processing"
    DONE = "done"
    FAILED = "failed"


class RepLabel(StrEnum):
    CORRECT = "correct"
    INCORRECT = "incorrect"
