"""Règle de décision et seuil de confiance du squat (propriétaire : M2), choisis et enregistrés dans MLflow (essai
« rule_comparison »).

Le modèle donne une probabilité par classe ; une règle de décision en tire l'étiquette de la répétition (M3.14, avec
M3 : chaque exercice garde la sienne). Deux règles, chacune sur toute la plage de son seuil :
- « plus_probable » (règle du squat jusqu'à M2.15) : l'erreur la plus probable si sa probabilité dépasse le seuil et
  celle de CORRECT ;
- « p_correct » (squat.classify depuis M2.15) : l'erreur la plus probable dès que la probabilité de CORRECT passe sous
  le seuil.
Probabilités : celles d'un modèle de candidates.py (--model, le Random Forest de M2.11 par défaut), chaque personne
jugée par un modèle qui ne l'a jamais vue (REHAB26). Le seuil dépend du modèle (chacun place P(CORRECT) à sa façon) :
le critère commun est le plafond de fausses alertes. Chaque modèle est donc jugé à son propre seuil sous ce plafond :
train.py le choisit de la même façon (train.own_threshold) et le pose sur le modèle publié, que le module relit.

Choix du seuil (M2.15) : pour la règle p_correct, le seuil qui repère le plus d'erreurs avec au plus FALSE_ALARM_CAP de
fausses alertes (choose, sur la grille train.THRESHOLDS : pas de 0,05, et de 0,01 en bas de la grille). Cette commande
montre pourquoi ce seuil (courbes des deux règles) et le vérifie sur la vidéo de calibration p1 (squats corrects :
aucune fausse alerte attendue), jamais sur les vidéos de test. Aucun seuil sous le plafond : l'essai est enregistré
quand même (tag chosen_threshold « aucun », pas de calibration).

Dans MLflow, un essai : courbes (CSV), graphique « erreurs repérées en fonction des fausses alertes » avec le point
retenu, mesures de chaque règle à chaque seuil (métriques <règle>_<mesure>, seuil × 100 en étape : l'interface les
trace en fonction du seuil), seuil retenu (tag chosen_threshold, métriques chosen_*) et résultat sur la calibration.

Lancement, depuis la racine du dépôt (≈ 5 min ; jeu en argument, sinon KINE_DATASETS ou ../datasets) :
    python -m ai.training.squat.compare_rules
    python -m ai.training.squat.compare_rules --cap 0.20 --video chemin/vers/p1_4k.mp4
    python -m ai.training.squat.compare_rules --model gradient_boosting   # seuil de ce modèle (≈ 15 min)
"""

import argparse
import os
from collections.abc import Sequence
from pathlib import Path

import numpy as np
import pandas as pd

from ai.exercises.squat import CONFIDENCE_THRESHOLD, CORRECT, DECISION_RULE, classify
from ai.training.squat import train
from ai.training.squat.candidates import DEFAULT, Candidate, candidates
from ai.training.squat.tracking import REPO, experiment_run, log_tables

TASK = "M2.15"
FALSE_ALARM_CAP = train.FALSE_ALARM_CAP  # au plus 15 % de squats corrects signalés faux (niveau des règles, M2.8)
CURVE_COLUMNS = ["f1_macro", "recall_incorrect", "false_alarms", "accuracy"]
THRESHOLDS = {
    "plus_probable": np.round(np.arange(0.0, 0.95, 0.05), 2),
    "p_correct": train.THRESHOLDS,
}  # même grille que le seuil posé sur le modèle par train.py
COLORS = {"plus_probable": "#257de0", "p_correct": "#f47230"}  # palette validée (contraste : étiquettes directes)
MARKERS = {"plus_probable": "o", "p_correct": "s"}
# Nom de chaque courbe : près du point aux fausses alertes données, du côté où l'autre courbe ne passe pas
LABELS_AT = {"plus_probable": (0.28, (10, -14)), "p_correct": (0.49, (-20, 10))}


def most_probable(probabilities: pd.DataFrame, threshold: float) -> pd.Series:
    """Règle « plus_probable » (squat jusqu'à M2.15) : l'erreur la plus probable si sa probabilité dépasse
    `threshold` et celle de CORRECT, sinon CORRECT. threshold = 0 : classe la plus probable."""
    errors = probabilities.drop(columns=CORRECT)
    best, confidence = errors.idxmax(axis=1), errors.max(axis=1)
    return best.where((confidence > threshold) & (confidence > probabilities[CORRECT]), CORRECT)


