"""Figure 2.1 : topologie des 33 points de MediaPipe Pose (schéma de face).

Les noms et l'ordre des points sont lus dans le contrat C8 du dépôt (`contracts/coach_contracts/keypoints.py`,
tuple LANDMARKS) : l'indice d'un point est sa position dans ce tuple. Le squelette est un schéma, pas une sortie du
modèle : les positions sont dessinées à la main pour que les 33 points restent lisibles. Les connexions sont celles
de la représentation usuelle de MediaPipe Pose.
"""

import importlib.util
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[5]  # racine du dépôt Coach-Kine
OUT = Path(__file__).resolve().parents[1] / "02-topologie-mediapipe.png"

spec = importlib.util.spec_from_file_location("keypoints", ROOT / "contracts" / "coach_contracts" / "keypoints.py")
keypoints = importlib.util.module_from_spec(spec)
spec.loader.exec_module(keypoints)
NAMES = keypoints.LANDMARKS
assert len(NAMES) == 33

BLUE, MID, GREY, ORANGE = "#0b3d5c", "#1f5f8b", "#8a98a3", "#c8791a"
plt.rcParams["font.family"] = ["Helvetica", "Arial", "DejaVu Sans"]

# Positions schématiques (vue de face : la gauche de la personne est à droite de l'image)
P = {
    "nose": (0.0, 9.05),
    "left_eye_inner": (0.20, 9.35),
    "left_eye": (0.45, 9.38),
    "left_eye_outer": (0.70, 9.33),
    "right_eye_inner": (-0.20, 9.35),
    "right_eye": (-0.45, 9.38),
    "right_eye_outer": (-0.70, 9.33),
    "left_ear": (1.05, 9.15),
    "right_ear": (-1.05, 9.15),
    "mouth_left": (0.28, 8.65),
    "mouth_right": (-0.28, 8.65),
    "left_shoulder": (1.7, 7.7),
    "right_shoulder": (-1.7, 7.7),
    "left_elbow": (2.45, 5.8),
    "right_elbow": (-2.45, 5.8),
    "left_wrist": (2.7, 3.95),
    "right_wrist": (-2.7, 3.95),
    "left_pinky": (3.0, 3.45),
    "right_pinky": (-3.0, 3.45),
    "left_index": (2.75, 3.25),
    "right_index": (-2.75, 3.25),
    "left_thumb": (2.4, 3.55),
    "right_thumb": (-2.4, 3.55),
    "left_hip": (1.0, 4.6),
    "right_hip": (-1.0, 4.6),
    "left_knee": (1.15, 2.5),
    "right_knee": (-1.15, 2.5),
    "left_ankle": (1.2, 0.6),
    "right_ankle": (-1.2, 0.6),
    "left_heel": (1.1, 0.2),
    "right_heel": (-1.1, 0.2),
    "left_foot_index": (1.6, 0.0),
    "right_foot_index": (-1.6, 0.0),
}
assert set(P) == set(NAMES)
CONNECTIONS = [
    (0, 1),
    (1, 2),
    (2, 3),
    (3, 7),
    (0, 4),
    (4, 5),
    (5, 6),
    (6, 8),
    (9, 10),
    (11, 12),
    (11, 13),
    (13, 15),
    (15, 17),
    (15, 19),
    (15, 21),
    (17, 19),
    (12, 14),
    (14, 16),
    (16, 18),
    (16, 20),
    (16, 22),
    (18, 20),
    (11, 23),
    (12, 24),
    (23, 24),
    (23, 25),
    (24, 26),
    (25, 27),
    (26, 28),
    (27, 29),
    (28, 30),
    (29, 31),
    (30, 32),
    (27, 31),
    (28, 32),
]
KNEE_ANGLE_POINTS = {23, 25, 27, 24, 26, 28}  # hanche, genou, cheville des deux côtés


def group(i: int) -> str:
    if i <= 10:
        return "face"
    if i <= 22:
        return "haut"
    return "bas"


COLORS = {"face": GREY, "haut": MID, "bas": BLUE}
xy = [P[name] for name in NAMES]

fig = plt.figure(figsize=(11.0, 7.4), dpi=200)
ax = fig.add_axes([0.0, 0.02, 0.43, 0.94])
zoom = fig.add_axes([0.45, 0.50, 0.28, 0.38])
key = fig.add_axes([0.76, 0.03, 0.23, 0.92])

# Corps entier
for a, b in CONNECTIONS:
    ax.plot([xy[a][0], xy[b][0]], [xy[a][1], xy[b][1]], color="#9db3c2", lw=1.6, zorder=1)
