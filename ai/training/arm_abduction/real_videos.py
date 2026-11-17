"""Vidéos réelles du bras (M3.9, propriétaire : M3) : vérité terrain et contrôle des vidéos de calibration et de test.

Vidéos libres de droits trouvées en ligne (décision 0011), en attendant celles de l'équipe : jamais pour
l'entraînement (REHAB26 seulement). Elles restent hors du dépôt, dans <KINE_DATASETS>/videos_test/bras/<groupe>/
<personne>/. Leur vérité terrain est data/ground_truth/arm_abduction.csv (séparateur « ; », une ligne par vidéo) :

| Colonne | Contenu |
|---|---|
| video | chemin sous videos_test/, par exemple bras/test/p2/pexels_1234567.mp4 |
| person | code de la personne filmée (p1, p2…), jamais son nom ; même code pour ses autres vidéos |
| group | calibration (une seule personne : réglage des seuils au Sprint 3) ou test (évaluation finale) |
| repetitions | nombre de répétitions du bras droit, compté en regardant la vidéo |
| error | code C5 vu à chaque répétition ; vide pour des répétitions correctes |
| source | page d'origine de la vidéo (licence), ou « équipe » |
| clip | extrait gardé de la vidéo d'origine, en secondes (« 2.1-18.2 ») ; vide : toute la vidéo |
| note | remarque libre, facultative |

Le contrôle dit si chaque vidéo est exploitable : format et durée (comme analyze()), personne et points utiles
visibles et dans le cadre, angle de vue (consigne de cadrage de M3.7), bras au repos au début et à la fin, bras qui
bouge vraiment. Les vidéos de test ne servent jamais au réglage : pour elles, le contrôle ne lance pas le module du
bras et n'affiche ni répétitions ni erreurs. Seules les vidéos de calibration montrent le résultat du module.

Une vidéo en ligne est téléchargée telle quelle dans videos_test/sources/ (<site>_<numéro>.mp4, voir source_file),
puis coupée selon la colonne clip, pour commencer et finir bras au repos comme une vidéo de patient : la vérité
terrain suffit à refaire les vidéos de test. Lancement, depuis la racine du dépôt :
    python -m ai.training.arm_abduction.real_videos --prepare     # coupe les extraits qui manquent
    python -m ai.training.arm_abduction.real_videos [vidéo ...]   # contrôle (une à deux minutes par vidéo)
Options : --ground-truth CSV, --videos-dir DOSSIER (par défaut <KINE_DATASETS>/videos_test). Sans vidéo nommée, le
contrôle porte sur toutes celles de la vérité terrain.
"""

import argparse
import math
import os
import re
import string
import sys
import time
import warnings
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit

import numpy as np
import pandas as pd

from ai.core import analyze as analysis
from ai.core.toolkit import clean
from ai.exercises.arm_abduction import (
    REQUIRED_POINTS,
    REST_LEVEL,
    analyze_arm_abduction,
    arm_features,
    arm_level,
    body_frame,
)
from coach_contracts.catalog import load_catalog
from coach_contracts.conventions import ACCEPTED_VIDEO_EXTENSIONS
from coach_contracts.keypoints import INDEX

REPO = Path(__file__).resolve().parents[3]
GROUND_TRUTH = REPO / "data" / "ground_truth" / "arm_abduction.csv"
CATALOG = REPO / "data" / "catalogs" / "arm_abduction.csv"
COLUMNS = ("video", "person", "group", "repetitions", "error", "source", "clip", "note")
GROUPS = ("calibration", "test")
FOLDER = "bras"  # sous videos_test/ ; le squat range ses vidéos à part
PERSON_CODE = re.compile(r"p\d+")
TEAM = "équipe"  # source d'une vidéo tournée par l'équipe
SITE = re.compile(r"(?:www\.)?([a-z]+)\.[a-z]+")  # site d'une vidéo libre de droits : pexels.com, www.pexels.com…
FILE_NAME = re.compile(r"[\w-][\w.-]*")  # nom de fichier simple : ni dossier, ni « .. », ni lecteur (C:)
CLIP = re.compile(r"(\d+(?:[.,]\d+)?)-(\d+(?:[.,]\d+)?)")  # « début-fin » en secondes

