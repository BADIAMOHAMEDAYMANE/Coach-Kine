# Bloc IA

| Fichier | Propriétaire | Rôle |
|---|---|---|
| `core/analyze.py` | M3 | Point d'entrée `analyze(video_path, exercise) -> AnalysisResult` (contrat C4), registre d'exercices, modèle de chaque exercice chargé par l'alias `production` (`MLFLOW_TRACKING_URI`, règles en secours, nouvel essai 5 min après un échec), vidéo annotée par `overlay.render()` (`<nom>_annotee.mp4` à côté de la vidéo ; `AI_ANNOTATED_VIDEO=0` la coupe) |
| `stub.py` | M3 | Version factice de `analyze()` utilisée par le backend jusqu'au Sprint 3 |
| `core/pose.py` | M2 | Vidéo → points clés MediaPipe au format C8 |
| `core/toolkit.py` | M2 + M3 | Boîte à outils commune (C8) : chargement, nettoyage, angles, découpage par participant — **figée à J2** |
| `exercises/squat.py` | M2 | Module squat |
| `exercises/arm_abduction.py` | M3 | Module abduction du bras |
| `overlay.py` | M2 | Vidéo annotée : `render(video_path, image_points, reps, out_path, exercise)` dessine le squelette de l'exercice (squat par défaut, haut du corps pour le bras), le numéro de répétition, sa couleur (vert correcte, orange incorrecte, gris entre deux) et le nom court de l'erreur (« genoux qui rentrent »), en MP4 H.264 lisible par les navigateurs (ffmpeg d'`imageio-ffmpeg`), même cadence et même nombre d'images que l'original |
| `training/squat/`, `training/arm_abduction/` | M2, M3 | Notebooks et scripts d'entraînement, suivis dans MLflow |

**Données d'entraînement :** hors du dépôt, dans `../datasets/` (variable `KINE_DATASETS`).
**Python :** 3.11 ou 3.12 (MediaPipe n'existe pas pour 3.13+). `pip install -r requirements.txt`.

Ajouter un exercice = créer `exercises/<nom>.py`, le décorer avec `@register(Exercise.<NOM>)`,
ajouter `data/catalogs/<nom>.csv`. Aucun autre fichier à modifier.