RULES_OF_DECISION = {"plus_probable": most_probable, "p_correct": classify}


def curves(table: pd.DataFrame, probabilities: pd.DataFrame) -> pd.DataFrame:
    """Mesures de chaque règle à chacun de ses seuils (une ligne par règle et par seuil)."""
    rows = [
        {"rule": rule, "threshold": float(t), **train.summary(table, decide(probabilities, float(t)))}
        for rule, decide in RULES_OF_DECISION.items()
        for t in THRESHOLDS[rule]
    ]
    return pd.DataFrame(rows)


def choose(measured: pd.DataFrame, cap: float = FALSE_ALARM_CAP, rule: str = DECISION_RULE) -> pd.Series:
    """Point retenu pour `rule` : le seuil qui repère le plus d'erreurs avec au plus `cap` de fausses alertes (à
    égalité, le moins de fausses alertes). ValueError si aucun seuil ne tient sous le plafond."""
    chosen = train.choose_threshold(measured[measured["rule"] == rule], cap)  # même choix que train.own_threshold
    if chosen is None:
        raise ValueError(f"aucun seuil de la règle {rule} ne tient sous {cap:.0%} de fausses alertes")
    return chosen


def at_equal_false_alarms(table: pd.DataFrame) -> pd.DataFrame:
    """Pour chaque seuil de l'ancienne règle, le seuil de « p_correct » aux fausses alertes les plus proches : ce
    que chaque règle repère pour (à peu près) le même nombre de fausses alertes."""
    old, new = table[table["rule"] == "plus_probable"], table[table["rule"] == "p_correct"]
    rows = []
    for _, row in old.iterrows():
        match = new.iloc[int((new["false_alarms"] - row["false_alarms"]).abs().argmin())]
        rows.append(
            {
                "plus_probable_seuil": row["threshold"],
                "plus_probable_fausses_alertes": row["false_alarms"],
                "plus_probable_reperees": row["recall_incorrect"],
                "plus_probable_f1": row["f1_macro"],
                "p_correct_seuil": match["threshold"],
                "p_correct_fausses_alertes": match["false_alarms"],
                "p_correct_reperees": match["recall_incorrect"],
                "p_correct_f1": match["f1_macro"],
            }
        )
    return pd.DataFrame(rows)


def calibration(model, threshold: float, videos: Sequence[str | Path]) -> pd.DataFrame:
    """Fausses alertes sur des vidéos de squats corrects, avec l'ancienne règle telle qu'en production jusqu'ici
    (plus_probable, seuil 0) et avec p_correct au seuil `threshold` : une ligne par vidéo et par règle. Extraction de
    pose et comptage comme dans le module (train.video_probabilities)."""
    rows = []
    for video in videos:
        reps, probabilities = train.video_probabilities(model, video)
        for rule, decide, t in (("plus_probable", most_probable, 0.0), ("p_correct", classify, threshold)):
            predicted = decide(probabilities, t) if len(reps) else pd.Series(dtype=object)
            rows.append(
                {
                    "video": Path(video).name,
                    "rule": rule,
                    "threshold": t,
                    "squats": len(reps),
                    "false_alarms": int((predicted != CORRECT).sum()),
                    "labels": " ".join(predicted.astype(str)),
                }
            )
    return pd.DataFrame(rows)


