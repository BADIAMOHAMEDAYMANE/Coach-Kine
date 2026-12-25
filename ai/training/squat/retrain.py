"""Entraînement continu (CT) du squat (propriétaire : M2) : réentraîner et passer la porte sans commande à la main.

La chaîne décide seule s'il faut réentraîner, entraîne, publie le modèle et laisse la porte champion / challenger
(promotion.py) décider s'il remplace le champion. Elle est lancée par la CI à chaque push qui touche le code du
modèle (.github/workflows/ct-squat.yml), ou à la main.

1. Déclencheur : le code qui fabrique le modèle (WATCHED_PATHS : variables, règles, entraînement, porte) a-t-il
   changé depuis le commit du champion ? Ce commit est le tag git_commit de l'essai du champion (tracking.py).
   Sans champion : premier modèle. Commit inconnu, absent de l'historique ou champion entraîné avec des changements
   non commités : on réentraîne (impossible de prouver que rien n'a changé). Rien n'a changé : on s'arrête.
2. Entraînement : exactement celui de train.py (train.train_on) ; l'essai porte les tags ct_trigger, ct_data et
   ct_mode.
3. Publication et porte : nouvelle version, quatre contrôles, alias déplacés seulement si la porte accepte.
4. Rapport : déclencheur, contrôles, décision, champion avant et après, en Markdown (résumé du job dans la CI).

Registre : celui de MLFLOW_TRACKING_URI, sinon la base locale mlruns/ (tracking.default_tracking_uri). Sur un
registre distant (DagsHub, celui que lit l'application en ligne), la chaîne fait un essai à blanc (porte sans
déplacement d'alias), sauf si CT_ALLOW_REMOTE_PROMOTION=true : l'équipe décide quand la chaîne peut changer la
production. Données : REHAB26 (défaut, comme train.py) ou --synthetic (synthetic.py : chiffres sans valeur, chaîne
réelle), ce dernier refusé hors d'un registre local.

Lancement, depuis la racine du dépôt :
    python -m ai.training.squat.retrain                    # décide seul : rien à faire, ou entraînement + porte
    python -m ai.training.squat.retrain --synthetic        # même chaîne sur données fabriquées (CI)
    python -m ai.training.squat.retrain --always           # réentraîner même sans changement (relance manuelle)
    python -m ai.training.squat.retrain --report ct.md     # rapport Markdown dans un fichier
"""

import argparse
import math
import os
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

from ai.training.squat.candidates import DEFAULT as DEFAULT_CANDIDATE
from ai.training.squat.candidates import candidates
from ai.training.squat.tracking import REPO, default_tracking_uri

# Code dont dépend le modèle : un changement ici déclenche un entraînement
WATCHED_PATHS = ("ai/exercises/squat.py", "ai/core/toolkit.py", "ai/training/gate.py", "ai/training/squat")
REMOTE_PROMOTION_ENV = "CT_ALLOW_REMOTE_PROMOTION"
SUMMARY_ENV = "GITHUB_STEP_SUMMARY"  # fichier du résumé de job de GitHub Actions


@dataclass
class Trigger:
    """Décision du déclencheur : réentraîner ou non, pourquoi, et les fichiers modifiés."""

    run: bool
    reason: str
    changed: list[str] = field(default_factory=list)


@dataclass
class Champion:
    """Version qui porte l'alias production, son essai, et l'état du code qui l'a produite."""

    version: str | None = None
    run_id: str | None = None
    commit: str | None = None  # None : tag absent ou « inconnu »
    dirty: bool = False

    @property
    def label(self) -> str:
        return f"squat-classifier@{self.version}" if self.version else "aucun"


def is_local_store(uri: str) -> bool:
    """Registre sur ce poste (base SQLite, dossier) plutôt qu'un serveur partagé comme DagsHub."""
    return uri.startswith(("sqlite:", "file:")) or "://" not in uri


