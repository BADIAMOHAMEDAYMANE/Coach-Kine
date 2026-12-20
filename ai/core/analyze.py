"""Module d'analyse (propriétaire : M3) — point d'entrée unique de l'IA, contrat C4.

    analyze(video_path, exercise) -> AnalysisResult

Chaque exercice a son module dans ai/exercises/ : une fonction enregistrée avec @register(...) et la liste
REQUIRED_POINTS des points du corps qu'elle utilise (décision 0008). M2 (squat) et M3 (bras) n'ont donc jamais
à modifier le même fichier.

En attendant pose.py (M2.5), la variable d'environnement AI_POSE=fake remplace l'extraction de pose par un
squelette factice au format C8 (M3.5) : pour les tests de bout en bout et les démonstrations seulement.

Modèles (M3.12) : le modèle de chaque exercice publié avec l'alias production (C8) est chargé une fois par processus
depuis le serveur MLflow de MLFLOW_TRACKING_URI et passé au module de l'exercice ; model_version dit lequel a étiqueté
les répétitions. Sans serveur, sans modèle publié, ou si le modèle échoue sur une vidéo : les règles du module, avec
model_version vide. Une nouvelle publication est prise en compte au redémarrage du processus (le backend).

Vidéo annotée (M3.13) : après le comptage, overlay.render() (M2.14) écrit la vidéo annotée à côté de la vidéo
analysée, sous le nom <nom>_annotee.mp4, et annotated_video donne ce nom ; le backend la range dans son stockage
(M4.16). AI_ANNOTATED_VIDEO=0 la désactive (mesures de temps, évaluations). Un rendu qui échoue ne fait jamais échouer
l'analyse : annotated_video reste vide.

Temps d'analyse (Sprint 3) : la durée de chaque étape est écrite dans les journaux (niveau INFO). En ligne de commande,
python -m ai.core.analyze <vidéo> <exercice> affiche le résultat C4 et ces durées.
"""

import functools
import importlib
import logging
import os
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from ai import overlay
from ai.core import pose
from coach_contracts.analysis import AnalysisFailure, AnalysisResult, FailureCode, Repetition
from coach_contracts.conventions import ACCEPTED_VIDEO_EXTENSIONS, FPS, MAX_VIDEO_SECONDS, Exercise, RepLabel, Status
from coach_contracts.keypoints import INDEX, LANDMARKS, NUM_LANDMARKS, validate_keypoints
from coach_contracts.mlflow_conventions import PRODUCTION_ALIAS, REGISTERED_MODEL, model_version_string

logger = logging.getLogger(__name__)

# Module d'un exercice : fn(world, image, fps, model=None) -> répétitions, avec les tableaux bruts de pose.extract()
ExerciseFn = Callable[..., list[Repetition]]
_REGISTRY: dict[Exercise, ExerciseFn] = {}
EXERCISE_MODULES = {Exercise.SQUAT: "ai.exercises.squat", Exercise.ARM_ABDUCTION: "ai.exercises.arm_abduction"}

# Seuils de NO_PERSON_DETECTED et LOW_VISIBILITY (décision 0008), fixés a priori et jamais réglés sur nos vidéos
# de test. Pour comparaison, REHAB26 compte 1,2 % d'images sans personne et une visibilité moyenne de 0,91.
MAX_MISSING_RATIO = 0.5  # personne absente sur plus de la moitié des images : NO_PERSON_DETECTED
MIN_VISIBILITY = 0.5  # point visible à partir de 0,5, comme dans toolkit.clean
MIN_VISIBLE_RATIO = 0.5  # moins de la moitié des images avec tous les points utiles visibles : LOW_VISIBILITY

# Extraction de pose factice (M3.5), en attendant pose.py (M2.5) : seulement si AI_POSE=fake
POSE_ENV = "AI_POSE"
FAKE_REP_SECONDS = 3.0  # une répétition toutes les 3 s (médiane du bras dans REHAB26 : 3,03 s)
FAKE_ARM_DEG = (10.0, 160.0)  # angle bras / axe du tronc : bras le long du corps, puis presque vertical
FAKE_VISIBILITY = 0.9

