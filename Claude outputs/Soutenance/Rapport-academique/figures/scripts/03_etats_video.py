"""Figure 03-etats-video.png : diagramme d'états du cycle de vie d'une vidéo (statuts du backend).

Sources vérifiées dans le dépôt Coach-Kine :
- contracts/coach_contracts/conventions.py : classe `Status` (pending, processing, done, failed) ;
- backend/app/models.py : `Video.status`, valeur par défaut `Status.PENDING` ;
- backend/app/repository.py : `claim_for_analysis` (pending -> processing, UPDATE conditionnel) et
  `save_analysis` (statut final done ou failed selon `result.status`) ;
- backend/app/services/analysis.py : `AnalysisRunner.run`, `_analyze` (toute exception -> résultat failed,
  INTERNAL_ERROR) et `fail_interrupted` (pending ou processing -> failed au démarrage) ;
- frontend/src/lib/labels.ts : libellés affichés (En attente, Analyse en cours, Analyse terminée, Échec).

Usage : python 03_etats_video.py  (écrit ../03-etats-video.png)
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch

BLUE_DARK = "#0b3d5c"
BLUE_MID = "#1f5f8b"
BLUE_WASH = "#dce9f4"
GREY = "#6b7482"
GREY_WASH = "#eceff2"
ORANGE = "#c8791a"
ORANGE_WASH = "#fbe9d4"

plt.rcParams["font.family"] = "DejaVu Sans"

fig, ax = plt.subplots(figsize=(15, 7.6))
ax.set_xlim(0, 14.6)
ax.set_ylim(0, 7.6)
ax.axis("off")

ax.text(
    7.3,
    7.2,
    "Cycle de vie d'une vidéo : statuts du backend",
    ha="center",
    va="center",
    fontsize=17,
    fontweight="bold",
    color=BLUE_DARK,
)

W, H = 2.5, 1.2


def state(cx, cy, name, label, face, edge):
    ax.add_patch(
        FancyBboxPatch(
            (cx - W / 2, cy - H / 2),
            W,
            H,
            boxstyle="round,pad=0.02,rounding_size=0.22",
            linewidth=2.4,
            edgecolor=edge,
            facecolor=face,
            zorder=3,
        )
    )
    ax.text(
        cx,
        cy + 0.17,
        name,
        ha="center",
        va="center",
        fontsize=15,
        fontweight="bold",
        color=BLUE_DARK,
        family="DejaVu Sans Mono",
        zorder=4,
    )
    ax.text(cx, cy - 0.27, label, ha="center", va="center", fontsize=10.5, color=GREY, zorder=4)


def arrow(p, q, color=BLUE_MID, lw=2.2, style="-"):
    ax.add_patch(
        FancyArrowPatch(
            p,
            q,
            arrowstyle="-|>",
            mutation_scale=20,
            linewidth=lw,
            color=color,
            linestyle=style,
            zorder=2,
            shrinkA=0,
            shrinkB=0,
        )
    )


def label(x, y, text, color=BLUE_DARK, size=10, ha="center"):
    ax.text(x, y, text, ha=ha, va="center", fontsize=size, color=color, linespacing=1.4, zorder=5)


def final(cx, cy):
    ax.add_patch(Circle((cx, cy), 0.22, facecolor="white", edgecolor=BLUE_DARK, linewidth=2.2, zorder=3))
    ax.add_patch(Circle((cx, cy), 0.11, facecolor=BLUE_DARK, edgecolor=BLUE_DARK, zorder=4))


X_PEND, X_PROC, X_END = 3.1, 7.9, 12.0
Y_MAIN, Y_DONE, Y_FAIL = 4.5, 5.75, 3.0

state(X_PEND, Y_MAIN, "pending", "« En attente »", GREY_WASH, GREY)
state(X_PROC, Y_MAIN, "processing", "« Analyse en cours »", BLUE_WASH, BLUE_MID)
state(X_END, Y_DONE, "done", "« Analyse terminée »", BLUE_WASH, BLUE_DARK)
state(X_END, Y_FAIL, "failed", "« Échec »", ORANGE_WASH, ORANGE)

# Pseudo-état initial et états finaux
ax.add_patch(Circle((0.7, Y_MAIN), 0.2, facecolor=BLUE_DARK, edgecolor=BLUE_DARK, zorder=3))
final(14.0, Y_DONE)
final(14.0, Y_FAIL)
arrow((X_END + W / 2 + 0.02, Y_DONE), (13.76, Y_DONE), color=BLUE_DARK, lw=1.8)
arrow((X_END + W / 2 + 0.02, Y_FAIL), (13.76, Y_FAIL), color=ORANGE, lw=1.8)

# Transitions nominales
arrow((0.92, Y_MAIN), (X_PEND - W / 2 - 0.02, Y_MAIN), color=BLUE_DARK)
label(0.3, Y_MAIN + 1.0, "envoi accepté\n(POST /videos : 201)", size=9.6, ha="left")

arrow((X_PEND + W / 2 + 0.02, Y_MAIN), (X_PROC - W / 2 - 0.02, Y_MAIN))
label((X_PEND + X_PROC) / 2, Y_MAIN + 0.75, "tâche de fond :\nclaim_for_analysis\n(UPDATE conditionnel)", size=9.6)

arrow((X_PROC + W / 2 + 0.02, Y_MAIN + 0.25), (X_END - W / 2 - 0.02, Y_DONE - 0.15), color=BLUE_DARK)
label(9.4, 6.0, "résultat C4 « done »\n(save_analysis)", size=9.6)

arrow((X_PROC + W / 2 + 0.02, Y_MAIN - 0.25), (X_END - W / 2 - 0.02, Y_FAIL + 0.15), color=ORANGE)
label(9.45, 2.75, "résultat C4 « failed »\n(code d'échec) ou\nexception :\nINTERNAL_ERROR", color=ORANGE, size=9.6)

# Redémarrage : parcours orthogonal sous les états, jonction puis flèche vers failed
Y_LOW = 1.55
ax.plot(
    [X_PEND, X_PEND, X_END],
    [Y_MAIN - H / 2 - 0.02, Y_LOW, Y_LOW],
    color=ORANGE,
    linewidth=2.0,
    linestyle=(0, (5, 3)),
    zorder=2,
)
ax.plot([X_PROC, X_PROC], [Y_MAIN - H / 2 - 0.02, Y_LOW], color=ORANGE, linewidth=2.0, linestyle=(0, (5, 3)), zorder=2)
ax.add_patch(Circle((X_PROC, Y_LOW), 0.07, facecolor=ORANGE, edgecolor=ORANGE, zorder=3))
arrow((X_END, Y_LOW), (X_END, Y_FAIL - H / 2 - 0.02), color=ORANGE, lw=2.0)
label(
    (X_PEND + X_PROC) / 2 - 0.4,
    Y_LOW - 0.38,
    "redémarrage du serveur : fail_interrupted (vidéo « pending » ou « processing » déclarée échouée)",
    color=ORANGE,
    size=9.6,
)

ax.text(
    0.45,
    0.5,
    "Le statut est une colonne de la table videos (valeur initiale : pending). « done » et « failed » sont terminaux : "
    "aucune transition n'en sort ; après un échec,\n"
    "le patient renvoie une nouvelle vidéo. Si la base est indisponible au moment d'enregistrer le résultat, "
    "la vidéo reste « processing » jusqu'au prochain démarrage du serveur.",
    ha="left",
    va="center",
    fontsize=9.4,
    color=GREY,
    linespacing=1.5,
)

out = Path(__file__).resolve().parent.parent / "03-etats-video.png"
fig.savefig(out, dpi=200, facecolor="white", bbox_inches="tight", pad_inches=0.25)
print(out)
