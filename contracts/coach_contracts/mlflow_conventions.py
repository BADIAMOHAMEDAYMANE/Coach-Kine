"""C8 — Conventions MLflow communes aux deux membres IA.

Respecter ces noms permet de comparer les modèles squat et bras, et au module d'analyse
de charger la bonne version sans connaître les détails de l'entraînement.
"""

from .conventions import Exercise

# Une expérience et un modèle enregistré par exercice
EXPERIMENT = {Exercise.SQUAT: "squat-classifier", Exercise.ARM_ABDUCTION: "arm-abduction-classifier"}
REGISTERED_MODEL = EXPERIMENT

# Alias de la version utilisée par l'application
PRODUCTION_ALIAS = "production"

# Métriques obligatoires à chaque entraînement (plus une métrique f1_<CODE> par code d'erreur)
REQUIRED_METRICS = ("f1_macro", "recall_incorrect", "rep_count_mae")

# Tags obligatoires
REQUIRED_TAGS = ("owner", "dataset", "split")
SPLIT_TAG_VALUE = "group_kfold_participant"


def model_version_string(exercise: Exercise, version: int) -> str:
    """Valeur à écrire dans AnalysisResult.model_version, ex. 'squat-classifier@3'."""
    return f"{REGISTERED_MODEL[exercise]}@{version}"