def figure(table: pd.DataFrame, chosen: pd.Series | None = None, cap: float = FALSE_ALARM_CAP):
    """Erreurs repérées (y) en fonction des fausses alertes (x), une courbe par règle, nommée au bout de la courbe ;
    plafond de fausses alertes en pointillé et point retenu : plus haut et plus à gauche = mieux."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(7.5, 5))
    ax.axvline(cap, color="#5c5c5c", linestyle=(0, (4, 3)), linewidth=1)
    ax.annotate(
        f"plafond {cap:.0%}", (cap, 0.04), xytext=(4, 0), textcoords="offset points", fontsize=9, color="#5c5c5c"
    )
    for rule, group in table.groupby("rule", sort=False):
        group = group.sort_values("false_alarms")
        ax.plot(
            group["false_alarms"],
            group["recall_incorrect"],
            color=COLORS[rule],
            linewidth=2,
            marker=MARKERS[rule],
            markersize=5,
        )
        near, offset = LABELS_AT[rule]
        point = group.iloc[int((group["false_alarms"] - near).abs().argmin())]
        ax.annotate(
            f"règle {rule}",
            (point["false_alarms"], point["recall_incorrect"]),
            xytext=offset,
            textcoords="offset points",
            fontsize=9,
            color="#1f1f1f",
        )
    if chosen is not None:
        ax.plot(
            chosen["false_alarms"],
            chosen["recall_incorrect"],
            marker="o",
            markersize=11,
            fillstyle="none",
            color="#1f1f1f",
            markeredgewidth=1.5,
        )
        ax.annotate(
            f"retenu : seuil {chosen['threshold']:.2f}",
            (chosen["false_alarms"], chosen["recall_incorrect"]),
            xytext=(-12, 14),
            textcoords="offset points",
            fontsize=9,
            color="#1f1f1f",
            ha="right",
        )
    ax.set_xlabel("Fausses alertes (squats corrects signalés faux)", fontsize=9, color="#5c5c5c")
    ax.set_ylabel("Erreurs repérées (rappel des incorrects)", fontsize=9, color="#5c5c5c")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1.02)
    ax.grid(color="#e5e5e5", linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(colors="#5c5c5c", labelsize=9)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.set_title(
        "Squat : règles de décision, chaque personne jugée sans elle (REHAB26)\nplus haut et plus à gauche = mieux",
        fontsize=10,
        loc="left",
        color="#1f1f1f",
    )
    fig.tight_layout()
    return fig


def run(
    table: pd.DataFrame,
    probabilities: pd.DataFrame,
    cap: float = FALSE_ALARM_CAP,
    calibrated: pd.DataFrame | None = None,
    calibration_note: str = "",
    candidate: Candidate | None = None,
    tracking_uri: str | None = None,
) -> tuple[str, pd.DataFrame, pd.Series]:
    """Calcule les courbes des deux règles pour les probabilités du modèle `candidate` (le Random Forest par
    défaut), choisit le seuil sous le plafond `cap` et enregistre l'essai, avec le résultat sur la calibration
    (`calibrated`, ou `calibration_note` s'il n'a pas pu être obtenu). Rend l'id de l'essai, les courbes et le point
    retenu."""
    import time

    import mlflow
    from mlflow.entities import Metric

    candidate = candidate or candidates()[DEFAULT]
    measured = curves(table, probabilities)
    try:
        chosen = choose(measured, cap)
    except ValueError:  # plafond non tenu : l'essai reste enregistré, sans seuil retenu
        chosen = None
    name = "regles-de-decision" if candidate.name == DEFAULT else f"regles-de-decision-{candidate.name}"
    with experiment_run(
        "rule_comparison",
        TASK,
        name,
        tracking_uri,
        tags={"model_type": candidate.model_type, "candidate": candidate.name},
    ) as run_info:
        mlflow.log_params(
            {
                "rules": ",".join(RULES_OF_DECISION),
                "rows": len(table),
                "people": table["person"].nunique(),
                "decision_rule": DECISION_RULE,
                "false_alarm_cap": cap,
            }
        )
        now = int(time.time() * 1000)
        points = [
            Metric(f"{row['rule']}_{name}", float(row[name]), now, int(round(row["threshold"] * 100)))
            for _, row in measured.iterrows()
            for name in CURVE_COLUMNS
        ]
        if chosen is not None:
            points += [Metric(f"chosen_{name}", float(chosen[name]), now, 0) for name in CURVE_COLUMNS]
        mlflow.MlflowClient().log_batch(run_info.info.run_id, metrics=points)  # une seule requête au serveur
        tags = {
            "chosen_threshold": f"{chosen['threshold']:.2f}" if chosen is not None else "aucun",
            "module_threshold": f"{CONFIDENCE_THRESHOLD:.2f}",
            "calibration": "fait" if calibrated is not None else (calibration_note or "non fait")[:5000],
        }
        tables = {
            "courbes": measured.set_index(["rule", "threshold"]),
            "a_fausses_alertes_egales": at_equal_false_alarms(measured),
        }
        if calibrated is not None:
            tables["calibration"] = calibrated
            mine = calibrated[calibrated["rule"] == DECISION_RULE]
            mlflow.log_metrics(
                {
                    "calibration_false_alarms": int(mine["false_alarms"].sum()),
                    "calibration_squats": int(mine["squats"].sum()),
                }
            )
        mlflow.set_tags(tags)
        log_tables(tables)
        mlflow.log_figure(figure(measured, chosen, cap), "regles.png")
    return run_info.info.run_id, measured, chosen


def main(argv: list[str] | None = None) -> str:
    """Probabilités une personne de côté du modèle choisi (--model, le Random Forest par défaut), choix du seuil sous
    le plafond, vérification sur la calibration avec le modèle final (train.fit_final, celui que publie
    train --publish)."""
    available = candidates()
    parser = argparse.ArgumentParser(
        description="Règle de décision et seuil du squat, choisis et enregistrés dans MLflow."
    )
    parser.add_argument("datasets", nargs="?", default=None, help="dossier des jeux (défaut : KINE_DATASETS)")
    parser.add_argument(
        "--model",
        default=DEFAULT,
        choices=sorted(available),
        help=f"modèle dont on choisit le seuil (défaut : {DEFAULT}, celui en production)",
    )
    parser.add_argument(
        "--cap", type=float, default=FALSE_ALARM_CAP, help=f"plafond de fausses alertes (défaut : {FALSE_ALARM_CAP})"
    )
    parser.add_argument(
        "--video",
        action="append",
        default=[],
        help="vidéo de squats corrects en plus de la calibration p1 (ex. p1 en 4K) ; répétable",
    )
    args = parser.parse_args(argv)
    datasets_dir = args.datasets or os.environ.get("KINE_DATASETS") or REPO.parent / "datasets"

    from ai.training.squat.dataset import feature_table
    from ai.training.squat.promotion import calibration_videos

    candidate = available[args.model]
    table = feature_table(datasets_dir)
    probabilities = train.cross_validate(table, grid=candidate.grid, factory=candidate.factory).probabilities
    try:
        threshold = float(choose(curves(table, probabilities), args.cap)["threshold"])
    except ValueError:
        threshold = None
    calibrated, note = None, "" if threshold is not None else "non faite : aucun seuil sous le plafond"
    try:
        if threshold is not None:
            model, _ = train.fit_final(table, grid=candidate.grid, factory=candidate.factory)
            calibrated = calibration(model, threshold, [*calibration_videos(), *args.video])
    except (FileNotFoundError, OSError, ImportError) as error:
        note = f"impossible sur ce poste : {error}"
    run_id, measured, chosen = run(table, probabilities, args.cap, calibrated, note, candidate)
    print(at_equal_false_alarms(measured).round(3).to_string(index=False))
    if chosen is None:
        lowest = measured[measured["rule"] == DECISION_RULE].sort_values("threshold").iloc[0]
        print(
            f"Aucun seuil pour {candidate.name} sous {args.cap:.0%} de fausses alertes (au seuil "
            f"{lowest['threshold']:.2f} : {lowest['false_alarms']:.3f}) ; essai MLflow : {run_id}"
        )
        return run_id
    print(
        f"Seuil retenu pour {candidate.name} (règle {DECISION_RULE}, au plus {args.cap:.0%} de fausses alertes) : "
        f"{chosen['threshold']:.2f} — fausses alertes {chosen['false_alarms']:.3f}, erreurs repérées "
        f"{chosen['recall_incorrect']:.3f}, F1 macro {chosen['f1_macro']:.3f}"
    )
    print(calibrated.to_string(index=False) if calibrated is not None else f"Calibration : {note}")
    print(
        "train --publish pose ce seuil sur le modèle publié (squat.model_threshold) ; squat.CONFIDENCE_THRESHOLD "
        f"({CONFIDENCE_THRESHOLD}) ne sert qu'aux modèles qui n'en portent pas"
    )
    print(f"Essai MLflow : {run_id}")
    return run_id


if __name__ == "__main__":
    main()
