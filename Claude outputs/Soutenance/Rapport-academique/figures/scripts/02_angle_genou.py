"""Figure 2.2 : angle du genou à partir de trois points (hanche, genou, cheville).

Schéma illustratif (vue de profil) : les positions et les angles dessinés ne sont pas des mesures. La formule est
celle de `joint_angle` dans `ai/core/toolkit.py` : angle au point b entre les segments b->a et b->c, par le produit
scalaire, 180° quand les segments sont alignés.
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Arc

OUT = Path(__file__).resolve().parents[1] / "02-angle-genou.png"
BLUE, MID, GREY, ORANGE = "#0b3d5c", "#1f5f8b", "#8a98a3", "#c8791a"
plt.rcParams["font.family"] = ["Helvetica", "Arial", "DejaVu Sans"]


def angle_at(a, b, c):
    u, v = np.array(a) - np.array(b), np.array(c) - np.array(b)
    return np.degrees(np.arccos(np.clip(u @ v / (np.linalg.norm(u) * np.linalg.norm(v)), -1, 1)))


def draw_leg(ax, hip, knee, ankle, title, label_offset, arc_radius=0.9, knee_dx=0.25):
    hip, knee, ankle = map(np.array, (hip, knee, ankle))
    ax.plot(*zip(hip, knee, ankle), color=BLUE, lw=4, solid_capstyle="round", zorder=2)
    # segments de référence en pointillé : b->a et b->c
    ax.plot(*zip(knee, hip), color=MID, lw=1.2, ls=(0, (4, 3)), zorder=1)
    for point, name, dx, dy in (
        (hip, "a : hanche (23)", -0.15, 0.1),
        (knee, "b : genou (25)", knee_dx, 0.0),
        (ankle, "c : cheville (27)", 0.2, -0.05),
    ):
        ax.scatter(*point, s=120, color=ORANGE, zorder=4, edgecolor="white", linewidth=1)
        ax.text(
            point[0] + dx,
            point[1] + dy,
            name,
            fontsize=10,
            color="#222222",
            ha="right" if dx < 0 else "left",
            va="center",
        )
    theta = angle_at(hip, knee, ankle)
    start = np.degrees(np.arctan2(*(ankle - knee)[::-1]))
    end = np.degrees(np.arctan2(*(hip - knee)[::-1]))
    lo, hi = sorted((start, end))
    if hi - lo > 180:
        lo, hi = hi, lo + 360
    ax.add_patch(Arc(knee, 2 * arc_radius, 2 * arc_radius, theta1=lo, theta2=hi, color=ORANGE, lw=2, zorder=3))
    mid = np.radians((lo + hi) / 2)
    ax.text(
        knee[0] + (arc_radius + label_offset) * np.cos(mid),
        knee[1] + (arc_radius + label_offset) * np.sin(mid),
        "θ",
        fontsize=14,
        color=ORANGE,
        ha="center",
        va="center",
        fontweight="bold",
    )
    ax.set_title(title, fontsize=11, color=BLUE, pad=8)
    ax.set_aspect("equal")
    ax.axis("off")
    return theta


fig = plt.figure(figsize=(10.5, 6.2), dpi=200)
left = fig.add_axes([0.02, 0.30, 0.46, 0.62])
right = fig.add_axes([0.50, 0.30, 0.48, 0.62])

# Jambe tendue : points alignés, θ = 180° (valeurs dessinées sans échelle)
left_theta = draw_leg(
    left, (-0.15, 5.0), (0.0, 2.6), (-0.1, 0.2), "Jambe presque tendue : θ proche de 180°", 0.3, 0.8, knee_dx=0.3
)
left.set_xlim(-2.6, 3.0)
left.set_ylim(-0.4, 5.6)
left.text(-2.0, -0.3, "schéma : positions dessinées, non mesurées", fontsize=8, color=GREY, va="bottom")

# Flexion : θ < 180° (valeur illustrative d'environ 100°)
right_theta = draw_leg(right, (-1.6, 3.7), (0.7, 2.5), (-0.5, 0.2), "Genou fléchi : θ inférieur à 180°", 0.3, 0.9)
right.set_xlim(-3.0, 3.4)
right.set_ylim(-0.4, 5.0)
right.text(-2.8, -0.3, "schéma : valeur d'angle illustrative", fontsize=8, color=GREY, va="bottom")

# Formule et lecture
box = fig.add_axes([0.04, 0.02, 0.92, 0.24])
box.axis("off")
box.add_patch(plt.Rectangle((0, 0), 1, 1, transform=box.transAxes, fc="#f1f5f8", ec=MID, lw=1))
box.text(
    0.02,
    0.86,
    "Calcul de l'angle au point b (fonction joint_angle, ai/core/toolkit.py)",
    fontsize=10.2,
    color=BLUE,
    fontweight="bold",
    va="top",
    transform=box.transAxes,
)
box.text(
    0.02,
    0.60,
    "u = a − b          v = c − b          cos θ = (u · v) / (‖u‖ · ‖v‖)          θ = arccos(cos θ), en degrés",
    fontsize=11.5,
    color="#111111",
    va="top",
    transform=box.transAxes,
    family="DejaVu Sans",
)
box.text(
    0.02,
    0.28,
    "a, b, c : coordonnées x, y, z de la hanche, du genou et de la cheville (espace « world », en mètres).\n"
    "θ = 180° quand les trois points sont alignés ; θ diminue quand le genou se fléchit ; NaN si un des trois points manque.",
    fontsize=9.2,
    color="#222222",
    va="top",
    transform=box.transAxes,
    linespacing=1.5,
)

fig.savefig(OUT, dpi=200, facecolor="white")
print("écrit", OUT, round(left_theta, 1), round(right_theta, 1))
