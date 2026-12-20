"""Porte champion / challenger du squat (propriétaire : M2) : quel modèle passe en production.

Le champion est la version de squat-classifier qui porte l'alias production (celle que charge analyze()). Une version
publiée par train.py --publish devient le challenger (alias challenger) et ne prend la place du champion que si elle
réussit les quatre contrôles :
1. mesures sur REHAB26 (une personne de côté) : au moins +GATE_MIN_F1_GAIN de F1 macro, au plus
   +GATE_MAX_FALSE_ALARM_RISE de fausses alertes. Le champion est rejugé avec la règle de décision et le seuil actuels
   du module (ses probabilités « une personne de côté » sont dans son essai, probabilities.csv) : les deux modèles
   sont comparés tels qu'ils serviraient aujourd'hui. Essai sans ce tableau (avant M2.15) : contrôles 1 et 2
   impossibles ; republier une fois le modèle en production (train --publish --force) pour en faire la référence ;
2. personnes : au plus MAX_PEOPLE_DOWN personne(s) où le F1 macro recule de plus de PERSON_DROP (un modèle meilleur en
   moyenne peut être nettement pire pour quelqu'un) ;
3. calibration : sur la vidéo de calibration (squats corrects), pas plus de fausses alertes que le champion ; les
   vidéos de test ne servent jamais ici (évaluation finale seulement) ;
4. compatibilité : candidat publiable, version relue comme analyze() la relit (mlflow.sklearn, models:/<nom>/<n>),
   classes et variables du module squat, modèle d'au plus MAX_MODEL_MB Mo (mémoire de la VM).
Avec cinq personnes, un écart plus petit que ces marges n'est pas significatif : à égalité, le champion reste.

Un contrôle impossible (vidéo ou modèle MediaPipe absent du poste) compte comme un échec : on ne promeut pas sans
savoir. --force passe outre les contrôles 1 à 3, jamais le 4 (un modèle illisible casserait l'application). La
décision et le résultat de chaque contrôle sont notés sur la version (tags gate, gate_reason, check_<nom>). Après une
promotion, l'ancien champion garde l'alias previous (retour en arrière : remettre production sur lui, puis
redémarrer le backend), et l'alias challenger est retiré.
"""

from collections.abc import Callable
from dataclasses import dataclass
from io import StringIO

import pandas as pd

from ai.exercises.squat import CLASSES, CORRECT, MODEL_FEATURES, classify, model_probabilities
from coach_contracts.conventions import Exercise
from coach_contracts.mlflow_conventions import PRODUCTION_ALIAS, REGISTERED_MODEL, model_version_string

GATE_MIN_F1_GAIN = 0.02
GATE_MAX_FALSE_ALARM_RISE = 0.02
PERSON_DROP = 0.05  # recul net pour une personne : F1 macro plus bas de plus de 0,05
MAX_PEOPLE_DOWN = 1  # au plus une personne sur cinq peut reculer nettement
MAX_MODEL_MB = 100  # le Random Forest de M2.12 pèse 18 Mo
CHALLENGER_ALIAS = "challenger"
PREVIOUS_ALIAS = "previous"
CHECKS = ("metrics", "people", "calibration", "compatibility")
NAME = REGISTERED_MODEL[Exercise.SQUAT]
TOLERANCE = 1e-9  # écarts d'arrondi des mesures


@dataclass(frozen=True)
class Check:
    """Résultat d'un contrôle : réussi, échoué, ou impossible (passed=None), et pourquoi, en clair."""

    name: str
    passed: bool | None
    detail: str

    @property
    def status(self) -> str:
        return {True: "pass", False: "fail", None: "impossible"}[self.passed]


def check_metrics(challenger: dict[str, float], champion: dict[str, float] | None) -> Check:
    """Contrôle 1 : mesures sur REHAB26, une personne de côté."""
    if champion is None:
        return Check("metrics", True, "aucun champion")
    gain = challenger["f1_macro"] - champion["f1_macro"]
    rise = challenger["false_alarms"] - champion["false_alarms"]
    passed = gain >= GATE_MIN_F1_GAIN - TOLERANCE and rise <= GATE_MAX_FALSE_ALARM_RISE + TOLERANCE
    return Check("metrics", passed, f"F1 macro {gain:+.3f} (au moins +{GATE_MIN_F1_GAIN}), fausses alertes "
                                    f"{rise:+.3f} (au plus +{GATE_MAX_FALSE_ALARM_RISE})")