# Qualité d'une vidéo : seuils fixés avant de voir les vidéos, jamais réglés sur les vidéos de test
MIN_INSIDE_RATIO = 0.95  # points utiles dans le cadre sur au moins 95 % des images avec personne
VIEW_RANGE_DEG = (-10.0, 60.0)  # caméra du côté du bras droit (> 0) ou de face ; ni côté gauche, ni profil (M3.7)
REST_WINDOW_S = 0.5  # bras au repos (niveau sous REST_LEVEL) pendant la première et la dernière demi-seconde


def load_ground_truth(path: str | Path = GROUND_TRUTH, catalog: str | Path = CATALOG) -> pd.DataFrame:
    """Lit la vérité terrain du bras et la contrôle ; lève ValueError avec tous les problèmes trouvés.

    Contrôles : colonnes COLUMNS ; vidéo unique, MP4 ou MOV, rangée dans bras/<group>/<person>/ sous un nom de
    fichier simple (aucun chemin ne sort de videos_test/) ; code de personne p1, p2… ; groupe calibration ou test ;
    une personne n'est que dans un groupe et une seule sert à la calibration ; répétitions : nombre entier, au
    moins 1 ; erreur : vide ou code du catalogue C5 du bras ; source : page de la vidéo ou « équipe » ; extrait :
    vide ou « début-fin », 60 s au plus."""
    table = pd.read_csv(path, sep=";", dtype=str, keep_default_na=False)
    if tuple(table.columns) != COLUMNS:
        raise ValueError(f"colonnes attendues {COLUMNS}, reçues {tuple(table.columns)}")
    table = table.apply(lambda column: column.str.strip())
    codes = set(load_catalog(catalog))
    problems = []
    for line, row in enumerate(table.to_dict("records"), start=2):  # ligne 1 : en-tête
        problems += [f"ligne {line} : {problem}" for problem in _row_problems(row, codes)]
    problems += [f"vidéo en double : {video}" for video in table.loc[table["video"].duplicated(), "video"]]
    for person, groups in table.groupby("person")["group"].unique().items():
        if len(groups) > 1:
            problems.append(f"{person} est dans plusieurs groupes ({', '.join(sorted(groups))}) : un seul par personne")
    calibration = sorted(table.loc[table["group"] == "calibration", "person"].unique())
    if len(calibration) > 1:
        problems.append(f"une seule personne en calibration, trouvé : {', '.join(calibration)}")
    if problems:
        raise ValueError("vérité terrain du bras invalide :\n- " + "\n- ".join(problems))
    return table.assign(repetitions=table["repetitions"].astype(int))


def _row_problems(row: dict[str, str], codes: set[str]) -> list[str]:
    """Problèmes d'une ligne de la vérité terrain, en français."""
    video, person, group, repetitions, error, source, clip = (row[name] for name in COLUMNS[:7])
    problems = []
    if not PERSON_CODE.fullmatch(person):
        problems.append(f"personne « {person} » : un code p1, p2… (jamais un nom)")
    if group not in GROUPS:
        problems.append(f"groupe « {group} » : calibration ou test")
    path = PurePosixPath(video)
    if path.parent != PurePosixPath(FOLDER, group, person) or not FILE_NAME.fullmatch(path.name):
        problems.append(f"vidéo « {video} » : à ranger dans {FOLDER}/{group}/{person}/ sous un nom de fichier simple "
                        "(lettres, chiffres, - _ .)")
    if path.suffix.lower() not in ACCEPTED_VIDEO_EXTENSIONS:
        problems.append(f"vidéo « {video} » : MP4 ou MOV")
    if not repetitions.isdigit() or int(repetitions) < 1:
        problems.append(f"répétitions « {repetitions} » : un nombre entier, au moins 1")
    if error and error not in codes:
        problems.append(f"erreur « {error} » : vide, ou un code de data/catalogs/arm_abduction.csv")
    if not source:
        problems.append(f"source vide : page d'origine de la vidéo (https://…), ou « {TEAM} »")
    elif source != TEAM and source_file(source) is None:
        problems.append(f"source « {source} » : page d'origine de la vidéo (https://…), ou « {TEAM} »")
    if clip:
        try:
            start, end = clip_bounds(clip)
        except ValueError:
            problems.append(f"extrait « {clip} » : « début-fin » en secondes, par exemple 2.1-18.2")
        else:
            if not 0 < end - start <= analysis.MAX_VIDEO_SECONDS:
                problems.append(f"extrait « {clip} » : la fin après le début, {analysis.MAX_VIDEO_SECONDS} s au plus")
    return problems


