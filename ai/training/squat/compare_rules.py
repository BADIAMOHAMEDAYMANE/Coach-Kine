"""Règles de décision du squat (propriétaire : M2), comparées et enregistrées dans MLflow (essai « rule_comparison »).

Le modèle donne une probabilité par classe ; une règle de décision en tire l'étiquette de la répétition (M3.14, avec
M3). Deux règles, chacune sur toute la plage de son seuil :
- « actuelle » (squat.classify) : l'erreur la plus probable si sa probabilité dépasse le seuil et celle de CORRECT ;
- « p_correct » : l'erreur la plus probable dès que la probabilité de CORRECT passe sous le seuil.
Probabilités : modèle de M2.11 (Random Forest, réglages de train.PARAM_GRID), chaque personne jugée par un modèle qui
ne l'a jamais vue. Le seuil retenu pour le module se choisit sur la vidéo de calibration (M2.15), pas ici.

Dans MLflow, un essai : courbes en CSV, graphique « erreurs repérées en fonction des fausses alertes », et pour
chaque règle ses mesures à chaque seuil (métriques <règle>_<mesure>, avec le seuil × 100 comme étape : l'interface
de DagsHub les trace en fonction du seuil).

Lancement, depuis la racine du dépôt (≈ 3 min ; jeu en argument, sinon KINE_DATASETS ou ../datasets) :
    python -m ai.training.squat.compare_rules
"""

import argparse
import os

import numpy as np
import pandas as pd

from ai.exercises.squat import CORRECT, classify
from ai.training.squat import train
from ai.training.squat.tracking import REPO, experiment_run, log_tables

TASK = "M3.14"
CURVE_COLUMNS = ["f1_macro", "recall_incorrect", "false_alarms", "accuracy"]
THRESHOLDS = {"actuelle": np.round(np.arange(0.0, 0.95, 0.05), 2),
              "p_correct": np.round(np.arange(0.05, 1.0, 0.05), 2)}
COLORS = {"actuelle": "#257de0", "p_correct": "#f47230"}  # palette validée (contraste : étiquettes directes)
MARKERS = {"actuelle": "o", "p_correct": "s"}
# Nom de chaque courbe : près du point aux fausses alertes données, du côté où l'autre courbe ne passe pas
LABELS_AT = {"actuelle": (0.28, (10, -14)), "p_correct": (0.49, (-20, 10))}


def on_correct(probabilities: pd.DataFrame, threshold: float) -> pd.Series:
    """Règle « p_correct » : l'erreur la plus probable dès que P(CORRECT) < `threshold`, sinon CORRECT."""
    errors = probabilities.drop(columns=CORRECT)
    return errors.idxmax(axis=1).where(probabilities[CORRECT] < threshold, CORRECT)


RULES_OF_DECISION = {"actuelle": classify, "p_correct": on_correct}


def curves(table: pd.DataFrame, probabilities: pd.DataFrame) -> pd.DataFrame:
    """Mesures de chaque règle à chacun de ses seuils (une ligne par règle et par seuil)."""
    rows = [{"rule": rule, "threshold": float(t), **train.summary(table, decide(probabilities, float(t)))}
            for rule, decide in RULES_OF_DECISION.items() for t in THRESHOLDS[rule]]
    return pd.DataFrame(rows)


def at_equal_false_alarms(table: pd.DataFrame) -> pd.DataFrame:
    """Pour chaque seuil de la règle actuelle, le seuil de « p_correct » aux fausses alertes les plus proches : ce
    que chaque règle repère pour (à peu près) le même nombre de fausses alertes."""
    current, other = table[table["rule"] == "actuelle"], table[table["rule"] == "p_correct"]
    rows = []
    for _, row in current.iterrows():
        match = other.iloc[int((other["false_alarms"] - row["false_alarms"]).abs().argmin())]
        rows.append({"actuelle_seuil": row["threshold"], "actuelle_fausses_alertes": row["false_alarms"],
                     "actuelle_reperees": row["recall_incorrect"], "actuelle_f1": row["f1_macro"],
                     "p_correct_seuil": match["threshold"], "p_correct_fausses_alertes": match["false_alarms"],
                     "p_correct_reperees": match["recall_incorrect"], "p_correct_f1": match["f1_macro"]})
    return pd.DataFrame(rows)


