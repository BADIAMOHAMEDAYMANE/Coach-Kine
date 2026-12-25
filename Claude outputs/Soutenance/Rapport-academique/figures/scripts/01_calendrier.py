"""Figure 1.1 : calendrier du projet Coach-Kine.

Panneau A : le plan en 30 jours de travail (J1 à J30) et ses cinq sprints,
d'après `docs/sprints/README.md` et `docs/CONTEXT.md` (section « Planning »).
Panneau B : le calendrier réel du 2 novembre au 21 décembre 2026 : jours
portant au moins un commit sur `main` (`git log main --format=%ad --date=short`,
32 jours) et jalons datés relevés dans `docs/journal/` et `docs/sprints/`.

Usage : python3 01_calendrier.py  (écrit ../01-calendrier.png)
"""

from datetime import date
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

BLEU = "#0b3d5c"
BLEU_MOYEN = "#1f5f8b"
BLEU_CLAIR = "#9dbdd3"
GRIS = "#6b7280"
GRIS_CLAIR = "#e5e7eb"
ORANGE = "#c8791a"

plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["font.sans-serif"] = ["Arial", "Helvetica", "DejaVu Sans"]

# ---------------------------------------------------------------- données
# Sprints : (nom, premier jour, dernier jour, jalon prévu). Source : docs/sprints/README.md.
SPRINTS = [
    ("Sprint 0", 1, 2, "Contrats figés\n(J2)"),
    ("Sprint 1", 3, 10, "Démo interne 1\n(J10)"),
    ("Sprint 2", 11, 18, "1er déploiement\n(J17-J18)"),
    ("Sprint 3", 19, 24, "Application\nintégrée (J24)"),
    ("Sprint 4", 25, 30, "Évaluation, rapport,\nsoutenance (J30)"),
]
TEINTES = [BLEU, BLEU_MOYEN, BLEU, BLEU_MOYEN, BLEU]

DEBUT = date(2026, 11, 2)
FIN = date(2026, 12, 21)

# Jours avec au moins un commit sur main (git log main, 32 jours distincts).
JOURS_COMMITS = (
    "2026-11-02 2026-11-05 2026-11-06 2026-11-07 2026-11-08 2026-11-09 2026-11-10 "
    "2026-11-11 2026-11-14 2026-11-15 2026-11-16 2026-11-17 2026-11-18 2026-11-19 "
    "2026-11-22 2026-11-24 2026-11-25 2026-11-26 2026-11-27 2026-11-28 2026-11-29 "
    "2026-11-30 2026-12-01 2026-12-02 2026-12-04 2026-12-13 2026-12-14 2026-12-15 "
    "2026-12-16 2026-12-17 2026-12-20 2026-12-21"
).split()
assert len(JOURS_COMMITS) == 32

# Jalons : (date, texte, hauteur signée, alignement du texte). Sources : journaux M1 à M3, revues de sprint.
JALONS = [
    ("2026-11-02", "2 nov. : squelette du dépôt,\npremières décisions", 1, "left"),
    ("2026-11-15", "15 nov. : analyze() de bout\nen bout (M3.6)", 3, "left"),
    ("2026-11-18", "18 nov. : revues des\nsprints 0 et 1", 2, "left"),
    ("2026-11-28", "28 nov. : modèle du\nsquat publié (M2.12)", 1, "left"),
    ("2026-12-13", "13 déc. : revue du sprint 2\n(~J18), déploiement continu", 2, "right"),
    ("2026-12-20", "20 déc. : vrais modèles en ligne,\nCI étendue, surveillance", 3, "right"),
    ("2026-11-09", "9 nov. : SonarQube\nbranché", -1, "left"),
    ("2026-11-16", "16 nov. : VM Azure\ntestée (M1.8)", -2, "left"),
    ("2026-12-14", "14 déc. : mise en ligne\ncomplète (M1.16, ~J18)", -1, "right"),
    ("2026-12-21", "21 déc. : état arrêté\ndu rapport", -2, "right"),
]


def jour(chaine: str) -> int:
    """Décalage en jours depuis le 2 novembre 2026."""
    return (date.fromisoformat(chaine) - DEBUT).days


fig = plt.figure(figsize=(11, 7.2))
ax_a = fig.add_axes([0.04, 0.72, 0.92, 0.25])
ax_b = fig.add_axes([0.04, 0.03, 0.92, 0.64])

# ------------------------------------------------------------- panneau A
ax_a.set_xlim(0, 30.4)
ax_a.set_ylim(-2.0, 3.4)
ax_a.axis("off")
ax_a.text(
    0,
    3.35,
    "A. Plan : 30 jours de travail répartis en cinq sprints",
    fontsize=11,
    fontweight="bold",
    color=BLEU,
    va="top",
)

