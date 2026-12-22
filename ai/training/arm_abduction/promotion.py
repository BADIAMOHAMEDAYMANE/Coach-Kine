"""Porte champion / challenger du bras (M3.15, propriétaire : M3), sur le modèle de celle du squat (M2, #90).

Le champion est la version de arm-abduction-classifier qui porte l'alias production, celle que charge analyze(). Une
version publiée par model.py --publish porte l'alias challenger ; elle ne remplace le champion que si elle réussit les
quatre contrôles :
1. mesures sur REHAB26, chaque personne jugée sans elle et comme le module décide : F1 macro au moins +0,02, fausses
   alertes au plus +0,02 (contrôle commun avec le squat) ;
2. personnes : au plus une personne dont le F1 macro recule de plus de 0,05 (contrôle commun) ;
3. calibration : les vidéos p1 du bras ne contiennent que des erreurs ; sur elles, le challenger ne manque pas plus
   d'erreurs (répétitions annoncées correctes) et n'annonce pas moins de codes justes que le champion. À lancer dans
   l'image du backend, comme en production : le squelette de MediaPipe y diffère un peu de celui de macOS et de
   Windows. Les vidéos de test ne servent jamais ici (évaluation finale seulement) ;
4. compatibilité : version relue comme analyze() la relit, classes et variables du module du bras, seuil rangé avec le
   modèle lisible (fiche 0015), 100 Mo au plus (mémoire de la VM).
Les mesures des contrôles 1 et 2 viennent des essais MLflow : celui de la version challenger et, pour le champion,
l'essai donné par --champion-run, par défaut celui de la version production. Les deux doivent venir de model.py en
M3.15 (tag task), qui juge chaque candidat comme le module décide ; l'essai de la version 1 est plus ancien : son
essai de référence est celui de « model.py --model random_forest --mlflow » (mêmes réglages, même graine).
La décision et le résultat de chaque contrôle sont notés sur la version (tags gate, gate_reason, check_<nom>). Après
une promotion, l'ancien champion garde l'alias previous (retour en arrière : remettre production sur lui, puis
redémarrer le backend) et l'alias challenger est retiré. Règle d'équipe avant la soutenance (M1) : plus de changement
de l'alias production après le samedi 19 décembre au soir.

Lancement dans l'image du backend (commande Docker complète dans le README du bras) :
    python -m ai.training.arm_abduction.promotion <version> --champion-run <essai>   # contrôles, puis décision
    python -m ai.training.arm_abduction.promotion <version> --dry-run                # contrôles seuls
"""

import argparse
import sys
from pathlib import Path

import pandas as pd

from ai.core.real_videos import default_videos_dir, video_path
from ai.exercises.arm_abduction import (
    CLASSES,
    CONFIDENCE_THRESHOLD,
    CORRECT,
    MODEL_FEATURES,
    analyze_arm_abduction,
    model_probabilities,
    model_threshold,
)
from ai.training.squat.promotion import (
    CHALLENGER_ALIAS,
    MAX_MODEL_MB,
    PREVIOUS_ALIAS,
    Check,
    check_metrics,
    check_people,
    per_person_table,
)
from coach_contracts.conventions import Exercise
from coach_contracts.mlflow_conventions import PRODUCTION_ALIAS, REGISTERED_MODEL, model_version_string

NAME = REGISTERED_MODEL[Exercise.ARM_ABDUCTION]
TASK = "M3.15"  # essais jugés comme le module décide (model.py --model ..., M3.15)
COUNT_COLUMNS = ["comptées", "manquées", "codes justes"]


def calibration_counts(
    models: dict[str, object], videos_dir: str | Path | None = None, ground_truth: str | Path | None = None
) -> pd.DataFrame:
    """Répétitions comptées, erreurs manquées (répétition annoncée correcte alors que la vidéo montre une erreur) et
    codes justes de chaque modèle (une ligne par nom de `models`) sur les vidéos de calibration du bras, comme
    analyze() : squelette extrait une fois par vidéo, puis module du bras avec chaque modèle et son seuil. Les vidéos
    de test ne sont jamais lues. FileNotFoundError si une vidéo manque."""
    from ai.core import analyze as analysis
    from ai.training.arm_abduction import real_videos

    truth = real_videos.load_ground_truth(ground_truth or real_videos.GROUND_TRUTH)
    counts = pd.DataFrame(0, index=list(models), columns=COUNT_COLUMNS)
    for row in truth[truth["group"] == "calibration"].to_dict("records"):
        path = video_path(videos_dir or default_videos_dir(), row["video"])
        if not path.is_file():
            raise FileNotFoundError(f"vidéo de calibration absente : {path}")
        points = analysis.pose_extractor()(str(path))
        fps = float(points.get("fps") or analysis.read_video_info(str(path)).fps)
        expected = row["error"] or CORRECT
        for name, model in models.items():
            announced = [
                rep.errors[0] if rep.errors else CORRECT
                for rep in analyze_arm_abduction(points["world"], points["image"], fps, model=model)
            ]
            counts.loc[name, "comptées"] += len(announced)
            counts.loc[name, "codes justes"] += sum(kind == expected for kind in announced)
            if expected != CORRECT:
                counts.loc[name, "manquées"] += sum(kind == CORRECT for kind in announced)
    return counts


