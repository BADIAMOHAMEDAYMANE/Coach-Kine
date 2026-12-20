"""Modèles candidats du squat (propriétaire : M2) : ce que train.py --model peut entraîner.

Chaque candidat a une petite grille de réglages (4 points), choisis comme ceux du Random Forest (validation imbriquée,
une personne de côté). « publiable » : un modèle scikit-learn que le module squat sait lire tel quel (predict_proba,
classes_ avec les noms des classes, feature_names_in_) et qu'analyze() charge avec mlflow.sklearn ; seul un candidat
publiable peut passer par la porte champion / challenger (train.py --publish). XGBoost n'est pas publiable : il ne
connaît que des classes numérotées (EncodedXGBoost les traduit pour l'évaluation) et sa bibliothèque n'est pas dans
l'image du backend ; il est un candidat seulement s'il est installé (pip install xgboost, pour l'essai).
"""

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.utils.class_weight import compute_sample_weight

SEED = 0
DEFAULT = "random_forest"  # modèle publié en M2.12 (squat-classifier@1)


def make_gradient_boosting(**params) -> HistGradientBoostingClassifier:
    """Gradient boosting de scikit-learn (arbres construits l'un après l'autre) : valeurs manquantes acceptées."""
    return HistGradientBoostingClassifier(class_weight="balanced", random_state=SEED, **params)


def make_logistic_regression(C: float = 1.0):  # noqa: N803 (nom du paramètre de scikit-learn)
    """Régression logistique : valeurs manquantes remplacées par la moyenne, variables mises à la même échelle."""
    return make_pipeline(
        SimpleImputer(), StandardScaler(), LogisticRegression(C=C, class_weight="balanced", max_iter=3000)
    )


class EncodedXGBoost(ClassifierMixin, BaseEstimator):
    """XGBoost avec les noms de classes du squat : XGBoost n'accepte que des classes numérotées (0 à 5), les mesures
    attendent les noms (CORRECT, codes C5). Classes pondérées comme les autres candidats."""

    def __init__(self, max_depth: int = 6, learning_rate: float = 0.1, n_estimators: int = 300):
        self.max_depth = max_depth
        self.learning_rate = learning_rate
        self.n_estimators = n_estimators

    def fit(self, features: pd.DataFrame, labels: pd.Series):
        from xgboost import XGBClassifier

        self.encoder_ = LabelEncoder().fit(labels)
        self.classes_ = self.encoder_.classes_
        self.feature_names_in_ = np.asarray(features.columns, dtype=object)
        self.model_ = XGBClassifier(
            max_depth=self.max_depth,
            learning_rate=self.learning_rate,
            n_estimators=self.n_estimators,
            tree_method="hist",
            random_state=SEED,
            n_jobs=-1,
        )
        self.model_.fit(
            features, self.encoder_.transform(labels), sample_weight=compute_sample_weight("balanced", labels)
        )
        return self

    def predict_proba(self, features: pd.DataFrame) -> np.ndarray:
        return self.model_.predict_proba(features)

    def predict(self, features: pd.DataFrame) -> np.ndarray:
        return self.classes_[np.argmax(self.predict_proba(features), axis=1)]


@dataclass(frozen=True)
class Candidate:
    """Un modèle candidat : `factory(**params)` le construit, `grid` liste les réglages essayés. Pour le Random
    Forest, None : train.make_model et train.PARAM_GRID, ceux du modèle publié en M2.12."""

    name: str
    model_type: str
    factory: Callable[..., object] | None
    grid: dict[str, tuple] | None
    publishable: bool


def candidates() -> dict[str, Candidate]:
    """Les candidats, chacun avec une grille de 4 réglages. XGBoost seulement s'il est installé."""
    found = {
        "random_forest": Candidate("random_forest", "RandomForestClassifier", None, None, True),
        "gradient_boosting": Candidate(
            "gradient_boosting",
            "HistGradientBoostingClassifier",
            make_gradient_boosting,
            {"learning_rate": (0.05, 0.1), "max_leaf_nodes": (15, 31)},
            True,
        ),
        "logistic_regression": Candidate(
            "logistic_regression", "LogisticRegression", make_logistic_regression, {"C": (0.03, 0.1, 0.3, 1.0)}, True
        ),
    }
    try:
        import xgboost  # noqa: F401
    except ImportError:
        return found
    found["xgboost"] = Candidate(
        "xgboost", "XGBClassifier", EncodedXGBoost, {"max_depth": (3, 6), "learning_rate": (0.05, 0.1)}, False
    )
    return found
