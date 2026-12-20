"""Résultats JMeter : l'API tient-elle la charge ? (M1.34, propriétaire : M1)

Lit le fichier .jtl (CSV avec en-tête) produit par coach-kine.jmx et vérifie, requête par requête (étiquette P2, K4…) :
- taux d'erreur au plus --max-error-rate (1 % par défaut, seuil du TP intégrateur) pour toutes les requêtes ;
- P95 au plus --max-p95-ms (500 ms par défaut) pour les requêtes courtes de l'API (SHORT_REQUESTS).
Connexions (P1, K1 : bcrypt, une fois par utilisateur virtuel), envoi d'une vidéo (P4) et temps total jusqu'au
résultat (T1, attente de l'analyse comprise) : P95 affiché, contrôlé seulement si --max-p95-upload-ms ou
--max-p95-total-ms est donné. Code de sortie 1 si un seuil est dépassé. Tableau en Markdown ajouté au résumé du job
quand GITHUB_STEP_SUMMARY existe (CI).
    python infra/loadtest/check_results.py infra/loadtest/results/results.jtl
"""

import argparse
import csv
import math
import os
import sys
from dataclasses import dataclass
from pathlib import Path

RESULT_SUFFIXES = (".jtl", ".csv")

SHORT_REQUESTS = ("P2", "P3", "P5", "K2", "K3", "K4", "K5", "K6")  # lectures, suivi de l'analyse, commentaire
UPLOAD = "P4"
TOTAL = "T1"


@dataclass(frozen=True)
class Stats:
    label: str
    samples: int
    errors: int
    p95_ms: int

    @property
    def error_rate(self) -> float:
        return self.errors / self.samples


@dataclass(frozen=True)
class Verdict:
    stats: Stats
    max_p95_ms: int | None
    problems: tuple[str, ...]


def request_id(label: str) -> str:
    """« P2 GET /me/program » → « P2 »."""
    return label.split(" ", 1)[0]


def p95(times: list[int]) -> int:
    """95e centile par rang (comme le TP) : la valeur sous laquelle se trouvent 95 % des temps."""
    ordered = sorted(times)
    return ordered[math.ceil(0.95 * len(ordered)) - 1]


def results_path(raw: str, root: str | None = None) -> Path | None:
    """Fichier de résultats demandé, s'il est dans le dossier de travail et se termine par .jtl ou .csv ; sinon None.

    Le chemin vient de la ligne de commande : il est résolu (.., liens symboliques), puis refusé s'il sort du dossier
    de travail (traversée de chemin, alerte de sécurité de SonarQube). En CI, le dossier de travail est le dépôt.
    """
    base = os.path.realpath(root or os.getcwd())
    path = os.path.realpath(os.path.join(base, raw))
    if os.path.commonpath([base, path]) != base or not path.endswith(RESULT_SUFFIXES):
        return None
    return Path(path)


def read_stats(jtl: Path) -> list[Stats]:
    times: dict[str, list[int]] = {}
    errors: dict[str, int] = {}
    with jtl.open(encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            label = row["label"]
            times.setdefault(label, []).append(int(row["elapsed"]))
            errors[label] = errors.get(label, 0) + (row["success"].strip().lower() != "true")
    return [Stats(label, len(values), errors[label], p95(values)) for label, values in sorted(times.items())]


def p95_limit(label: str, max_p95_ms: int, max_upload_ms: int | None, max_total_ms: int | None) -> int | None:
    rid = request_id(label)
    if rid in SHORT_REQUESTS:
        return max_p95_ms
    return {UPLOAD: max_upload_ms, TOTAL: max_total_ms}.get(rid)


def judge(stats: list[Stats], max_error_rate: float, max_p95_ms: int, max_upload_ms: int | None = None,
          max_total_ms: int | None = None) -> list[Verdict]:
    verdicts = []
    for item in stats:
        limit = p95_limit(item.label, max_p95_ms, max_upload_ms, max_total_ms)
        problems = []
        if item.error_rate > max_error_rate:
            problems.append(f"erreurs {item.error_rate:.1%} > {max_error_rate:.1%}")
        if limit is not None and item.p95_ms > limit:
            problems.append(f"P95 {item.p95_ms} ms > {limit} ms")
        verdicts.append(Verdict(item, limit, tuple(problems)))
    return verdicts


def markdown(verdicts: list[Verdict]) -> str:
    lines = ["| Requête | Échantillons | Erreurs | P95 (ms) | Seuil P95 (ms) | Résultat |", "|---|---|---|---|---|---|"]
    for v in verdicts:
        limit = "—" if v.max_p95_ms is None else str(v.max_p95_ms)
        result = "ok" if not v.problems else "**ÉCHEC** : " + " ; ".join(v.problems)
        lines.append(f"| {v.stats.label} | {v.stats.samples} | {v.stats.error_rate:.1%} | {v.stats.p95_ms} | {limit} "
                     f"| {result} |")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("jtl", help="fichier de résultats de JMeter (CSV avec en-tête), dans le dossier de travail")
    parser.add_argument("--max-error-rate", type=float, default=0.01, help="par requête (défaut : 0.01, soit 1 %%)")
    parser.add_argument("--max-p95-ms", type=int, default=500, help="requêtes courtes (défaut : 500)")
    parser.add_argument("--max-p95-upload-ms", type=int, help="envoi d'une vidéo, P4 (défaut : non contrôlé)")
    parser.add_argument("--max-p95-total-ms", type=int, help="envoi puis analyse, T1 (défaut : non contrôlé)")
    args = parser.parse_args(argv)

    jtl = results_path(args.jtl)
    if jtl is None:
        print(f"ÉCHEC  {args.jtl} refusé : fichier .jtl ou .csv du dossier de travail attendu", file=sys.stderr)
        return 1
    if not jtl.is_file():
        print(f"ÉCHEC  {jtl} absent : JMeter n'a rien écrit", file=sys.stderr)
        return 1
    stats = read_stats(jtl)
    if not stats:
        print(f"ÉCHEC  {jtl} vide : aucun résultat", file=sys.stderr)
        return 1
    verdicts = judge(stats, args.max_error_rate, args.max_p95_ms, args.max_p95_upload_ms, args.max_p95_total_ms)
    table = markdown(verdicts)
    print(table)
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as file:
            file.write("## Test de charge (JMeter)\n\n" + table)
    failed = [v for v in verdicts if v.problems]
    total = sum(v.stats.samples for v in verdicts)
    print(f"{total} requêtes, {len(failed)} en échec" if failed else f"{total} requêtes, tous les seuils tenus")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
