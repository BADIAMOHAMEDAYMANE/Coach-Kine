"""Données fabriquées pour exercer la chaîne d'entraînement continu sans REHAB26 (propriétaire : M2).

Les exécuteurs de GitHub n'ont ni REHAB26, ni la vidéo de calibration, ni le modèle MediaPipe : pour que la chaîne
(retrain.py --synthetic) tourne de bout en bout dans la CI, ce fichier fabrique ce qui manque, avec les mêmes
colonnes que dataset.feature_table et la même signature que le compteur de fausses alertes de la porte. Les chiffres
obtenus n'ont aucune valeur : seule la mécanique est réelle (évaluation par participant, seuil, essai MLflow,
publication, porte, alias). Jamais pour un modèle destiné à la production : retrain.py refuse ce mode hors d'un
registre local.
"""

from collections.abc import Callable

import numpy as np
import pandas as pd

from ai.exercises.squat import CLASSES, CORRECT, MODEL_FEATURES, classify, model_probabilities, model_threshold
from ai.training.squat.counting import rules_summary
from ai.training.squat.dataset import KEY_VARIABLES

PEOPLE = ("s1", "s2", "s3", "s4", "s5")  # cinq personnes, comme REHAB26 : la porte juge personne par personne
SHIFT = 3.0  # décalage de la variable de référence d'une erreur (en écarts types du bruit)
DATA_TAG = "synthétique (retrain --synthetic)"


def synthetic_table(per_class: int = 6, seed: int = 0) -> pd.DataFrame:
    """Une ligne par répétition, colonnes de dataset.feature_table : clés (séquence, personne, caméra), angle de vue,
    classe et codes C5, 55 variables de bruit ; pour une erreur, sa variable de référence (dataset.KEY_VARIABLES)
    est décalée de SHIFT. Même graine, même table : la porte peut rejuger le champion sur les mêmes répétitions."""
    rng = np.random.default_rng(seed)
    rows = []
    for person in PEOPLE:
        for label in CLASSES:
            for _ in range(per_class):
                row = dict(zip(MODEL_FEATURES, rng.normal(size=len(MODEL_FEATURES)), strict=True))
                if label != CORRECT:
                    row[KEY_VARIABLES[label]] += SHIFT
                rows.append(
                    {
                        "seq": len(rows) // 3,
                        "person": person,
                        "cam": len(rows) % 3,
                        "view_angle": float(round(rng.uniform(0, 90))),
                        "type": label,
                        "errors": [] if label == CORRECT else [label],
                        **row,
                    }
                )
    return pd.DataFrame(rows)


def synthetic_rules(table: pd.DataFrame) -> dict[str, float]:
    """Mesures de la baseline par règles sur la table : les règles du module (squat.rule_errors) appliquées à chaque
    répétition, comparées aux vrais codes."""
    from ai.exercises.squat import rule_errors

    predicted = pd.Series([rule_errors(row) for row in table[list(MODEL_FEATURES)].to_dict("records")])
    return rules_summary(table["errors"].reset_index(drop=True), predicted)


def synthetic_calibration(count: int = 30, seed: int = 1) -> Callable[..., tuple[int, int]]:
    """Compteur de fausses alertes pour le contrôle 3 de la porte, à la place des vidéos de calibration : `count`
    répétitions correctes fabriquées (autre graine que la table), classées comme le module (classify au seuil du
    modèle). Rend une fonction model -> (fausses alertes, total), la signature de
    promotion.calibration_false_alarms."""
    rng = np.random.default_rng(seed)
    correct = pd.DataFrame(rng.normal(size=(count, len(MODEL_FEATURES))), columns=list(MODEL_FEATURES))

    def false_alarms(model, videos_dir=None) -> tuple[int, int]:
        predicted = classify(model_probabilities(model, correct), model_threshold(model))
        return int((predicted != CORRECT).sum()), count

    return false_alarms
