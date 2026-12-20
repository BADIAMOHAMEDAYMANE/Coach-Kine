"""Comparaison des modèles du squat (propriétaire : M2), construite à partir des entraînements enregistrés dans MLflow.

Chaque modèle est d'abord entraîné par train.py --model <candidat> : un essai « training » avec ses mesures (une
personne de côté) et son modèle. Cette commande n'entraîne rien : elle prend, pour chaque candidat, son dernier
entraînement dans l'expérience squat-classifier, et crée un essai « model_comparison » qui cite les essais comparés
(tableau de synthèse, graphique, meilleur candidat). On ajoute ou refait un candidat sans refaire les autres.

Conditions identiques : seuls les entraînements faits avec le même jeu de données, la même règle de décision, le
même plafond de fausses alertes et le même nombre de variables sont comparés ; les autres sont écartés et signalés.
Chaque modèle est mesuré à son propre seuil, choisi sous ce plafond (train.own_threshold, M2.15) : le seuil dépend du
modèle, la synthèse le donne. Le commit Git de chaque entraînement figure dans la synthèse : s'ils diffèrent, la
comparaison le dit.

Lancement, depuis la racine du dépôt (quelques secondes) :
    python -m ai.training.squat.compare_models
    python -m ai.training.squat.compare_models --candidates random_forest,gradient_boosting --cap 0.20
"""

import argparse

import pandas as pd

from ai.exercises.squat import DECISION_RULE, RULES
from ai.training.squat.tracking import DATASET_TAG, experiment_run, log_tables
from ai.training.squat.train import FALSE_ALARM_CAP

TASK = "M2.11"  # même question que la section 6 du notebook M2.11 (quel modèle ?)
OLD_RULE = "plus_probable"  # règle des essais d'avant M2.15 (sans paramètre decision_rule)
SUMMARY_COLUMNS = ["f1_macro", "recall_incorrect", "false_alarms", "accuracy", *(f"f1_{code}" for code in RULES)]


def latest_trainings(
    client, experiment_id: str, cap: float = FALSE_ALARM_CAP, names: list[str] | None = None, rule: str = DECISION_RULE
) -> tuple[pd.DataFrame, list[str]]:
    """Dernier entraînement de chaque candidat (`names`, tous par défaut) fait dans les mêmes conditions : même jeu
    de données, même règle de décision (`rule`), même plafond de fausses alertes (`cap`) pour le seuil du modèle.
    Rend une ligne par candidat (essai, commit, seuil, mesures) et la liste des écartés, en clair."""
    runs = client.search_runs(
        [experiment_id], "tags.run_kind = 'training'", order_by=["attributes.start_time DESC"], max_results=500
    )
    rows, set_aside, features = {}, [], None
    for run in runs:
        name = run.data.tags.get("candidate", "random_forest")  # essais d'avant --model : le Random Forest
        if (names and name not in names) or name in rows:
            continue
        cap_used = run.data.params.get("false_alarm_cap")  # absent : seuil du module pour tous (avant le seuil propre)
        rule_used = run.data.params.get("decision_rule", OLD_RULE)
        problems = [
            text
            for text, bad in (
                (f"jeu {run.data.tags.get('dataset')}", run.data.tags.get("dataset") != DATASET_TAG),
                (f"règle {rule_used}", rule_used != rule),
                (
                    "seuil du module, pas le sien" if cap_used is None else f"plafond {cap_used}",
                    cap_used is None or abs(float(cap_used) - cap) > 1e-9,
                ),
                (
                    f"{run.data.params.get('features')} variables",
                    features and run.data.params.get("features") != features,
                ),
            )
            if bad
        ]
        if problems:
            set_aside.append(f"{name} ({run.info.run_id[:8]}) : {', '.join(problems)}")
            continue
        features = features or run.data.params.get("features")
        rows[name] = {
            "run_id": run.info.run_id,
            "git_commit": run.data.tags.get("git_commit", "inconnu")[:8],
            "git_dirty": run.data.tags.get("git_dirty", "inconnu"),
            "threshold": float(run.data.params["threshold"]),
            **{column: run.data.metrics.get(column) for column in SUMMARY_COLUMNS},
        }
    return pd.DataFrame.from_dict(rows, orient="index"), set_aside