def _summary(counts: pd.Series) -> str:
    return (
        f"{counts['manquées']} erreur(s) manquée(s) et {counts['codes justes']} code(s) juste(s) sur "
        f"{counts['comptées']} répétitions"
    )


def check_calibration(counts: pd.DataFrame | None) -> Check:
    """Contrôle 3, à partir de calibration_counts (lignes challenger et, s'il existe, champion) : pas plus
    d'erreurs manquées et pas moins de codes justes que le champion. Impossible sans répétition comptée."""
    if counts is None or "challenger" not in counts.index or counts.loc["challenger", "comptées"] == 0:
        return Check("calibration", None, "contrôle impossible : aucune répétition comptée sur la calibration")
    challenger = counts.loc["challenger"]
    if "champion" not in counts.index:
        return Check("calibration", True, f"challenger : {_summary(challenger)}, aucun champion")
    champion = counts.loc["champion"]
    passed = challenger["manquées"] <= champion["manquées"] and challenger["codes justes"] >= champion["codes justes"]
    return Check("calibration", bool(passed), f"challenger : {_summary(challenger)} ; champion : {_summary(champion)}")


def check_compatibility(version: str, size_mb: float) -> Check:
    """Contrôle 4 : la version se relit comme analyze() la relit (models:/<nom>/<version>), le module du bras s'en
    sert (classes, variables, une probabilité par classe) et son seuil rangé est lisible ; taille bornée."""
    import mlflow

    if size_mb > MAX_MODEL_MB:
        return Check("compatibility", False, f"modèle de {size_mb:.1f} Mo (au plus {MAX_MODEL_MB})")
    try:
        model = mlflow.sklearn.load_model(f"models:/{NAME}/{version}")  # comme ai.core.analyze
        foreign = sorted(set(map(str, model.classes_)) - set(CLASSES))
        absent = sorted(set(MODEL_FEATURES) - set(map(str, getattr(model, "feature_names_in_", []))))
        if foreign or absent:
            return Check("compatibility", False, f"classes inconnues {foreign}, variables absentes {absent[:3]}")
        columns = list(model_probabilities(model, pd.DataFrame([dict.fromkeys(MODEL_FEATURES, 0.0)])).columns)
        threshold = model_threshold(model)
    except Exception as error:  # noqa: BLE001 (toute erreur de lecture rend le modèle inutilisable)
        return Check("compatibility", False, f"modèle illisible par le module du bras : {error}")
    if columns != list(CLASSES):
        return Check("compatibility", False, "probabilités sans les classes du module")
    shown = f"{threshold}" if threshold is not None else f"{CONFIDENCE_THRESHOLD} (celui du module)"
    return Check("compatibility", True, f"relu comme analyze(), {size_mb:.1f} Mo, seuil de confiance {shown}")


def _measures(client, run_id: str | None, role: str):
    """Métriques et tableau per_person de l'essai d'un rôle (champion ou challenger), ou la raison qui empêche de
    s'en servir pour les contrôles 1 et 2 (essai absent, antérieur à M3.15 ou sans per_person.csv)."""
    if run_id is None:
        return None, None, None
    run = client.get_run(run_id)
    if run.data.tags.get("task") != TASK:
        return (
            None,
            None,
            (
                f"essai {role} {run_id} antérieur à {TASK} (pas jugé comme le module décide) : donner "
                "l'essai de model.py --model random_forest --mlflow avec --champion-run"
            ),
        )
    people = per_person_table(client, run_id)
    if people is None:
        return None, None, f"essai {role} {run_id} sans per_person.csv"
    return run.data.metrics, people, None


def _production(client) -> object | None:
    from mlflow.exceptions import MlflowException

    try:
        return client.get_model_version_by_alias(NAME, PRODUCTION_ALIAS)
    except MlflowException:
        return None