def source_file(source: str) -> str | None:
    """Nom du fichier d'origine d'une vidéo en ligne, rangé dans videos_test/sources/ : <site>_<numéro>.mp4, d'après
    la page de la vidéo (https://www.pexels.com/video/…-5319084/ : pexels_5319084.mp4) ; None pour une autre source.
    Page attendue : https, site.domaine ou www.site.domaine, chemin qui finit par le numéro, sans paramètre ni espace.
    Le nom ne garde que des lettres et des chiffres de l'adresse : le fichier reste dans sources/."""
    try:
        page = urlsplit(source)
    except ValueError:  # adresse mal formée
        return None
    site = SITE.fullmatch(page.netloc)
    path = page.path.removesuffix("/")
    number = path[len(path.rstrip(string.digits)):]  # chiffres de la fin du chemin : numéro de la vidéo
    if (not source.startswith("https://") or site is None or not number or page.query or page.fragment
            or any(char.isspace() for char in source)):
        return None
    return f"{site[1]}_{number}.mp4"


def clip_bounds(clip: str) -> tuple[float, float]:
    """« 2.1-18.2 » (ou « 2,1-18,2 ») -> (2.1, 18.2), en secondes ; ValueError si l'écriture est autre."""
    match = CLIP.fullmatch(clip.replace(" ", ""))
    if match is None:
        raise ValueError(f"extrait mal écrit : {clip!r}")
    return float(match[1].replace(",", ".")), float(match[2].replace(",", "."))


def cut_clip(source: str | Path, target: str | Path, start_s: float = 0.0, end_s: float = math.inf) -> int:
    """Copie les images de start_s (incluse) à end_s (exclue) d'une vidéo dans un nouveau fichier MP4, même cadence et
    même taille, sans le son ; renvoie le nombre d'images écrites. Le fichier n'est créé qu'à la première image
    copiée : un extrait vide ne laisse rien. Les vidéos libres de droits (licence Pexels) peuvent être modifiées."""
    import cv2  # import local, comme dans analyze : seul ce traitement a besoin d'OpenCV

    capture = cv2.VideoCapture(str(source))
    if not capture.isOpened():
        raise FileNotFoundError(f"vidéo d'origine introuvable ou illisible : {source}")
    fps = capture.get(cv2.CAP_PROP_FPS)
    size = (int(capture.get(cv2.CAP_PROP_FRAME_WIDTH)), int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT)))
    first, last = round(start_s * fps), (math.inf if math.isinf(end_s) else round(end_s * fps))
    writer, index, written = None, 0, 0
    try:
        while index < last:
            ok, frame = capture.read()
            if not ok:
                break
            if index >= first:
                if writer is None:  # première image de l'extrait : le fichier n'existe qu'à partir d'ici
                    Path(target).parent.mkdir(parents=True, exist_ok=True)
                    writer = cv2.VideoWriter(str(target), cv2.VideoWriter_fourcc(*"mp4v"), fps, size)
                writer.write(frame)
                written += 1
            index += 1
    finally:
        capture.release()
        if writer is not None:
            writer.release()
    return written


def video_path(videos_dir: str | Path, relative: str) -> Path:
    """Chemin d'un fichier de videos_test/ (vidéo de la vérité terrain ou vidéo d'origine), relatif à videos_dir ;
    ValueError s'il en sortirait (« .. », chemin absolu). load_ground_truth refuse déjà ces chemins : ce contrôle
    protège aussi les appels directs, avant toute lecture ou écriture."""
    base = Path(videos_dir).resolve()
    path = (base / relative).resolve()
    if not path.is_relative_to(base):
        raise ValueError(f"vidéo hors du dossier des vidéos ({base}) : {relative}")
    return path