def check_people(challenger: pd.DataFrame, champion: pd.DataFrame | None) -> Check:
    """Contrôle 2 : F1 macro de chaque personne (tableaux per_person des deux essais, index = personne)."""
    if champion is None:
        return Check("people", True, "aucun champion")
    drop = (champion["f1_macro"] - challenger["f1_macro"].reindex(champion.index)).dropna()
    down = sorted(drop[drop > PERSON_DROP + TOLERANCE].index)
    passed = len(down) <= MAX_PEOPLE_DOWN
    shown = ", ".join(f"{person} {-drop[person]:+.2f}" for person in down) or "aucune"
    return Check("people", passed, f"personnes en net recul (F1 plus bas de plus de {PERSON_DROP}) : {shown} "
                                   f"(au plus {MAX_PEOPLE_DOWN})")


def calibration_videos(videos_dir=None) -> list:
    """Chemins des vidéos de calibration dont tous les squats sont corrects (vérité terrain). Jamais de vidéo de
    test : elles ne servent qu'à l'évaluation finale."""
    from ai.core.real_videos import default_videos_dir, video_path
    from ai.training.squat.real_videos import load_ground_truth

    truth = load_ground_truth()
    correct = truth[(truth["group"] == "calibration") & (truth["error"].fillna("") == "")]
    return [video_path(videos_dir or default_videos_dir(), video) for video in correct["video"]]


def calibration_false_alarms(model, videos_dir=None) -> tuple[int, int]:
    """Répétitions signalées fausses par `model` sur les vidéos de calibration (calibration_videos), et nombre de
    répétitions comptées : (fausses alertes, total). Comme analyze() : extraction de pose, comptage et règle de
    décision du module (train.video_repetitions)."""
    from ai.training.squat import train

    flagged = total = 0
    for path in calibration_videos(videos_dir):
        reps = train.video_repetitions(model, path)
        flagged += int((reps["predicted"] != CORRECT).sum())
        total += len(reps)
    return flagged, total


def check_calibration(challenger_model, champion_model,
                      false_alarms: Callable[..., tuple[int, int]] | None = None) -> Check:
    """Contrôle 3 : pas plus de fausses alertes que le champion sur la calibration. Impossible si la vidéo ou le
    modèle MediaPipe manque sur ce poste. `false_alarms` : calibration_false_alarms par défaut, lue à l'appel."""
    false_alarms = false_alarms or calibration_false_alarms
    try:
        challenger, total = false_alarms(challenger_model)
        champion = false_alarms(champion_model)[0] if champion_model is not None else None
    except (FileNotFoundError, OSError, ImportError) as error:
        return Check("calibration", None, f"contrôle impossible sur ce poste : {error}")
    if total == 0:
        return Check("calibration", None, "contrôle impossible : aucune répétition comptée sur la calibration")
    if champion is None:
        return Check("calibration", True, f"{challenger} fausse(s) alerte(s) sur {total} squats, aucun champion")
    return Check("calibration", challenger <= champion,
                 f"{challenger} fausse(s) alerte(s) sur {total} squats corrects, champion : {champion}")


def check_compatibility(version: str, publishable: bool, size_mb: float) -> Check:
    """Contrôle 4 : la version se relit comme analyze() la relit, et le module squat sait s'en servir."""
    import mlflow

    if not publishable:
        return Check("compatibility", False, "candidat non publiable (pas un modèle scikit-learn lu par le module)")
    if size_mb > MAX_MODEL_MB:
        return Check("compatibility", False, f"modèle de {size_mb:.1f} Mo (au plus {MAX_MODEL_MB})")
    try:
        model = mlflow.sklearn.load_model(f"models:/{NAME}/{version}")  # comme ai.core.analyze
        unknown = set(map(str, model.classes_)) - set(CLASSES)
        missing = set(MODEL_FEATURES) - set(map(str, model.feature_names_in_))
        if unknown or missing:
            return Check("compatibility", False, f"classes inconnues {sorted(unknown)}, variables manquantes "
                                                 f"{sorted(missing)[:3]}")
        example = pd.DataFrame([[0.0] * len(MODEL_FEATURES)], columns=list(MODEL_FEATURES))
        probabilities = model_probabilities(model, example)
    except Exception as error:  # noqa: BLE001 (toute erreur de lecture rend le modèle inutilisable)
        return Check("compatibility", False, f"modèle illisible par le module : {error}")
    if list(probabilities.columns) != list(CLASSES):
        return Check("compatibility", False, "probabilités sans les classes du module")
    return Check("compatibility", True, f"relu comme analyze(), {size_mb:.1f} Mo")