def run_gate(
    version: str,
    champion_run: str | None = None,
    force: bool = False,
    dry_run: bool = False,
    videos_dir: str | Path | None = None,
) -> tuple[bool, str, list[Check]]:
    """Les quatre contrôles de la version `version` contre le champion, puis la décision : accepted (promue),
    refused, forced (--force : tous les contrôles sauf la compatibilité peuvent échouer) ou dry-run (contrôles seuls,
    rien n'est noté ni déplacé). Rend (promue, décision, contrôles)."""
    import mlflow

    client = mlflow.MlflowClient()
    challenger = client.get_model_version(NAME, version)
    production = _production(client)
    champion_version = str(production.version) if production is not None else None
    if champion_version == str(version):
        raise ValueError(f"la version {version} est déjà en production")
    if challenger.run_id:
        measures, people, problem = _measures(client, challenger.run_id, "du challenger")
    else:
        measures, people, problem = None, None, f"version {version} enregistrée sans essai de model.py"
    reference = champion_run or (production.run_id if production is not None else None)
    champion_measures, champion_people, champion_problem = _measures(client, reference, "du champion")
    if problem or champion_problem:
        reason = problem or champion_problem
        checks = [Check("metrics", None, reason), Check("people", None, reason)]
    else:
        checks = [check_metrics(measures, champion_measures), check_people(people, champion_people)]
    try:
        models = {"challenger": mlflow.sklearn.load_model(f"models:/{NAME}/{version}")}
        if champion_version is not None:
            models["champion"] = mlflow.sklearn.load_model(f"models:/{NAME}/{champion_version}")
        checks.append(check_calibration(calibration_counts(models, videos_dir)))
    except (FileNotFoundError, OSError, ImportError, ValueError) as error:  # vidéo, MediaPipe ou modèle inutilisable
        checks.append(Check("calibration", None, f"contrôle impossible : {error}"))
    size = (
        client.get_run(challenger.run_id).data.metrics.get("model_size_mb", float("inf"))
        if challenger.run_id
        else float("inf")
    )  # version enregistrée hors d'un essai de model.py : taille inconnue
    checks.append(check_compatibility(str(version), size))
    accepted = all(check.passed for check in checks)
    forced = force and not accepted and checks[-1].passed
    decision = "dry-run" if dry_run else "forced" if forced else "accepted" if accepted else "refused"
    if dry_run:
        return False, decision, checks
    reason = "; ".join(f"{check.name} : {check.status} ({check.detail})" for check in checks)
    if champion_version is not None:
        reason += f" ; champion : {model_version_string(Exercise.ARM_ABDUCTION, int(champion_version))}"
    tags = {"gate": decision, "gate_reason": reason[:5000], **{f"check_{check.name}": check.status for check in checks}}
    for key, value in tags.items():
        client.set_model_version_tag(NAME, str(version), key, value)
    promoted = accepted or forced
    if promoted:
        if champion_version is not None:
            client.set_registered_model_alias(NAME, PREVIOUS_ALIAS, champion_version)
        client.set_registered_model_alias(NAME, PRODUCTION_ALIAS, str(version))
        client.delete_registered_model_alias(NAME, CHALLENGER_ALIAS)
    return promoted, decision, checks


def main(argv: list[str] | None = None) -> int:
    """Porte en ligne de commande : affiche chaque contrôle et la décision ; 0 si la version est promue (ou si
    --dry-run a pu tout contrôler), 1 sinon."""
    parser = argparse.ArgumentParser(description="Porte champion / challenger du bras (M3.15).")
    parser.add_argument("version", help="version de arm-abduction-classifier à juger (alias challenger)")
    parser.add_argument("--champion-run", default=None, help="essai MLflow de référence du champion (M3.15)")
    parser.add_argument("--videos", default=None, help="dossier videos_test (défaut : KINE_DATASETS/videos_test)")
    parser.add_argument("--force", action="store_true", help="promouvoir malgré les contrôles 1 à 3")
    parser.add_argument("--dry-run", action="store_true", help="contrôles seuls, sans rien noter ni déplacer")
    args = parser.parse_args(argv)
    promoted, decision, checks = run_gate(args.version, args.champion_run, args.force, args.dry_run, args.videos)
    for check in checks:
        print(f"{check.name:13s} {check.status:10s} {check.detail}")
    print(
        f"Décision : {decision}"
        + (
            f" : {model_version_string(Exercise.ARM_ABDUCTION, int(args.version))} passe en {PRODUCTION_ALIAS}"
            if promoted
            else ""
        )
    )
    return 0 if promoted or (args.dry_run and all(check.passed is not None for check in checks)) else 1


if __name__ == "__main__":
    sys.exit(main())