def prepare_clips(truth: pd.DataFrame, videos_dir: str | Path) -> tuple[list[str], list[str]]:
    """Fabrique les vidéos en ligne qui manquent : extrait de videos_test/sources/<source_file> selon la colonne clip.
    Les vidéos déjà présentes et celles de l'équipe ne sont pas touchées : rien n'est écrasé ni supprimé, et aucun
    chemin ne sort de videos_dir (video_path). Renvoie les vidéos écrites et les problèmes (vidéo d'origine absente
    ou illisible, extrait vide) : un problème n'arrête pas les autres vidéos."""
    written, problems = [], []
    for row in truth.to_dict("records"):
        name, target = source_file(row["source"]), video_path(videos_dir, row["video"])
        if name is None or target.exists():
            continue
        source = video_path(videos_dir, f"sources/{name}")
        if not source.is_file():
            problems.append(f"{row['video']} : vidéo d'origine absente, à télécharger dans sources/{name} "
                            f"({row['source']})")
            continue
        start, end = clip_bounds(row["clip"]) if row["clip"] else (0.0, math.inf)
        try:
            frames = cut_clip(source, target, start, end)
        except FileNotFoundError as error:
            problems.append(f"{row['video']} : {error}")
            continue
        if frames == 0:  # extrait hors de la vidéo : cut_clip n'a créé aucun fichier
            problems.append(f"{row['video']} : aucune image entre {start:g} et {end:g} s dans sources/{name}")
            continue
        written.append(row["video"])
    return written, problems


def signed_view_angle(world: np.ndarray) -> float:
    """Angle de vue signé, estimé sur le squelette (points « world », de préférence nettoyés) : comme
    estimated_view_angle (0° de face, 90° de profil), positif quand la caméra est du côté droit de la personne (celui
    du bras qui bouge), négatif du côté gauche. Même convention que l'angle des caméras de REHAB26 (M3.7). NaN si
    inconnu."""
    forward = body_frame(world)[2]
    with warnings.catch_warnings():  # personne absente de toute la séquence : médiane vide, NaN
        warnings.simplefilter("ignore", RuntimeWarning)
        across, along = np.nanmedian(forward[:, [0, 2]], axis=0)  # x vers la gauche de la personne (C8)
    return float(np.degrees(np.arctan2(across, abs(along))))


def quality_checks(world: np.ndarray, image: np.ndarray, fps: float,
                     duration_s: float) -> tuple[dict[str, float], list[str]]:
    """Mesures de qualité d'une vidéo (tableaux bruts de pose.extract()) et problèmes trouvés, en français ; aucun
    problème : la vidéo est exploitable. Ne regarde ni les répétitions ni les erreurs."""
    problems = []
    try:  # mêmes règles qu'analyze() : NO_PERSON_DETECTED, LOW_VISIBILITY
        analysis.check_person(world, REQUIRED_POINTS, fps, duration_s)
    except analysis.AnalysisFailed as failed:
        problems.append(failed.failure.detail)
    detected = ~np.isnan(world).all(axis=(1, 2))
    measures = {"person_ratio": float(detected.mean()) if len(world) else 0.0, "visible_ratio": math.nan,
                "inside_ratio": math.nan, "view_deg": math.nan}
    if not detected.any():
        return measures, problems

    required = [INDEX[name] for name in REQUIRED_POINTS]
    visible = np.nan_to_num(world[detected][:, required, 3], nan=0.0) >= analysis.MIN_VISIBILITY
    with np.errstate(invalid="ignore"):
        inside = ((image[detected][:, required, :2] >= 0) & (image[detected][:, required, :2] <= 1)).all(axis=2)
    measures["visible_ratio"] = float(visible.all(axis=1).mean())
    measures["inside_ratio"] = float(inside.all(axis=1).mean())
    if measures["inside_ratio"] < MIN_INSIDE_RATIO:
        worst = REQUIRED_POINTS[int(np.argmin(inside.mean(axis=0)))]
        problems.append(f"Corps hors du cadre sur {round(100 * (1 - measures['inside_ratio']))} % des images (le plus "
                        f"souvent : {worst}) : reculer le téléphone, bras levé compris dans l'image.")

    world, image = clean(world), clean(image)
    view = measures["view_deg"] = signed_view_angle(world)
    if view < VIEW_RANGE_DEG[0]:
        problems.append(f"Caméra du côté gauche de la personne ({view:+.0f}°) : le bras droit passe derrière le "
                        "corps ; placer le téléphone à sa droite, vers 30°.")
    elif view > VIEW_RANGE_DEG[1]:
        problems.append(f"Presque de profil ({view:+.0f}°) : la tête et l'épaule ne sont plus jugées ; tourner le "
                        "téléphone vers l'avant de la personne, vers 30°.")

    level = arm_level(arm_features(world, image)["arm_trunk_angle"].to_numpy())
    if level is None:
        problems.append("Le bras bouge de moins de 30° : aucune répétition à compter.")
        return measures, problems
    window = max(1, round(REST_WINDOW_S * fps))
    if np.median(level[:window]) > REST_LEVEL:
        problems.append("Bras déjà levé au début : commencer le bras le long du corps, 2 s.")
    if np.median(level[-window:]) > REST_LEVEL:
        problems.append("Bras encore levé à la fin : finir le bras le long du corps, 2 s.")
    return measures, problems