def dry_run_required(uri: str, requested: bool = False) -> bool:
    """Essai à blanc (porte sans déplacement d'alias) : demandé, ou registre distant sans l'accord explicite de
    l'équipe (CT_ALLOW_REMOTE_PROMOTION=true)."""
    allowed = os.environ.get(REMOTE_PROMOTION_ENV, "").strip().lower() == "true"
    return requested or (not is_local_store(uri) and not allowed)


def current_champion(client) -> Champion:
    """Le champion du registre et le commit de son essai (tags git_commit et git_dirty de tracking.py)."""
    from ai.training.squat.promotion import champion

    version, run_id = champion(client)
    if version is None:
        return Champion()
    tags = client.get_run(run_id).data.tags if run_id else {}
    commit = tags.get("git_commit")
    return Champion(
        version, run_id, None if commit in (None, "", "inconnu") else commit, tags.get("git_dirty") == "true"
    )


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, check=False)


def code_changes(since: str, repo: Path = REPO, paths: tuple[str, ...] = WATCHED_PATHS) -> list[str] | None:
    """Fichiers de `paths` modifiés depuis le commit `since` (copie de travail comprise, fichiers nouveaux non suivis
    aussi). None si le commit est absent de l'historique : rien ne prouve alors que le code n'a pas changé."""
    if _git(repo, "cat-file", "-e", f"{since}^{{commit}}").returncode != 0:
        return None
    diff = _git(repo, "diff", "--name-only", since, "--", *paths)
    untracked = _git(repo, "ls-files", "--others", "--exclude-standard", "--", *paths)
    if diff.returncode != 0 or untracked.returncode != 0:
        return None
    return sorted({line for line in (diff.stdout + untracked.stdout).splitlines() if line.strip()})


def decide(champion: Champion, always: bool = False, repo: Path = REPO) -> Trigger:
    """Faut-il réentraîner ? Voir le point 1 du haut du fichier."""
    if champion.version is None:
        return Trigger(True, "aucun champion dans le registre : premier modèle")
    if always:
        return Trigger(True, "relance manuelle (--always)")
    if champion.commit is None:
        return Trigger(True, "commit du champion inconnu : impossible de prouver que le code n'a pas changé")
    if champion.dirty:
        return Trigger(True, "champion entraîné avec des changements non commités : réentraînement")
    short = champion.commit[:7]
    changed = code_changes(champion.commit, repo)
    if changed is None:
        return Trigger(True, f"commit du champion ({short}) absent de l'historique : réentraînement")
    if changed:
        return Trigger(True, f"{len(changed)} fichier(s) du modèle modifié(s) depuis le champion ({short})", changed)
    return Trigger(False, f"aucun changement du code du modèle depuis le champion ({short}) : rien à réentraîner")


def _load_rehab26(datasets_dir):
    """Table, baseline par règles et comptage sur REHAB26, comme train.main."""
    from ai.training.squat.counting import (
        blocks,
        count_grid,
        count_summary,
        leave_one_person_out,
        rules_leave_one_person_out,
        rules_summary,
        sequence_features,
    )
    from ai.training.squat.dataset import feature_table

    table = feature_table(datasets_dir)
    rules = rules_summary(table["errors"], rules_leave_one_person_out(table))
    features, reps = sequence_features(datasets_dir)
    blocks_table = blocks(reps)
    counting = count_summary(leave_one_person_out(blocks_table, count_grid(features, blocks_table)))
    return table, rules, counting


