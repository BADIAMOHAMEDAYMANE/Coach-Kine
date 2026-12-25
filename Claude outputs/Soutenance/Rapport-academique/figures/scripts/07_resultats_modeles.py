"""Figure 07-resultats-modeles.png : résultats des règles et de la forêt aléatoire sur REHAB26 (personne jamais vue).

Toutes les valeurs viennent du dépôt Coach-Kine, état au 21 décembre 2026 ; aucune n'est recalculée ici.
- Squat : ai/training/squat/README.md et docs/journal/M2.md (entrées du 2026-11-28 et du 2026-12-15) :
  règles : F1 macro 0,38, erreurs repérées 67 %, fausses alertes 14 % ;
  forêt aléatoire v1 (squat-classifier@1, sans seuil) : F1 macro 0,429, 86 %, 37 % ;
  forêt avec seuil 0,10 sur P(CORRECT) (règle retenue) : F1 macro 0,379, 61,9 %, 13,4 %.
- Bras : ai/training/arm_abduction/README.md (tableau des seuils, M3.10) :
  règles : F1 macro 0,31, 43 %, 15 % ; forêt, seuil 0 (retenu) : 0,442, 71 %, 31 % ;
  forêt, seuil 0,45 (même niveau de fausses alertes que les règles, non retenu) : 0,406, 46 %, 14 %.
- Objectif du cahier des charges : F1 macro de 0,80 (non atteint).

Usage : python 07_resultats_modeles.py  (écrit ../07-resultats-modeles.png)
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

BLUE_DARK = "#0b3d5c"
BLUE_MID = "#1f5f8b"
GREY = "#8a93a0"
GREY_DARK = "#4b5563"
ORANGE = "#c8791a"

plt.rcParams["font.family"] = "DejaVu Sans"


def fr(value: float, digits: int) -> str:
    """Nombre au format français (virgule décimale)."""
    return f"{value:.{digits}f}".replace(".", ",")


# (étiquette, F1 macro, erreurs repérées %, fausses alertes %, retenu dans l'application)
SQUAT = [
    ("Règles", 0.38, 67.0, 14.0, False),
    ("Forêt\n(sans seuil)", 0.429, 86.0, 37.0, False),
    ("Forêt\n+ seuil 0,10", 0.379, 61.9, 13.4, True),
]
ARM = [
    ("Règles", 0.31, 43.0, 15.0, False),
    ("Forêt\n(seuil 0)", 0.442, 71.0, 31.0, True),
    ("Forêt\n+ seuil 0,45", 0.406, 46.0, 14.0, False),
]
STYLE = [  # règles, forêt, forêt + seuil
    {"color": GREY, "hatch": None},
    {"color": BLUE_MID, "hatch": None},
    {"color": BLUE_DARK, "hatch": None},
]

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.5, 6.4), gridspec_kw={"width_ratios": [1.25, 1]})

# ---- Panneau de gauche : F1 macro ------------------------------------------------------------------------------
bar_w = 0.24
groups = [("Squat", SQUAT, 0.0), ("Abduction du bras", ARM, 1.0)]
for title, rows, x0 in groups:
    for i, (label, f1, _, _, kept) in enumerate(rows):
        x = x0 + (i - 1) * (bar_w + 0.03)
        ax1.bar(
            x,
            f1,
            width=bar_w,
            color=STYLE[i]["color"],
            edgecolor=ORANGE if kept else "white",
            linewidth=3.0 if kept else 0.8,
            zorder=3,
        )
        ax1.text(
            x,
            f1 + 0.018,
            fr(f1, 2) if f1 not in (0.429, 0.379, 0.442, 0.406) else fr(f1, 3),
            ha="center",
            va="bottom",
            fontsize=11.5,
            fontweight="bold",
            color=BLUE_DARK,
            zorder=4,
        )
        ax1.text(x, -0.02, label, ha="center", va="top", fontsize=9, color=GREY_DARK, linespacing=1.25)
    ax1.text(x0, -0.135, title, ha="center", va="top", fontsize=13, fontweight="bold", color=BLUE_DARK)

ax1.axhline(0.80, color=ORANGE, linestyle="--", linewidth=1.8, zorder=2)
ax1.text(
    1.46,
    0.815,
    "objectif du cahier des charges : 0,80 (non atteint)",
    ha="right",
    va="bottom",
    fontsize=10.5,
    color=ORANGE,
)
ax1.set_ylim(0, 0.9)
ax1.set_xlim(-0.55, 1.55)
ax1.set_xticks([])
ax1.set_ylabel("F1 macro sur une personne jamais vue", fontsize=11.5, color=BLUE_DARK)
ax1.set_yticks([0, 0.2, 0.4, 0.6, 0.8])
ax1.set_yticklabels(["0", "0,2", "0,4", "0,6", "0,8"], fontsize=10.5, color=GREY_DARK)
ax1.grid(axis="y", color="#e3e7ec", linewidth=0.9, zorder=0)
for side in ("top", "right"):
    ax1.spines[side].set_visible(False)
ax1.spines["left"].set_color("#b8c0ca")
ax1.spines["bottom"].set_color("#b8c0ca")
ax1.set_title("F1 macro par méthode", fontsize=14, fontweight="bold", color=BLUE_DARK, pad=12, loc="left")
ax1.legend(
    handles=[Patch(facecolor="white", edgecolor=ORANGE, linewidth=3, label="réglage retenu dans l'application")],
    loc="upper left",
    fontsize=10,
    frameon=False,
    bbox_to_anchor=(0.0, 0.99),
)

# ---- Panneau de droite : compromis erreurs repérées / fausses alertes ------------------------------------------
markers = ["s", "o", "D"]  # règles, forêt, forêt + seuil
offsets_squat = {0: (16, 8), 1: (-12, 14), 2: (-16, -6)}
offsets_arm = {0: (16, -10), 1: (14, 12), 2: (-16, 8)}
short = ["règles", "forêt", "forêt + seuil"]
for rows, color, offsets, name in ((SQUAT, BLUE_DARK, offsets_squat, "Squat"), (ARM, ORANGE, offsets_arm, "Bras")):
    for i, (_, _, detected, false_alarms, kept) in enumerate(rows):
        ax2.scatter(
            false_alarms,
            detected,
            s=190 if kept else 120,
            marker=markers[i],
            color=color,
            edgecolor="white",
            linewidth=1.5,
            zorder=4,
            alpha=1.0 if kept else 0.8,
        )
        dx, dy = offsets[i]
        ax2.annotate(
            f"{short[i]}\n{fr(false_alarms, 0) if false_alarms == int(false_alarms) else fr(false_alarms, 1)} % / "
            f"{fr(detected, 0) if detected == int(detected) else fr(detected, 1)} %",
            (false_alarms, detected),
            xytext=(dx, dy),
            textcoords="offset points",
            fontsize=9.3,
            color=color,
            ha="left" if dx > 0 else "right",
            va="center",
            linespacing=1.2,
        )
ax2.axvline(15, color="#b8c0ca", linestyle=":", linewidth=1.5, zorder=1)
ax2.text(15.8, 99, "plafond de 15 %\nde fausses alertes (squat)", fontsize=9.3, color=GREY_DARK, va="top")
ax2.set_xlim(0, 48)
ax2.set_ylim(30, 100)
ax2.set_xlabel("Fausses alertes (% des répétitions correctes signalées à tort)", fontsize=11, color=BLUE_DARK)
ax2.set_ylabel("Erreurs repérées (% des répétitions incorrectes signalées)", fontsize=11, color=BLUE_DARK)
ax2.tick_params(colors=GREY_DARK, labelsize=10.5)
ax2.grid(color="#e3e7ec", linewidth=0.9, zorder=0)
for side in ("top", "right"):
    ax2.spines[side].set_visible(False)
ax2.spines["left"].set_color("#b8c0ca")
ax2.spines["bottom"].set_color("#b8c0ca")
ax2.set_title(
    "Erreurs repérées et fausses alertes", fontsize=14, fontweight="bold", color=BLUE_DARK, pad=12, loc="left"
)
ax2.legend(
    handles=[
        Line2D([0], [0], marker="o", color="none", markerfacecolor=BLUE_DARK, markersize=11, label="Squat"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=ORANGE, markersize=11, label="Bras"),
        Line2D([0], [0], marker="s", color="none", markerfacecolor=GREY, markersize=9, label="carré : règles"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=GREY, markersize=9, label="rond : forêt"),
        Line2D([0], [0], marker="D", color="none", markerfacecolor=GREY, markersize=8, label="losange : forêt + seuil"),
    ],
    loc="lower right",
    fontsize=9.5,
    frameon=False,
)

fig.text(
    0.01,
    0.01,
    "REHAB26, validation par participant (une personne de côté, réglage imbriqué). "
    "Squat : 554 répétitions × 3 caméras ; bras : 556 × 3. Valeurs du dépôt Coach-Kine au 21 décembre 2026.",
    fontsize=9,
    color=GREY_DARK,
    ha="left",
    va="bottom",
)
fig.subplots_adjust(left=0.07, right=0.985, top=0.9, bottom=0.2, wspace=0.18)

out = Path(__file__).resolve().parent.parent / "07-resultats-modeles.png"
fig.savefig(out, dpi=200, facecolor="white")
print(out)