# Modèles (M3.12) : serveur MLflow désigné par l'environnement (Compose, DagsHub), jamais écrit dans le code
TRACKING_ENV = "MLFLOW_TRACKING_URI"
# Délai par requête et nombre d'essais, réglables par l'environnement : 60 s, car DagsHub dépasse parfois 10 s (M3.11 :
# modèle du bras chargé en 17,5 s), et un seul nouvel essai, pour qu'un serveur injoignable passe vite aux règles
MLFLOW_HTTP_DEFAULTS = {"MLFLOW_HTTP_REQUEST_MAX_RETRIES": "1", "MLFLOW_HTTP_REQUEST_TIMEOUT": "60"}
# Après un échec de chargement, nouvel essai au plus tôt RETRY_AFTER_S plus tard : les vidéos suivantes ne l'attendent
# pas, et le backend ne reste pas aux règles jusqu'à son redémarrage
RETRY_AFTER_S = 300.0
# Vidéo annotée (M3.13) : « 0 » la désactive ; sinon <nom>_annotee.mp4 à côté de la vidéo analysée
ANNOTATED_ENV = "AI_ANNOTATED_VIDEO"
ANNOTATED_SUFFIX = "_annotee.mp4"
_failures: dict[tuple[str, Exercise], float] = {}  # dernier échec de chaque serveur et exercice (time.monotonic)


def register(exercise: Exercise):
    """Décorateur : enregistre la fonction d'analyse d'un exercice."""

    def wrap(fn: ExerciseFn) -> ExerciseFn:
        if exercise in _REGISTRY:
            raise ValueError(f"exercice déjà enregistré : {exercise}")
        _REGISTRY[exercise] = fn
        return fn

    return wrap


def exercise_module(exercise: Exercise) -> tuple[ExerciseFn, tuple[str, ...]]:
    """Importe le module de l'exercice (il s'enregistre avec @register) : sa fonction et ses REQUIRED_POINTS."""
    module = importlib.import_module(EXERCISE_MODULES[exercise])
    return _REGISTRY[exercise], tuple(module.REQUIRED_POINTS)


class AnalysisFailed(Exception):
    """Échec prévisible de l'analyse : porte le code d'échec C4 et ce que l'on sait de la vidéo.

    Levée à l'intérieur du module ; analyze() la transforme en résultat « failed », sans exception.
    """

    def __init__(self, code: FailureCode, detail: str, fps: float = FPS, duration_s: float = 0.0):
        super().__init__(detail)
        self.failure = AnalysisFailure(code=code, detail=detail)
        self.fps = fps  # vidéo illisible : cadence de la convention C1, car le schéma exige fps > 0
        self.duration_s = duration_s


@dataclass(frozen=True)
class VideoInfo:
    """Caractéristiques de la vidéo, lues dans le fichier."""

    fps: float
    frame_count: int
    duration_s: float
    width: int = 0  # pixels ; 0 si inconnu
    height: int = 0


def read_video_info(video_path: str) -> VideoInfo:
    """Contrôle la vidéo reçue (règles C1) et renvoie ses caractéristiques.

    Lève AnalysisFailed avec le code C4 :
    - fichier introuvable : INTERNAL_ERROR (le backend aurait dû l'enregistrer) ;
    - extension autre que .mp4 / .mov, ou aucune image lisible : UNSUPPORTED_FORMAT ;
    - durée supérieure à 60 s, arrondie au dixième : VIDEO_TOO_LONG.
    Pas de limite de taille : le déploiement se fait sur une machine virtuelle Azure.
    """
    import cv2  # import local : les modules d'exercice importent ce fichier sans avoir besoin d'OpenCV

    path = Path(video_path)
    if not path.is_file():
        raise AnalysisFailed(FailureCode.INTERNAL_ERROR, f"Fichier vidéo introuvable : {path.name}.")
    if path.suffix.lower() not in ACCEPTED_VIDEO_EXTENSIONS:
        extension = path.suffix or "sans extension"
        raise AnalysisFailed(FailureCode.UNSUPPORTED_FORMAT, f"Format « {extension} » non accepté : MP4 ou MOV.")

    capture = cv2.VideoCapture(str(path))
    try:
        fps = capture.get(cv2.CAP_PROP_FPS) if capture.isOpened() else 0.0
        frame_count = int(capture.get(cv2.CAP_PROP_FRAME_COUNT)) if capture.isOpened() else 0
        width, height = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH)), int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
        readable = capture.isOpened() and capture.read()[0]
        if readable and frame_count <= 0:  # nombre d'images absent des métadonnées : on les compte
            frame_count = 1
            while capture.read()[0]:
                frame_count += 1
    finally:
        capture.release()
    if not readable or fps <= 0:
        raise AnalysisFailed(FailureCode.UNSUPPORTED_FORMAT, "Vidéo illisible : aucune image n'a pu être lue.")

    duration_s = frame_count / fps
    if round(duration_s, 1) > MAX_VIDEO_SECONDS:
        shown = f"{duration_s:.1f}".replace(".", ",")
        raise AnalysisFailed(
            FailureCode.VIDEO_TOO_LONG,
            f"Vidéo de {shown} s : {MAX_VIDEO_SECONDS} s au maximum.",
            fps=fps,
            duration_s=duration_s,
        )
    return VideoInfo(fps=fps, frame_count=frame_count, duration_s=duration_s, width=width, height=height)