@dataclass
class VideoCheck:
    """Contrôle d'une vidéo : mesures de qualité, problèmes (aucun : vidéo exploitable) et, pour une vidéo de
    calibration seulement, résultat du module du bras."""

    video: str
    group: str
    duration_s: float = math.nan
    person_ratio: float = math.nan
    visible_ratio: float = math.nan
    inside_ratio: float = math.nan
    view_deg: float = math.nan
    problems: list[str] = field(default_factory=list)
    missing: bool = False  # vidéo pas encore préparée ou copiée : rien n'a été contrôlé
    counted: int | None = None  # répétitions comptées par le module (calibration seulement)
    errors: dict[str, int] | None = None  # code C5 -> répétitions où le module le trouve (calibration seulement)


def check_video(row: dict, videos_dir: str | Path) -> VideoCheck:
    """Contrôle une vidéo de la vérité terrain, avec une seule extraction de pose. Le module du bras ne tourne que
    pour une vidéo de calibration : une vidéo de test ne doit rien apprendre à personne avant l'évaluation finale."""
    check = VideoCheck(video=row["video"], group=row["group"])
    path = str(video_path(videos_dir, row["video"]))
    try:
        info = analysis.read_video_info(path)  # format, lisibilité, 60 s au plus : comme analyze()
    except analysis.AnalysisFailed as failed:
        if Path(path).is_file():
            check.problems.append(failed.failure.detail)
        else:  # pas une mauvaise vidéo : elle n'est pas encore là
            check.missing = True
            hint = "lancer d'abord --prepare" if source_file(row["source"]) else "à copier dans videos_test/"
            check.problems.append(f"Vidéo absente : {hint}.")
        return check
    points = analysis.pose_extractor()(path)
    world, image = points["world"], points["image"]
    fps = float(points.get("fps") or info.fps)
    measures, check.problems = quality_checks(world, image, fps, info.duration_s)
    check.duration_s = info.duration_s
    for name, value in measures.items():
        setattr(check, name, value)
    if row["group"] == "calibration":
        reps = analyze_arm_abduction(world, image, fps)
        check.counted = len(reps)
        check.errors = dict(Counter(code for rep in reps for code in rep.errors))
    return check


def _percent(ratio: float) -> str:
    return "—" if math.isnan(ratio) else f"{100 * ratio:.0f} %"


def _module_text(check: VideoCheck, expected: dict) -> str:
    """Résultat du module pour une vidéo de calibration ; rien pour une vidéo de test."""
    if check.counted is None:
        return "caché (test)" if check.group == "test" else "—"
    found = dict(check.errors or {})
    parts = [f"{expected['error']} {found.pop(expected['error'], 0)}/{check.counted}"] if expected["error"] else []
    parts += [f"{code} ×{count}" for code, count in found.items()]
    return f"{check.counted}/{expected['repetitions']} rép. · " + (", ".join(parts) or "aucune erreur")