for i, (x, y) in enumerate(xy):
    orange = i in KNEE_ANGLE_POINTS
    ax.scatter(
        [x],
        [y],
        s=95 if i > 10 else 38,
        color=ORANGE if orange else COLORS[group(i)],
        zorder=3,
        edgecolor="white",
        linewidth=0.8,
    )
    if i > 10:
        side = 1 if x >= 0 else -1
        dx = 0.28 * side if abs(x) > 0.05 else 0.3
        if i in (17, 18):
            dx, dy = 0.3 * side, -0.05
        elif i in (19, 20):
            dx, dy = 0.0, -0.42
        elif i in (21, 22):
            dx, dy = -0.12 * side, 0.32
        elif i in (29, 30):
            dx, dy = 0.0, -0.4
        elif i in (31, 32):
            dx, dy = 0.0, -0.42
        else:
            dy = 0.0
        ax.text(
            x + dx,
            y + dy,
            str(i),
            fontsize=8.5,
            color="#222222",
            ha="left" if dx > 0 else "right" if dx < 0 else "center",
            va="center",
            zorder=4,
        )
ax.add_patch(plt.Rectangle((-1.6, 8.25), 3.2, 1.4, fill=False, ec=ORANGE, lw=1.0, ls="--", zorder=0))
ax.text(0, 9.95, "visage (voir le détail)", fontsize=8.5, color=ORANGE, ha="center", va="center")
ax.text(-3.6, 8.9, "droite de la\npersonne", fontsize=8.5, color="#555555", ha="left", va="center")
ax.text(3.6, 8.9, "gauche de la\npersonne", fontsize=8.5, color="#555555", ha="right", va="center")
ax.set_xlim(-3.7, 3.7)
ax.set_ylim(-0.7, 10.4)
ax.set_aspect("equal")
ax.axis("off")

# Visage agrandi
face_idx = range(0, 11)
for a, b in CONNECTIONS:
    if a <= 10 and b <= 10:
        zoom.plot([xy[a][0], xy[b][0]], [xy[a][1], xy[b][1]], color="#9db3c2", lw=1.4, zorder=1)
for i in face_idx:
    x, y = xy[i]
    zoom.scatter([x], [y], s=52, color=GREY, zorder=3, edgecolor="white", linewidth=0.8)
    dx = 0.0
    dy = 0.14
    if i == 0:
        dy = -0.17
    elif i in (9, 10):
        dy = -0.17
    elif i in (7, 8):
        dy = 0.0
        dx = 0.1 if i == 7 else -0.1
    zoom.text(
        x + dx,
        y + dy,
        str(i),
        fontsize=8.5,
        color="#222222",
        ha="left" if i == 7 else "right" if i == 8 else "center",
        va="center",
        zorder=4,
    )
zoom.set_xlim(-1.3, 1.3)
zoom.set_ylim(8.4, 9.65)
zoom.set_aspect("equal")
zoom.set_xticks([])
zoom.set_yticks([])
for spine in zoom.spines.values():
    spine.set_color(ORANGE)
    spine.set_linestyle("--")
zoom.set_title("Visage, agrandi", fontsize=9, color=BLUE, pad=4)

# Légende et liste des noms
key.axis("off")
key.set_xlim(0, 1)
key.set_ylim(0, 1)
key.text(0.0, 0.985, "Indice et nom du point (contrat C8)", fontsize=9.2, color=BLUE, fontweight="bold", va="top")
columns = [("Visage", 0, 10), ("Bras et mains", 11, 22), ("Jambes et pieds", 23, 32)]
y = 0.945
for title, lo, hi in columns:
    key.text(0.0, y, title, fontsize=8.8, color=COLORS[group(lo)], fontweight="bold", va="top")
    y -= 0.03
    for i in range(lo, hi + 1):
        key.text(
            0.02,
            y,
            f"{i:>2}  {NAMES[i]}",
            fontsize=7.9,
            color=ORANGE if i in KNEE_ANGLE_POINTS else "#222222",
            va="top",
            family="monospace",
        )
        y -= 0.0235
    y -= 0.012
key.scatter([0.03], [0.03], s=55, color=ORANGE)
key.text(0.09, 0.03, "points de l'angle du genou", fontsize=8.2, color="#222222", va="center")

# Rappel des deux espaces de coordonnées (contrat C8)
fig.text(
    0.455,
    0.40,
    "Chaque point porte quatre valeurs : x, y, z et visibilité.",
    fontsize=9,
    color=BLUE,
    fontweight="bold",
    va="top",
)
fig.text(
    0.455,
    0.365,
    "Espace « image » : x et y normalisés par la taille de l'image\n(origine en haut à gauche), utilisé pour dessiner.\n"
    "Espace « world » : x, y, z en mètres, origine au centre des\nhanches, utilisé pour calculer les angles.\n"
    "Une image sans personne vaut NaN partout, jamais 0.",
    fontsize=8.6,
    color="#222222",
    va="top",
    linespacing=1.5,
)

fig.savefig(OUT, dpi=200, facecolor="white")
print("écrit", OUT)