def check_person(world: np.ndarray, required_points: tuple[str, ...], fps: float, duration_s: float) -> None:
    """Lève AnalysisFailed si la personne manque trop souvent ou si ses points utiles sont trop souvent cachés.

    Calculé sur les tableaux bruts de pose.extract() : une image sans personne vaut NaN partout (C8).
    - personne absente sur plus de MAX_MISSING_RATIO des images : NO_PERSON_DETECTED ;
    - sur les images avec personne, moins de MIN_VISIBLE_RATIO où tous les points utiles ont une visibilité
      d'au moins MIN_VISIBILITY : LOW_VISIBILITY.
    """
    detected = ~np.isnan(world).all(axis=(1, 2))
    missing = 1.0 - detected.mean() if len(world) else 1.0
    if missing > MAX_MISSING_RATIO:
        raise AnalysisFailed(
            FailureCode.NO_PERSON_DETECTED,
            f"Aucune personne détectée sur {round(100 * missing)} % des images.",
            fps=fps,
            duration_s=duration_s,
        )

    visibility = world[detected][:, [INDEX[name] for name in required_points], 3]  # (images, points utiles)
    visible = np.nan_to_num(visibility, nan=0.0) >= MIN_VISIBILITY
    usable = visible.all(axis=1).mean()
    if usable < MIN_VISIBLE_RATIO:
        worst = required_points[int(np.argmin(visible.mean(axis=0)))]
        raise AnalysisFailed(
            FailureCode.LOW_VISIBILITY,
            f"Corps mal visible : les points utiles à l'exercice sont cachés sur "
            f"{round(100 * (1 - usable))} % des images (le plus caché : {worst}).",
            fps=fps,
            duration_s=duration_s,
        )


# Squelette factice (M3.5) : personne debout, face à la caméra, dans l'espace « world » de C8 (mètres, origine entre
# les hanches, x vers la droite de l'image donc vers la gauche de la personne, y vers le bas, z négatif = plus près de
# la caméra). Le bras droit est recalculé à chaque image (_FAKE_RIGHT_ARM).
_FAKE_BODY = {
    "nose": (0.0, -0.62, -0.10),
    "mouth_left": (0.025, -0.59, -0.09),
    "mouth_right": (-0.025, -0.59, -0.09),
    "left_eye_inner": (0.015, -0.65, -0.09),
    "left_eye": (0.03, -0.65, -0.09),
    "left_eye_outer": (0.045, -0.65, -0.08),
    "right_eye_inner": (-0.015, -0.65, -0.09),
    "right_eye": (-0.03, -0.65, -0.09),
    "right_eye_outer": (-0.045, -0.65, -0.08),
    "left_ear": (0.075, -0.63, -0.02),
    "right_ear": (-0.075, -0.63, -0.02),
    "left_shoulder": (0.18, -0.48, 0.0),
    "right_shoulder": (-0.18, -0.48, 0.0),
    "left_elbow": (0.20, -0.20, 0.0),
    "left_wrist": (0.21, 0.05, 0.0),
    "left_pinky": (0.215, 0.13, 0.0),
    "left_index": (0.205, 0.14, 0.0),
    "left_thumb": (0.19, 0.11, -0.02),
    "left_hip": (0.10, 0.0, 0.0),
    "right_hip": (-0.10, 0.0, 0.0),
    "left_knee": (0.10, 0.42, 0.0),
    "right_knee": (-0.10, 0.42, 0.0),
    "left_ankle": (0.10, 0.82, 0.03),
    "right_ankle": (-0.10, 0.82, 0.03),
    "left_heel": (0.10, 0.86, 0.07),
    "right_heel": (-0.10, 0.86, 0.07),
    "left_foot_index": (0.11, 0.88, -0.08),
    "right_foot_index": (-0.11, 0.88, -0.08),
}
# Bras droit : distance à l'épaule le long du bras, décalage sur le côté (même plan), profondeur ; en mètres
_FAKE_RIGHT_ARM = {
    "right_elbow": (0.28, 0.0, 0.0),
    "right_wrist": (0.53, 0.0, 0.0),
    "right_pinky": (0.61, 0.015, 0.0),
    "right_index": (0.62, -0.01, 0.0),
    "right_thumb": (0.58, -0.02, -0.02),
}


