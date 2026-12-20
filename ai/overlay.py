"""Vidéo annotée (M2.14, propriétaire : M2) : squelette, numéro de répétition et couleur correct / erreur.

`render()` reprend la vidéo du patient image par image et dessine par-dessus :
- le squelette utile à l'exercice (points « image » de pose.extract(), format C8) : tronc et bas du corps pour le
  squat ; tronc, bras et ligne des oreilles pour l'abduction du bras (M3.13, paramètre `exercise`) ;
- pendant une répétition, le squelette en vert (correcte) ou en orange (incorrecte) et un bandeau qui nomme
  l'erreur au moment où elle se produit : « Squat 3 / 5 : correct », « Squat 4 / 5 : genoux qui rentrent » ;
- entre deux répétitions, le squelette en gris et le compteur « Squats : 2 / 5 ».
Libellés courts (ERROR_LABELS), sans accents : la police intégrée à Pillow n'en a pas, et aucune police n'est garantie
dans l'image Docker. Le message complet et son conseil restent ceux du catalogue C5, traduits par le backend et
affichés dans la liste des répétitions de l'interface.

Sortie : MP4 H.264 (yuv420p, « faststart »), le seul format lu par tous les navigateurs ; même cadence et même
nombre d'images que la vidéo d'origine (le saut au moment d'une répétition tombe juste), sans le son. Encodage par
le ffmpeg d'imageio-ffmpeg : même résultat sous Windows et sous Linux (Docker), ce que l'OpenCV de pip ne garantit
pas. analyze() (M3) appelle render() après le comptage ; le backend (M4) range la vidéo produite (annotated_video).
"""

from pathlib import Path

import numpy as np

from ai.core.toolkit import clean
from coach_contracts.analysis import Repetition
from coach_contracts.conventions import Exercise, RepLabel
from coach_contracts.keypoints import INDEX

# Segments dessinés (noms C8) : tronc et bas du corps, ceux qui servent à juger un squat
SKELETON = tuple(
    (INDEX[a], INDEX[b])
    for a, b in (
        ("left_shoulder", "right_shoulder"),
        ("left_shoulder", "left_hip"),
        ("right_shoulder", "right_hip"),
        ("left_hip", "right_hip"),
        ("left_hip", "left_knee"),
        ("left_knee", "left_ankle"),
        ("left_ankle", "left_heel"),
        ("left_heel", "left_foot_index"),
        ("left_ankle", "left_foot_index"),
        ("right_hip", "right_knee"),
        ("right_knee", "right_ankle"),
        ("right_ankle", "right_heel"),
        ("right_heel", "right_foot_index"),
        ("right_ankle", "right_foot_index"),
    )
)
# Bras (M3.13) : tronc, bras et ligne des oreilles, ceux qui servent à juger une abduction du bras
ARM_SKELETON = tuple(
    (INDEX[a], INDEX[b])
    for a, b in (
        ("left_shoulder", "right_shoulder"),
        ("left_shoulder", "left_hip"),
        ("right_shoulder", "right_hip"),
        ("left_hip", "right_hip"),
        ("right_shoulder", "right_elbow"),
        ("right_elbow", "right_wrist"),
        ("left_shoulder", "left_elbow"),
        ("left_elbow", "left_wrist"),
        ("left_ear", "right_ear"),
    )
)
SKELETONS = {Exercise.SQUAT: SKELETON, Exercise.ARM_ABDUCTION: ARM_SKELETON}
# Couleurs en RVB (les images sont converties de BGR à RVB avant le dessin)
CORRECT_COLOR = (46, 204, 64)  # vert
INCORRECT_COLOR = (255, 133, 27)  # orange
IDLE_COLOR = (200, 200, 200)  # gris, entre deux répétitions
BANNER_BACKGROUND = (20, 20, 20, 190)  # noir légèrement transparent
TEXT_COLOR = (255, 255, 255)
# Libellé court de chaque code C5 du squat sur la vidéo (sans accents) ; un code inconnu est écrit tel quel
ERROR_LABELS = {
    "SHALLOW_SQUAT": "pas assez profond",
    "KNEES_INSIDE": "genoux qui rentrent",
    "KNEES_FORWARD": "genoux trop en avant",
    "LIFTED_HEELS": "talons qui montent",
    "TORSO_TO_SIDE": "buste qui penche",
}
# Même chose pour les codes C5 du bras (M3.13)
ARM_ERROR_LABELS = {
    "LOW_ABDUCTION": "bras pas assez haut",
    "ARM_FORWARD": "bras vers l'avant",
    "BENT_ARM": "coude qui plie",
    "ELEVATED_SHOULDER": "epaule qui monte",
    "HEAD_TO_SIDE": "tete qui penche",
}
LABELS = {Exercise.SQUAT: ERROR_LABELS, Exercise.ARM_ABDUCTION: ARM_ERROR_LABELS}
# Nom de l'exercice sur le bandeau : pendant une répétition, puis au compteur (sans accents)
NAMES = {Exercise.SQUAT: ("Squat", "Squats"), Exercise.ARM_ABDUCTION: ("Bras", "Bras")}


def active_repetition(t: float, reps: list[Repetition]) -> Repetition | None:
    """Répétition en cours à l'instant t (en s) : start_s <= t < end_s ; None entre deux répétitions."""
    return next((rep for rep in reps if rep.start_s <= t < rep.end_s), None)