def report(
    uri: str, trigger: Trigger, before: Champion, after: Champion | None = None, outcome=None, data: str = ""
) -> str:
    """Rapport Markdown d'une exécution de la chaîne."""
    where = "local (isolé de la production)" if is_local_store(uri) else "distant"
    lines = [
        "## Entraînement continu du squat",
        "",
        f"- **Registre** : {where}",
        f"- **Champion avant** : {before.label}" + (f" (commit `{before.commit[:7]}`)" if before.commit else ""),
        f"- **Déclencheur** : {trigger.reason}",
    ]
    lines += [f"  - `{path}`" for path in trigger.changed[:20]]
    if outcome is None:
        lines += ["", "**Rien à faire** : le champion reste en place."]
        return "\n".join(lines) + "\n"
    lines += [f"- **Données** : {data}", f"- **Modèle entraîné** : {outcome.candidate}, essai `{outcome.run_id}`"]
    f1 = outcome.metrics.get("f1_macro", math.nan)
    alarms = outcome.metrics.get("false_alarms", math.nan)
    lines += [f"- **Mesures** : F1 macro {f1:.3f}, fausses alertes {alarms:.1%}, seuil {outcome.threshold:.2f}"]
    lines += ["", f"### Porte champion / challenger : {outcome.version}", "", "| Contrôle | Résultat | Détail |"]
    lines += ["|---|---|---|"] + [f"| {c.name} | {c.status} | {c.detail} |" for c in outcome.checks]
    mode = " (essai à blanc : aucun alias déplacé)" if outcome.dry_run else ""
    lines += ["", f"**Décision** : {outcome.decision}{mode}", f"**Champion après** : {after.label if after else '?'}"]
    return "\n".join(lines) + "\n"


def write_report(text: str, path: str | None) -> None:
    """Affiche le rapport, l'écrit dans `path` et dans le résumé du job GitHub Actions s'il y en a un."""
    print(text)
    for target in (path, os.environ.get(SUMMARY_ENV)):
        if target:
            with open(target, "a", encoding="utf-8") as handle:
                handle.write(text + "\n")


def main(argv: list[str] | None = None) -> int:
    """Une exécution de la chaîne : déclencheur, puis entraînement, publication et porte s'il le faut. 0 si la chaîne
    a fonctionné (que la porte accepte ou refuse le modèle)."""
    available = {name: c for name, c in candidates().items() if c.publishable}
    parser = argparse.ArgumentParser(description="Entraînement continu du modèle du squat (déclencheur + porte).")
    parser.add_argument("datasets", nargs="?", default=None, help="dossier des jeux (défaut : KINE_DATASETS)")
    parser.add_argument("--model", default=DEFAULT_CANDIDATE, choices=sorted(available), help="modèle à entraîner")
    parser.add_argument("--synthetic", action="store_true", help="données fabriquées (CI) ; registre local seulement")
    parser.add_argument("--always", action="store_true", help="réentraîner même si le code n'a pas changé")
    parser.add_argument("--dry-run", action="store_true", help="la porte juge sans déplacer les alias")
    parser.add_argument("--report", default=None, help="fichier où écrire le rapport Markdown")
    args = parser.parse_args(argv)

    import mlflow

    from ai.training.squat import train

    uri = default_tracking_uri()
    local = is_local_store(uri)
    if args.synthetic and not local:
        parser.error("--synthetic : registre local seulement (un modèle fabriqué ne va jamais vers DagsHub)")
    dry_run = dry_run_required(uri, args.dry_run)
    mlflow.set_tracking_uri(uri)
    client = mlflow.MlflowClient()

    before = current_champion(client)
    trigger = decide(before, args.always)
    if not trigger.run:
        write_report(report(uri, trigger, before), args.report)
        return 0

    if args.synthetic:
        from ai.training.squat.synthetic import DATA_TAG, synthetic_calibration, synthetic_rules, synthetic_table

        table = synthetic_table()
        rules = synthetic_rules(table)
        counting = {"rep_count_mae": math.nan}  # pas de vidéos fabriquées : comptage non mesuré
        calibration, data = synthetic_calibration(), DATA_TAG
    else:
        datasets_dir = args.datasets or os.environ.get("KINE_DATASETS") or REPO.parent / "datasets"
        table, rules, counting = _load_rehab26(datasets_dir)
        calibration, data = None, "REHAB26 exercice 6 (squat)"  # None : vraies vidéos de calibration
    outcome = train.train_on(
        table,
        rules,
        counting,
        available[args.model],
        publish=True,
        dry_run=dry_run,
        calibration=calibration,
        extra_tags={
            "ct_trigger": trigger.reason[:250],
            "ct_data": "synthetic" if args.synthetic else "rehab26",
            "ct_mode": "dry_run" if dry_run else "live",
        },
    )
    write_report(report(uri, trigger, before, current_champion(client), outcome, data), args.report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