def figure(summary: pd.DataFrame):
    """Trois petits graphiques côte à côte (F1 macro, erreurs repérées, fausses alertes), une barre par candidat,
    valeur écrite au bout de chaque barre : mêmes échelles 0–1, pas de couleur à décoder."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    titles = {
        "f1_macro": "F1 macro (plus haut = mieux)",
        "recall_incorrect": "Erreurs repérées (plus haut = mieux)",
        "false_alarms": "Fausses alertes (plus bas = mieux)",
    }
    fig, axes = plt.subplots(1, 3, figsize=(13, 0.6 * len(summary) + 1.6), sharey=True)
    for ax, (column, title) in zip(axes, titles.items(), strict=True):
        values = summary[column].astype(float)
        ax.barh(summary.index, values, color="#257de0", height=0.55)
        for row, value in enumerate(values):
            ax.text(value + 0.01, row, f"{value:.2f}", va="center", fontsize=9, color="#1f1f1f")
        ax.set_xlim(0, 1.1)
        ax.set_title(title, fontsize=10, loc="left", color="#1f1f1f")
        ax.tick_params(colors="#5c5c5c", labelsize=9)
        ax.grid(axis="x", color="#e5e5e5", linewidth=0.8)
        ax.set_axisbelow(True)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
    axes[0].invert_yaxis()
    fig.suptitle("Squat : candidats jugés une personne de côté (REHAB26)", fontsize=11, x=0.01, ha="left")
    fig.tight_layout()
    return fig


def run(
    cap: float = FALSE_ALARM_CAP, names: list[str] | None = None, tracking_uri: str | None = None
) -> tuple[str, pd.DataFrame, list[str]]:
    """Construit la comparaison à partir des entraînements et l'enregistre. Rend l'id de l'essai de comparaison, la
    synthèse (une ligne par candidat) et les entraînements écartés. ValueError s'il n'y a rien à comparer."""
    import mlflow

    with experiment_run("model_comparison", TASK, "comparaison-modeles", tracking_uri) as comparison:
        client = mlflow.MlflowClient()
        summary, set_aside = latest_trainings(client, comparison.info.experiment_id, cap, names)
        if summary.empty:
            raise ValueError(
                "aucun entraînement à comparer : lancer d'abord python -m ai.training.squat.train --model <candidat>"
            )
        best = str(summary["f1_macro"].astype(float).idxmax())
        commits = sorted(set(summary["git_commit"]))
        mlflow.log_params(
            {
                "decision_rule": DECISION_RULE,
                "false_alarm_cap": cap,
                "candidates": ",".join(summary.index),
                "compared_runs": ",".join(summary["run_id"]),
            }
        )
        mlflow.set_tags(
            {
                "best_candidate": best,
                "best_f1_macro": f"{float(summary.loc[best, 'f1_macro']):.3f}",
                "same_commit": str(len(commits) == 1).lower(),
                "set_aside": " ; ".join(set_aside)[:5000],
            }
        )
        log_tables({"synthese": summary})
        mlflow.log_figure(figure(summary), "comparaison.png")
    return comparison.info.run_id, summary, set_aside


def main(argv: list[str] | None = None) -> str:
    parser = argparse.ArgumentParser(
        description="Comparaison des modèles du squat, à partir des entraînements enregistrés dans MLflow."
    )
    parser.add_argument("--candidates", default=None, help="candidats séparés par des virgules (défaut : tous)")
    parser.add_argument(
        "--cap",
        type=float,
        default=FALSE_ALARM_CAP,
        help=f"plafond de fausses alertes des entraînements comparés (défaut : {FALSE_ALARM_CAP})",
    )
    args = parser.parse_args(argv)
    names = args.candidates.split(",") if args.candidates else None
    run_id, summary, set_aside = run(args.cap, names)
    print(summary.drop(columns="run_id").round(3).to_string())
    for line in set_aside:
        print("Écarté :", line)
    print(f"Essai MLflow : {run_id} ; meilleur F1 macro : {summary['f1_macro'].astype(float).idxmax()}")
    return run_id


if __name__ == "__main__":
    main()
