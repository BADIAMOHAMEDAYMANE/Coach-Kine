"""Modèles en production : se chargent-ils, et sont-ils assez bons ? (M1.35, propriétaire : M1)

Pour chaque exercice, la version @production du registre MLflow désigné par MLFLOW_TRACKING_URI doit :
- se charger comme dans l'API (ai.core.analyze.production_model) ; sinon l'IA applique ses règles sans le signaler ;
- avoir un f1_macro (métrique obligatoire de C8) au moins égal au plancher de l'exercice (MIN_F1_MACRO).
Code de sortie 1 sinon. Lancé deux fois :
- par le job « model » de la CI, avant le déploiement ;
- par le job « deploy », sur la VM, dans le conteneur de l'API quand AI_MODE=local. infra/ n'est pas copié dans
  l'image : le script passe par l'entrée standard, depuis /opt/coach-kine :
    docker compose -f infra/docker-compose.prod.yml --env-file .env exec -T backend python - < infra/ci/check_models.py
En local, depuis la racine du dépôt :
    PYTHONPATH=contracts:. MLFLOW_TRACKING_URI=<adresse du registre> python infra/ci/check_models.py
"""

import logging
import os
import sys
from collections.abc import Callable

from ai.core.analyze import TRACKING_ENV, production_model
from coach_contracts.conventions import Exercise
from coach_contracts.mlflow_conventions import PRODUCTION_ALIAS, REGISTERED_MODEL

# Plancher absolu de F1 macro par exercice. Il s'ajoute à la porte champion / challenger (ai/training/gate.py), qui
# compare chaque nouvelle version à la précédente. Provisoire (2026-12-20) : un peu sous les versions @1 en production
# (squat 0,429 ; bras 0,442), à confirmer avec M2 (squat) et M3 (bras).
MIN_F1_MACRO = {Exercise.SQUAT: 0.40, Exercise.ARM_ABDUCTION: 0.40}

Loader = Callable[[Exercise], tuple[object | None, str | None]]
F1Reader = Callable[[Exercise], float | None]


def production_f1(exercise: Exercise) -> float | None:
    """f1_macro de l'entraînement qui a produit la version @production ; None si la métrique manque."""
    import mlflow  # import local : seulement quand un registre est désigné

    client = mlflow.MlflowClient()
    version = client.get_model_version_by_alias(REGISTERED_MODEL[exercise], PRODUCTION_ALIAS)
    return client.get_run(version.run_id).data.metrics.get("f1_macro")


def check_exercise(exercise: Exercise, load: Loader | None = None, read_f1: F1Reader | None = None) -> list[str]:
    """Problèmes du modèle en production de l'exercice ; liste vide si tout va bien. load et read_f1 : pour les tests,
    à la place du registre."""
    load = load or production_model
    read_f1 = read_f1 or production_f1
    model, version = load(exercise)
    if model is None:
        return [f"{REGISTERED_MODEL[exercise]}@{PRODUCTION_ALIAS} ne se charge pas : l'IA appliquerait ses règles"]
    f1 = read_f1(exercise)
    floor = MIN_F1_MACRO[exercise]
    if f1 is None:
        return [f"{version} : métrique f1_macro absente de son entraînement (C8)"]
    if f1 < floor:
        return [f"{version} : f1_macro {f1:.3f} sous le plancher {floor:.2f}"]
    return []


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s : %(message)s")
    if not os.environ.get(TRACKING_ENV, "").strip():
        print(
            f"ÉCHEC  {TRACKING_ENV} vide. CI : variable du dépôt GitHub (Settings > Secrets and variables > "
            "Actions > Variables) ; VM : .env",
            file=sys.stderr,
        )
        return 1
    failures = 0
    for exercise in Exercise:
        problems = check_exercise(exercise)
        for problem in problems:
            print(f"ÉCHEC  {exercise.value} : {problem}")
        if not problems:
            print(f"ok     {exercise.value} : modèle chargé, f1_macro au-dessus de {MIN_F1_MACRO[exercise]:.2f}")
        failures += len(problems)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