def fake_repetitions(duration_s: float) -> int:
    """Nombre de répétitions complètes du squelette factice dans une vidéo de cette durée."""
    return int(duration_s // FAKE_REP_SECONDS)


def fake_arm_angle(times: np.ndarray, repetitions: int) -> np.ndarray:
    """Angle du bras droit avec l'axe du tronc (degrés) : `repetitions` cycles, puis bras au repos."""
    low, high = FAKE_ARM_DEG
    phase = np.where(times < repetitions * FAKE_REP_SECONDS, times / FAKE_REP_SECONDS, 0.0)
    return low + (high - low) * (1 - np.cos(2 * np.pi * phase)) / 2


def fake_extract(video_path: str) -> dict:
    """Extraction de pose factice au format C8 (M3.5), même signature que pose.extract().

    Seules la cadence et le nombre d'images viennent de la vidéo. Le squelette est celui d'une personne debout,
    face à la caméra, qui lève le bras droit sur le côté toutes les FAKE_REP_SECONDS secondes ; fake_repetitions()
    donne le nombre de répétitions attendu. Pour les tests de bout en bout et les démonstrations, jamais pour
    l'entraînement ni pour régler les seuils.
    """
    info = read_video_info(video_path)
    times = np.arange(info.frame_count) / info.fps
    angle = np.radians(fake_arm_angle(times, fake_repetitions(info.duration_s)))
    world = np.empty((info.frame_count, NUM_LANDMARKS, 4), dtype=np.float32)
    world[...] = [[*_FAKE_BODY.get(name, (0.0, 0.0, 0.0)), FAKE_VISIBILITY] for name in LANDMARKS]
    shoulder = np.array(_FAKE_BODY["right_shoulder"])
    along = np.stack([-np.sin(angle), np.cos(angle), np.zeros_like(angle)], axis=1)  # épaule -> main
    side = np.stack([np.cos(angle), np.sin(angle), np.zeros_like(angle)], axis=1)  # perpendiculaire, même plan
    for name, (distance, offset, depth) in _FAKE_RIGHT_ARM.items():
        world[:, INDEX[name], :3] = shoulder + distance * along + offset * side + (0.0, 0.0, depth)
    image = world.copy()  # espace « image » : x et y normalisés, la personne occupe la hauteur de l'image
    image[..., 0] = 0.5 + 0.45 * world[..., 0]
    image[..., 1] = 0.52 + 0.48 * world[..., 1]
    image[..., 2] = 0.45 * world[..., 2]
    return {"image": image, "world": world, "fps": info.fps}


def pose_extractor() -> Callable[[str], dict]:
    """pose.extract() (M2.5) ; l'extraction factice seulement si la variable d'environnement AI_POSE vaut « fake »."""
    if os.environ.get(POSE_ENV, "").strip().lower() == "fake":
        logger.warning("AI_POSE=fake : squelette factice (M3.5), le résultat ne décrit pas la vidéo.")
        return fake_extract
    return pose.extract


def production_model(exercise: Exercise) -> tuple[object | None, str | None]:
    """Modèle de l'exercice publié avec l'alias production (C8) et sa version au format de
    AnalysisResult.model_version (ex. « arm-abduction-classifier@1 »), pris dans le serveur MLflow de
    MLFLOW_TRACKING_URI. (None, None) quand la variable est vide, ou quand le serveur est injoignable ou trop lent, le
    modèle non publié ou illisible : le module applique alors ses règles, et le chargement n'est retenté qu'après
    RETRY_AFTER_S."""
    uri = os.environ.get(TRACKING_ENV, "").strip()
    if not uri:
        return None, None
    kind = Exercise(exercise)
    failed_at = _failures.get((uri, kind))
    if failed_at is not None and time.monotonic() - failed_at < RETRY_AFTER_S:
        return None, None  # échec récent : cette vidéo ne l'attend pas
    try:
        return _load_production_model(uri, kind)
    except Exception:  # serveur absent ou trop lent, modèle non publié ou illisible : les règles prennent le relais
        _failures[(uri, kind)] = time.monotonic()
        logger.warning(
            "Modèle %s@%s indisponible : règles pour %s, nouvel essai dans %.0f s au plus tôt",
            REGISTERED_MODEL[kind],
            PRODUCTION_ALIAS,
            kind.value,
            RETRY_AFTER_S,
            exc_info=True,
        )
        return None, None


@functools.cache  # seuls les modèles chargés sont gardés : un échec (exception) n'est pas mis en cache
def _load_production_model(uri: str, exercise: Exercise) -> tuple[object, str]:
    """Chargé une seule fois par serveur et par exercice (le backend ne le relit pas à chaque vidéo). Exception si le
    serveur est injoignable ou trop lent, le modèle non publié ou illisible."""
    import mlflow  # import local : MLflow n'est chargé que si un serveur est désigné

    for variable, value in MLFLOW_HTTP_DEFAULTS.items():
        os.environ.setdefault(variable, value)
    mlflow.set_tracking_uri(uri)
    name = REGISTERED_MODEL[exercise]
    version = int(mlflow.MlflowClient().get_model_version_by_alias(name, PRODUCTION_ALIAS).version)
    model = mlflow.sklearn.load_model(f"models:/{name}/{version}")  # la version lue, même si l'alias bouge
    logger.info("Modèle %s@%s chargé pour %s", name, version, exercise.value)
    return model, model_version_string(exercise, version)


def _repetitions(
    fn: ExerciseFn, world: np.ndarray, image: np.ndarray, fps: float, model, model_version: str | None
) -> tuple[list[Repetition], str | None]:
    """Répétitions étiquetées par le modèle publié et sa version ; si le modèle échoue sur cette vidéo, ou s'il n'y en
    a pas, par les règles du module (version None)."""
    if model is not None:
        try:
            return fn(world, image, fps, model=model), model_version
        except Exception:
            logger.warning("Modèle %s inutilisable sur cette vidéo : règles", model_version, exc_info=True)
    return fn(world, image, fps, model=None), None


class StageTimer:
    """Durée de chaque étape d'une analyse, en secondes, pour les journaux et la commande d'analyse."""

    def __init__(self) -> None:
        self.durations: dict[str, float] = {}
        self._last = time.perf_counter()

    def lap(self, stage: str) -> None:
        """Note la durée écoulée depuis l'étape précédente sous le nom `stage`."""
        now = time.perf_counter()
        self.durations[stage] = now - self._last
        self._last = now

    def __str__(self) -> str:
        stages = ", ".join(f"{stage} {seconds:.1f} s" for stage, seconds in self.durations.items())
        return f"{stages} ; total {sum(self.durations.values()):.1f} s"


def annotated_video_path(video_path: str) -> Path:
    """Fichier de la vidéo annotée d'une vidéo (M3.13) : à côté d'elle, sous le nom <nom>_annotee.mp4."""
    path = Path(video_path)
    return path.with_name(f"{path.stem}{ANNOTATED_SUFFIX}")


def _annotated_video(video_path: str, image: np.ndarray, reps: list[Repetition], exercise: Exercise) -> str | None:
    """Vidéo annotée par overlay.render() (M2.14) à côté de la vidéo analysée ; rend son nom de fichier, que le
    backend range dans son stockage (C4, M4.16). None si AI_ANNOTATED_VIDEO vaut 0, ou si le rendu échoue : un
    fichier commencé est alors effacé et l'analyse reste réussie."""
    if os.environ.get(ANNOTATED_ENV, "").strip() == "0":
        return None
    out = annotated_video_path(video_path)
    try:
        overlay.render(video_path, image, reps, str(out), exercise=exercise)
    except Exception:  # ffmpeg absent, disque plein… : la vidéo annotée est un plus, jamais une raison d'échouer
        logger.warning(
            "Vidéo annotée impossible pour %s : résultat sans vidéo annotée", Path(video_path).name, exc_info=True
        )
        out.unlink(missing_ok=True)
        return None
    return out.name


def _done_result(
    exercise: Exercise,
    fps: float,
    duration_s: float,
    reps: list[Repetition],
    model_version: str | None = None,
    annotated_video: str | None = None,
) -> AnalysisResult:
    """Résultat « done » du contrat C4, avec la version du modèle qui a étiqueté les répétitions (None : règles) et
    le nom de la vidéo annotée (None : pas de vidéo annotée)."""
    correct = sum(rep.label == RepLabel.CORRECT for rep in reps)
    return AnalysisResult(
        exercise=exercise,
        status=Status.DONE,
        fps=fps,
        duration_s=duration_s,
        repetitions=len(reps),
        correct=correct,
        reps=reps,
        model_version=model_version,
        annotated_video=annotated_video,
    )


def _failed_result(exercise: Exercise, failed: AnalysisFailed) -> AnalysisResult:
    """Résultat « failed » du contrat C4 : ni modèle, ni répétition, ni vidéo annotée."""
    return AnalysisResult(
        exercise=exercise,
        status=Status.FAILED,
        fps=failed.fps,
        duration_s=failed.duration_s,
        repetitions=0,
        correct=0,
        failure=failed.failure,
    )


def analyze(video_path: str, exercise: Exercise) -> AnalysisResult:
    """Analyse une vidéo et renvoie un AnalysisResult, sans jamais lever d'exception (contrat C4).

    Étapes : contrôle de la vidéo -> pose.extract() (squelette factice si AI_POSE=fake) -> présence et visibilité
    de la personne -> module de l'exercice, avec le modèle publié s'il y en a un -> vidéo annotée (M3.13) ->
    AnalysisResult. Toute erreur inattendue donne INTERNAL_ERROR.
    """
    exercise = Exercise(exercise)
    fps, duration_s = float(FPS), 0.0
    timer = StageTimer()
    try:
        info = read_video_info(video_path)
        fps, duration_s = info.fps, info.duration_s
        timer.lap("contrôle")
        points = pose_extractor()(video_path)  # pose.py, ou le squelette factice si AI_POSE=fake
        timer.lap("squelette")
        world, image = points["world"], points["image"]
        validate_keypoints(world, "world")
        validate_keypoints(image, "image")
        fps = float(points.get("fps") or fps)
        fn, required_points = exercise_module(exercise)
        check_person(world, required_points, fps, duration_s)
        timer.lap("vérifications")
        model, model_version = production_model(exercise)
        timer.lap("modèle")
        reps, model_version = _repetitions(fn, world, image, fps, model, model_version)  # tableaux bruts (0008)
        timer.lap("module")
        annotated = _annotated_video(video_path, image, reps, exercise)
        timer.lap("vidéo annotée")
        logger.info(
            "Analyse de %s (%s, %d images de %dx%d, %.1f s) : %s",
            Path(video_path).name,
            exercise.value,
            len(world),
            info.width,
            info.height,
            duration_s,
            timer,
        )
        return _done_result(exercise, fps, duration_s, reps, model_version, annotated)
    except AnalysisFailed as failed:
        return _failed_result(exercise, failed)
    except Exception as error:  # filet de sécurité : le backend ne reçoit jamais d'exception
        logger.exception("Analyse interrompue : %s (%s)", video_path, exercise.value)
        detail = f"Erreur interne pendant l'analyse ({type(error).__name__})."
        failed = AnalysisFailed(
            FailureCode.INTERNAL_ERROR, detail, fps=fps if fps > 0 else float(FPS), duration_s=duration_s
        )
        return _failed_result(exercise, failed)


def main(argv: list[str] | None = None) -> int:
    """Analyse une vidéo en ligne de commande : python -m ai.core.analyze <vidéo> <exercice>. Affiche le résultat
    (JSON du contrat C4), la durée de chaque étape (journaux) et la durée totale ; code de sortie 1 si l'analyse
    échoue."""
    import argparse

    parser = argparse.ArgumentParser(description="Analyse d'une vidéo d'exercice (contrat C4) et temps d'analyse.")
    parser.add_argument("video", help="vidéo MP4 ou MOV")
    parser.add_argument("exercise", choices=[exercise.value for exercise in Exercise], help="exercice filmé")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s : %(message)s")
    started = time.perf_counter()
    result = analyze(args.video, Exercise(args.exercise))
    print(result.model_dump_json(indent=2))
    print(f"Durée totale : {time.perf_counter() - started:.1f} s pour {result.duration_s:.1f} s de vidéo")
    return 0 if result.status == Status.DONE else 1


if __name__ == "__main__":
    # Avec python -m, ce fichier tourne sous le nom __main__ alors que les modules d'exercice s'enregistrent dans
    # ai.core.analyze : on passe par le module importé normalement, pour n'avoir qu'un seul registre d'exercices.
    from ai.core.analyze import main as registered_main

    sys.exit(registered_main())