for (nom, debut, fin, jalon), teinte in zip(SPRINTS, TEINTES):
    ax_a.add_patch(Rectangle((debut - 1, 0), fin - debut + 1, 1.0, facecolor=teinte, edgecolor="white", linewidth=2))
    milieu = (debut - 1 + fin) / 2
    largeur = fin - debut + 1
    if largeur >= 4:
        ax_a.text(
            milieu,
            0.5,
            f"{nom}\nJ{debut}-J{fin}",
            ha="center",
            va="center",
            color="white",
            fontsize=9.5,
            fontweight="bold",
        )
    else:
        ax_a.text(
            milieu,
            1.15,
            f"{nom}\nJ{debut}-J{fin}",
            ha="center",
            va="bottom",
            color=BLEU,
            fontsize=8.5,
            fontweight="bold",
        )
    # jalon : trait vertical sous la fin du sprint, texte dessous
    x_jalon = {"Sprint 2": 17.5, "Sprint 4": 29.7}.get(nom, fin)
    ax_a.plot([x_jalon, x_jalon], [0, -0.55], color=GRIS, linewidth=1)
    ax_a.plot([x_jalon], [0], marker="v", color=ORANGE, markersize=7)
    ha = "center" if nom != "Sprint 4" else "right"
    ml = "center" if ha == "center" else "right"
    ax_a.text(x_jalon, -0.7, jalon, ha=ha, va="top", fontsize=8.5, color="#1f2933", multialignment=ml)

# ------------------------------------------------------------- panneau B
total = jour("2026-12-21")
ax_b.set_xlim(-1, total + 4)
ax_b.set_ylim(-4.2, 4.2)
ax_b.axis("off")
ax_b.text(
    -1,
    4.15,
    "B. Calendrier réel : du 2 novembre au 21 décembre 2026",
    fontsize=11,
    fontweight="bold",
    color=BLEU,
    va="top",
)

# axe du temps
ax_b.plot([-0.5, total + 0.5], [0, 0], color=GRIS, linewidth=1.2, zorder=1)

# semaines : lundi 2 novembre, puis tous les 7 jours
for k in range(0, 8):
    x = 7 * k
    d = date.fromordinal(DEBUT.toordinal() + x)
    ax_b.plot([x, x], [-0.12, 0.12], color=GRIS, linewidth=1)
    ax_b.text(
        x + 0.35,
        -0.22,
        f"{d.day} {['', 'janv.', 'févr.', 'mars', 'avr.', 'mai', 'juin', 'juil.', 'août', 'sept.', 'oct.', 'nov.', 'déc.'][d.month]}",
        ha="left",
        va="top",
        fontsize=7.5,
        color=GRIS,
    )

# période sans commit (5 au 12 décembre)
x0, x1 = jour("2026-12-05"), jour("2026-12-12")
ax_b.add_patch(Rectangle((x0 - 0.5, -0.5), x1 - x0 + 1, 1.9, facecolor=GRIS_CLAIR, edgecolor="none", zorder=0))
ax_b.text((x0 + x1) / 2, 0.95, "aucun commit\ndu 5 au 12 déc.", ha="center", va="center", fontsize=7.5, color=GRIS)

# jours avec commit : petits traits sur l'axe
for j in JOURS_COMMITS:
    x = jour(j)
    ax_b.plot([x, x], [0, 0.32], color=BLEU_MOYEN, linewidth=2.2, solid_capstyle="butt", zorder=2)

# jalons
for chaine, texte, niveau, alignement in JALONS:
    x = jour(chaine)
    y = 0.32 + 0.95 * abs(niveau) if niveau > 0 else -(0.8 + 0.95 * abs(niveau))
    if niveau < 0:
        y = -(1.55 + 0.95 * (abs(niveau) - 1))
    ax_b.plot([x, x], [0.32 if niveau > 0 else -0.0, y], color=GRIS, linewidth=0.8, zorder=1)
    ax_b.plot([x], [0], marker="o", color=ORANGE, markersize=5.5, zorder=3)
    dx = 0.4 if alignement == "left" else -0.4
    ax_b.text(x + dx, y, texte, ha=alignement, va="center", fontsize=8, color="#1f2933", linespacing=1.15)

# légende
ax_b.plot([22.5], [-3.85], marker="o", color=ORANGE, markersize=5, clip_on=False)
ax_b.text(23.3, -3.85, "jalon daté (journaux, revues de sprint)", va="center", fontsize=7.5, color=GRIS)
ax_b.plot([40, 40], [-4.05, -3.65], color=BLEU_MOYEN, linewidth=2.2, solid_capstyle="butt")
ax_b.text(40.8, -3.85, "jour avec au moins un commit sur main", va="center", fontsize=7.5, color=GRIS)

sortie = Path(__file__).resolve().parent.parent / "01-calendrier.png"
fig.savefig(sortie, dpi=200, facecolor="white")
print(sortie)