def champion(client) -> tuple[str | None, str | None]:
    """Version qui porte l'alias production et id de son essai d'entraînement ; (None, None) s'il n'y en a pas."""
    from mlflow.exceptions import MlflowException

    try:
        version = client.get_model_version_by_alias(NAME, PRODUCTION_ALIAS)
    except MlflowException:
        return None, None
    return version.version, version.run_id


def champion_judged(run_id: str, table: pd.DataFrame) -> tuple[dict | None, pd.DataFrame | None, str]:
    """Mesures et tableau par personne du champion, rejugé avec la règle et le seuil actuels du module
    (squat.classify) à partir des probabilités « une personne de côté » de son essai. `table` : la table de
    l'entraînement en cours (dataset.feature_table). Rend (mesures, par personne, "") ou (None, None, raison)."""
    import mlflow

    from ai.training.squat import train

    try:
        text = mlflow.artifacts.load_text(f"runs:/{run_id}/probabilities.csv")
    except Exception:  # noqa: BLE001 (essai d'avant M2.15, sans ce tableau)
        return None, None, ("essai du champion sans probabilities.csv (avant M2.15) : republier une fois le modèle "
                            "en production (train --publish --force) pour en faire la référence")
    stored = pd.read_csv(StringIO(text), index_col=0)
    keys = list(train.PROBABILITY_KEYS)
    same = len(stored) == len(table) and stored[keys].astype(str).to_numpy().tolist() == \
        table[keys].astype(str).to_numpy().tolist()
    if not same:
        return None, None, "répétitions du champion différentes de celles de cet entraînement (autre jeu de données ?)"
    predicted = classify(stored[list(CLASSES)].set_axis(table.index))
    return train.summary(table, predicted), train.per_person(table, predicted), ""


def promote(logged, metrics: dict[str, float], people: pd.DataFrame, publishable: bool, table: pd.DataFrame,
            force: bool = False, calibration: Callable[..., tuple[int, int]] | None = None
            ) -> tuple[bool, str, list[Check]]:
    """La version publiée par train.log_run(publish=True) devient le challenger, passe les quatre contrôles et, si
    elle les réussit (ou avec `force`, sauf la compatibilité), devient le champion. `metrics` et `people` : mesures du
    challenger avec la règle actuelle ; `table` : table de l'entraînement, pour rejuger le champion. Rend la
    décision, sa raison et le résultat de chaque contrôle, aussi notés sur la version."""
    import mlflow

    client = mlflow.MlflowClient()
    version = str(logged.registered_model_version)
    client.set_registered_model_alias(NAME, CHALLENGER_ALIAS, version)
    champion_version, champion_run = champion(client)
    champion_metrics = champion_people = None
    missing = ""
    if champion_run:
        champion_metrics, champion_people, missing = champion_judged(champion_run, table)
    champion_model = mlflow.sklearn.load_model(f"models:/{NAME}/{champion_version}") if champion_version else None
    challenger_model = mlflow.sklearn.load_model(f"runs:/{logged.run_id}/model") if publishable else None
    checks = [
        Check("metrics", None, missing) if missing else check_metrics(metrics, champion_metrics),
        Check("people", None, missing) if missing else check_people(people, champion_people),
        check_calibration(challenger_model, champion_model, calibration) if publishable
        else Check("calibration", None, "candidat non publiable"),
        check_compatibility(version, publishable,
                            client.get_run(logged.run_id).data.metrics.get("model_size_mb", float("inf"))),
    ]
    failed = [check for check in checks if not check.passed]
    accepted = not failed
    forced = force and not accepted and checks[-1].passed
    reason = "; ".join(f"{check.name} : {check.status} ({check.detail})" for check in checks)
    if champion_version:
        reason += f" ; champion : {model_version_string(Exercise.SQUAT, int(champion_version))}"
    decision = "forced" if forced else "accepted" if accepted else "refused"
    client.set_model_version_tag(NAME, version, "gate", decision)
    client.set_model_version_tag(NAME, version, "gate_reason", reason[:5000])
    for check in checks:
        client.set_model_version_tag(NAME, version, f"check_{check.name}", check.status)
    if accepted or forced:
        if champion_version:
            client.set_registered_model_alias(NAME, PREVIOUS_ALIAS, champion_version)
        client.set_registered_model_alias(NAME, PRODUCTION_ALIAS, version)
        client.delete_registered_model_alias(NAME, CHALLENGER_ALIAS)
    return accepted or forced, decision, checks
