"""Porte champion / challenger : contrôles communs aux exercices (M2 pour le squat, M3 pour le bras).

Un nouveau modèle (le challenger) ne remplace celui en production (le champion) que s'il réussit des contrôles. Ceux
de ce fichier ne dépendent pas de l'exercice : ils comparent des mesures déjà calculées, une personne de côté
(REHAB26). Aussi communs : les alias du registre, la taille maximale d'un modèle et la lecture du tableau par
personne d'un essai (per_person_table). Chaque exercice garde dans son dossier ce qui lui est propre : sa règle de
décision, sa vidéo de calibration, la relecture de son modèle et l'enchaînement des contrôles (squat :
ai/training/squat/promotion.py).

Avec cinq personnes, un écart plus petit que ces marges n'est pas significatif : à égalité, le champion reste.
"""

from dataclasses import dataclass
from io import StringIO

import pandas as pd

CHALLENGER_ALIAS = "challenger"  # version publiée, en attente de la porte
PREVIOUS_ALIAS = "previous"  # ancien champion, pour un retour en arrière
MAX_MODEL_MB = 100  # mémoire de la VM ; le Random Forest du squat pèse 18 Mo
GATE_MIN_F1_GAIN = 0.02  # le challenger gagne au moins 0,02 de F1 macro
GATE_MAX_FALSE_ALARM_RISE = 0.02  # … sans plus de 0,02 de fausses alertes en plus
PERSON_DROP = 0.05  # recul net pour une personne : F1 macro plus bas de plus de 0,05
MAX_PEOPLE_DOWN = 1  # au plus une personne sur cinq peut reculer nettement
TOLERANCE = 1e-9  # écarts d'arrondi des mesures


@dataclass(frozen=True)
class Check:
    """Résultat d'un contrôle : réussi, échoué, ou impossible (passed=None), et pourquoi, en clair. Un contrôle
    impossible compte comme un échec : on ne promeut pas sans savoir."""

    name: str
    passed: bool | None
    detail: str

    @property
    def status(self) -> str:
        return {True: "pass", False: "fail", None: "impossible"}[self.passed]


def check_metrics(challenger: dict[str, float], champion: dict[str, float] | None) -> Check:
    """Mesures une personne de côté (clés f1_macro et false_alarms) : au moins +GATE_MIN_F1_GAIN de F1 macro, au plus
    +GATE_MAX_FALSE_ALARM_RISE de fausses alertes. Sans champion (`None`) : réussi."""
    if champion is None:
        return Check("metrics", True, "aucun champion")
    gain = challenger["f1_macro"] - champion["f1_macro"]
    rise = challenger["false_alarms"] - champion["false_alarms"]
    passed = gain >= GATE_MIN_F1_GAIN - TOLERANCE and rise <= GATE_MAX_FALSE_ALARM_RISE + TOLERANCE
    return Check("metrics", passed, f"F1 macro {gain:+.3f} (au moins +{GATE_MIN_F1_GAIN}), fausses alertes "
                                    f"{rise:+.3f} (au plus +{GATE_MAX_FALSE_ALARM_RISE})")


def check_people(challenger: pd.DataFrame, champion: pd.DataFrame | None) -> Check:
    """F1 macro de chaque personne (tableaux une ligne par personne, colonne f1_macro) : au plus MAX_PEOPLE_DOWN
    personne(s) où le challenger recule de plus de PERSON_DROP. Un modèle meilleur en moyenne peut être nettement
    pire pour quelqu'un. Sans champion (`None`) : réussi."""
    if champion is None:
        return Check("people", True, "aucun champion")
    drop = (champion["f1_macro"] - challenger["f1_macro"].reindex(champion.index)).dropna()
    down = sorted(drop[drop > PERSON_DROP + TOLERANCE].index)
    passed = len(down) <= MAX_PEOPLE_DOWN
    shown = ", ".join(f"{person} {-drop[person]:+.2f}" for person in down) or "aucune"
    return Check("people", passed, f"personnes en net recul (F1 plus bas de plus de {PERSON_DROP}) : {shown} "
                                   f"(au plus {MAX_PEOPLE_DOWN})")


def per_person_table(client, run_id: str) -> pd.DataFrame | None:
    """Tableau per_person.csv d'un essai d'entraînement (index = personne), None s'il n'existe pas. `client` :
    MlflowClient (non utilisé, gardé pour l'appel de la porte du bras)."""
    import mlflow

    try:
        text = mlflow.artifacts.load_text(f"runs:/{run_id}/per_person.csv")
    except Exception:  # noqa: BLE001 (essai sans ce tableau)
        return None
    return pd.read_csv(StringIO(text), index_col=0)