def report(checks: list[VideoCheck], truth: pd.DataFrame) -> str:
    """Tableau d'une ligne par vidéo, puis ce qu'il faut écarter ou remplacer, et le bilan."""
    expected = truth.set_index("video").to_dict("index")
    rows = [{
        "vidéo": PurePosixPath(check.video).name, "groupe": check.group,
        "durée": "—" if math.isnan(check.duration_s) else f"{check.duration_s:.1f} s".replace(".", ","),
        "personne": _percent(check.person_ratio), "visibles": _percent(check.visible_ratio),
        "cadre": _percent(check.inside_ratio), "vue": "—" if math.isnan(check.view_deg) else f"{check.view_deg:+.0f}°",
        "verdict": _verdict(check), "module": _module_text(check, expected[check.video]),
    } for check in checks]
    lines = [pd.DataFrame(rows).to_string(index=False)]
    redo = [check for check in checks if check.problems and not check.missing]
    missing = [check for check in checks if check.missing]
    for title, group in (("À écarter ou remplacer", redo), ("Absentes", missing)):
        if group:
            lines.append(f"\n{title} :")
            lines += [f"- {PurePosixPath(check.video).name} : {problem}"
                      for check in group for problem in check.problems]
    usable = len(checks) - len(redo) - len(missing)
    summary = f"{_count(len(checks), 'vidéo')} : {_count(usable, 'exploitable')}, {len(redo)} à écarter"
    summary += f", {len(missing)} absente{'s' if len(missing) > 1 else ''}" if missing else ""
    lines.append(f"\n{summary}.")
    return "\n".join(lines)


def _verdict(check: VideoCheck) -> str:
    return "absente" if check.missing else ("à écarter" if check.problems else "OK")


def _count(n: int, word: str) -> str:
    return f"{n} {word}{'s' if n > 1 else ''}"


def default_videos_dir() -> Path:
    """<KINE_DATASETS>/videos_test, comme REHAB26 : KINE_DATASETS vaut par défaut le dossier datasets/ à côté du
    dépôt."""
    return Path(os.environ.get("KINE_DATASETS") or REPO.parent / "datasets") / "videos_test"


def main(argv: list[str] | None = None) -> int:
    """Contrôle les vidéos nommées (toutes par défaut) ; 0 si toutes sont exploitables, 1 sinon, 2 si une vidéo
    nommée n'est pas dans la vérité terrain. Avec --prepare : coupe seulement les extraits qui manquent (1 si l'un
    d'eux n'a pas pu l'être)."""
    parser = argparse.ArgumentParser(description="Contrôle des vidéos réelles du bras (M3.9).")
    parser.add_argument("videos", nargs="*", help="vidéos à contrôler, comme dans la colonne video (défaut : toutes)")
    parser.add_argument("--ground-truth", type=Path, default=GROUND_TRUTH, help="vérité terrain (CSV)")
    parser.add_argument("--videos-dir", type=Path, default=None, help="dossier videos_test")
    parser.add_argument("--prepare", action="store_true", help="couper les extraits qui manquent, sans contrôle")
    args = parser.parse_args(argv)
    truth = load_ground_truth(args.ground_truth)
    videos_dir = args.videos_dir or default_videos_dir()
    if args.prepare:
        written, problems = prepare_clips(truth, videos_dir)
        print(f"{_count(len(written), 'vidéo')} préparée{'s' if len(written) > 1 else ''}" +
              "".join(f"\n- {video}" for video in written))
        if problems:
            print("Problèmes :" + "".join(f"\n- {problem}" for problem in problems))
        return 1 if problems else 0
    unknown = sorted(set(args.videos) - set(truth["video"]))
    if unknown:
        print("Absentes de la vérité terrain : " + ", ".join(unknown), file=sys.stderr)
        return 2
    selected = truth[truth["video"].isin(args.videos)] if args.videos else truth
    checks = []
    for k, row in enumerate(selected.to_dict("records"), start=1):
        print(f"[{k}/{len(selected)}] {row['video']}", end=" ", flush=True)
        start = time.perf_counter()
        checks.append(check_video(row, videos_dir))
        print(f"({time.perf_counter() - start:.0f} s)", flush=True)
    print(report(checks, truth))
    return 1 if any(check.problems for check in checks) else 0


if __name__ == "__main__":
    sys.exit(main())