def figure(table: pd.DataFrame):
    """Erreurs repérées (y) en fonction des fausses alertes (x), une courbe par règle, nommée au bout de la courbe :
    plus haut et plus à gauche = mieux."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(7.5, 5))
    for rule, group in table.groupby("rule", sort=False):
        group = group.sort_values("false_alarms")
        ax.plot(group["false_alarms"], group["recall_incorrect"], color=COLORS[rule], linewidth=2,
                marker=MARKERS[rule], markersize=5)
        near, offset = LABELS_AT[rule]
        point = group.iloc[int((group["false_alarms"] - near).abs().argmin())]
        ax.annotate(f"règle {rule}", (point["false_alarms"], point["recall_incorrect"]), xytext=offset,
                    textcoords="offset points", fontsize=9, color="#1f1f1f")
    ax.set_xlabel("Fausses alertes (squats corrects signalés faux)", fontsize=9, color="#5c5c5c")
    ax.set_ylabel("Erreurs repérées (rappel des incorrects)", fontsize=9, color="#5c5c5c")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1.02)
    ax.grid(color="#e5e5e5", linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(colors="#5c5c5c", labelsize=9)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.set_title("Squat : règles de décision, chaque personne jugée sans elle (REHAB26)\n"
                 "plus haut et plus à gauche = mieux", fontsize=10, loc="left", color="#1f1f1f")
    fig.tight_layout()
    return fig


def run(table: pd.DataFrame, probabilities: pd.DataFrame, tracking_uri: str | None = None) -> tuple[str, pd.DataFrame]:
    """Calcule les courbes des deux règles et enregistre l'essai. Rend son id et les courbes."""
    import time

    import mlflow
    from mlflow.entities import Metric

    measured = curves(table, probabilities)
    with experiment_run("rule_comparison", TASK, "regles-de-decision", tracking_uri,
                        tags={"model_type": "RandomForestClassifier"}) as run_info:
        mlflow.log_params({"rules": ",".join(RULES_OF_DECISION), "rows": len(table),
                           "people": table["person"].nunique()})
        now = int(time.time() * 1000)
        points = [Metric(f"{row['rule']}_{name}", float(row[name]), now, int(round(row["threshold"] * 100)))
                  for _, row in measured.iterrows() for name in CURVE_COLUMNS]
        mlflow.MlflowClient().log_batch(run_info.info.run_id, metrics=points)  # une seule requête au serveur
        log_tables({"courbes": measured.set_index(["rule", "threshold"]),
                    "a_fausses_alertes_egales": at_equal_false_alarms(measured)})
        mlflow.log_figure(figure(measured), "regles.png")
    return run_info.info.run_id, measured


def main(argv: list[str] | None = None) -> str:
    """Probabilités une personne de côté (modèle de M2.11), puis comparaison des deux règles."""
    parser = argparse.ArgumentParser(description="Règles de décision du squat, comparées et enregistrées dans MLflow.")
    parser.add_argument("datasets", nargs="?", default=None, help="dossier des jeux (défaut : KINE_DATASETS)")
    args = parser.parse_args(argv)
    datasets_dir = args.datasets or os.environ.get("KINE_DATASETS") or REPO.parent / "datasets"

    from ai.training.squat.dataset import feature_table

    table = feature_table(datasets_dir)
    run_id, measured = run(table, train.cross_validate(table).probabilities)
    print(at_equal_false_alarms(measured).round(3).to_string(index=False))
    print(f"Essai MLflow : {run_id}")
    return run_id


if __name__ == "__main__":
    main()