def label(t: float, reps: list[Repetition], exercise: Exercise = Exercise.SQUAT) -> tuple[str, tuple[int, int, int]]:
    """Texte du bandeau et couleur du squelette à l'instant t, pour cet exercice (squat par défaut)."""
    exercise = Exercise(exercise)
    one, many = NAMES[exercise]
    rep = active_repetition(t, reps)
    if rep is None:
        done = sum(r.end_s <= t for r in reps)
        return f"{many} : {done} / {len(reps)}", IDLE_COLOR
    if rep.label == RepLabel.CORRECT:
        return f"{one} {rep.index} / {len(reps)} : correct", CORRECT_COLOR
    errors = " + ".join(LABELS[exercise].get(code, code) for code in rep.errors) or "incorrect"
    return f"{one} {rep.index} / {len(reps)} : {errors}", INCORRECT_COLOR


def _banner(text: str, height: int):
    """Bandeau (image RVBA de Pillow) avec le texte, à la taille de la vidéo."""
    from PIL import Image, ImageDraw, ImageFont

    font = ImageFont.load_default(size=max(14, height // 22))
    left, top, right, bottom = font.getbbox(text)
    pad = max(6, height // 60)
    banner = Image.new("RGBA", (right - left + 2 * pad, bottom - top + 2 * pad), BANNER_BACKGROUND)
    ImageDraw.Draw(banner).text((pad - left, pad - top), text, font=font, fill=TEXT_COLOR)
    return banner


def draw(
    frame,
    points: np.ndarray,
    color: tuple[int, int, int],
    thickness: int,
    skeleton: tuple[tuple[int, int], ...] = SKELETON,
) -> None:
    """Dessine les segments de `skeleton` (celui du squat par défaut) sur une image (Pillow, RVB) : points en pixels
    (33, 2), NaN = point absent. Un segment n'est tracé que si ses deux extrémités sont connues et dans l'image."""
    from PIL import ImageDraw

    width, height = frame.size
    inside = (
        np.isfinite(points).all(axis=1)
        & (points[:, 0] >= 0)
        & (points[:, 0] <= width - 1)
        & (points[:, 1] >= 0)
        & (points[:, 1] <= height - 1)
    )
    pen = ImageDraw.Draw(frame)
    for a, b in skeleton:
        if inside[a] and inside[b]:
            pen.line([tuple(points[a]), tuple(points[b])], fill=color, width=thickness)
    radius = thickness
    for joint in sorted({point for segment in skeleton for point in segment}):
        if inside[joint]:
            x, y = points[joint]
            pen.ellipse([x - radius, y - radius, x + radius, y + radius], fill=color)


def render(
    video_path: str,
    image_points: np.ndarray,
    reps: list[Repetition],
    out_path: str,
    exercise: Exercise = Exercise.SQUAT,
) -> str:
    """Écrit la vidéo annotée dans out_path (MP4 H.264) et renvoie ce chemin. `exercise` choisit le squelette dessiné
    et les libellés du bandeau (squat par défaut).

    image_points : points « image » de pose.extract() (float32, (images, 33, 4), NaN sans personne), nettoyés ici
    (toolkit.clean : moins de tremblements) ; reps : répétitions C4 du module de l'exercice. Une image sans points
    (vidéo plus longue que les points, personne absente) est recopiée sans dessin. FileNotFoundError si la vidéo
    ne peut pas être lue. Les dimensions impaires sont réduites d'un pixel (H.264 en yuv420p les veut paires)."""
    import cv2  # imports locaux, comme dans analyze : seul ce traitement en a besoin
    import imageio_ffmpeg
    from PIL import Image

    exercise = Exercise(exercise)
    skeleton = SKELETONS[exercise]

    capture = cv2.VideoCapture(str(video_path))
    if not capture.isOpened():
        raise FileNotFoundError(f"vidéo introuvable ou illisible : {video_path}")
    fps = capture.get(cv2.CAP_PROP_FPS) or 30.0
    width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH)) // 2 * 2
    height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT)) // 2 * 2
    points = clean(np.asarray(image_points, dtype=np.float32))[..., :2] * np.array([width, height], dtype=np.float32)
    thickness = max(2, height // 180)
    margin = max(8, height // 40)
    banners: dict[str, Image.Image] = {}  # un bandeau par texte, dessiné une seule fois

    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    writer = imageio_ffmpeg.write_frames(
        str(out_path),
        (width, height),
        fps=fps,
        codec="libx264",
        pix_fmt_out="yuv420p",
        macro_block_size=1,
        output_params=["-movflags", "+faststart", "-preset", "veryfast"],
    )
    writer.send(None)  # démarre ffmpeg
    index = 0
    try:
        while True:
            ok, bgr = capture.read()
            if not ok:
                break
            frame = Image.fromarray(cv2.cvtColor(bgr[:height, :width], cv2.COLOR_BGR2RGB))
            text, color = label(index / fps, reps, exercise)
            if index < len(points):
                draw(frame, points[index], color, thickness, skeleton)
            banner = banners.setdefault(text, _banner(text, height))
            frame.paste(banner, (margin, margin), banner)
            writer.send(np.asarray(frame).tobytes())
            index += 1
    finally:
        capture.release()
        writer.close()
    return str(out_path)
