# C8 — Boîte à outils IA

| | |
|---|---|
| Propriétaire | M2 + M3 |
| Consommateurs | M2, M3 |
| Source de vérité | `contracts/coach_contracts/keypoints.py`, `contracts/coach_contracts/mlflow_conventions.py`, `ai/core/toolkit.py` |
| Exemples | — |
| Version | 1.0 (validée par M2 en M2.2, à figer à J2 avec M3) |

## Règles

- Points clés : float32 `(images, 33, 4)` = x, y, z, visibilité ; noms et indices MediaPipe (`LANDMARKS`).
- Deux espaces : `image` (x, y normalisés par la taille de l'image, y vers le bas) pour dessiner ; `world` (mètres, centré sur les hanches) pour les angles.
- En espace `image`, x et y sont dans [0, 1] quand le point est dans le cadre, **en dehors quand il en sort** (MediaPipe extrapole) : ne pas les borner.
- Visibilité dans [0, 1] (probabilité estimée par MediaPipe).
- Image sans personne détectée = NaN partout, **jamais 0** (vérifié par `validate_keypoints`).
- Fonctions communes figées à J2 : `load_rehab26`, `clean`, `normalize`, `joint_angle`, `participant_split`.
- `load_rehab26(exercise, datasets_dir, space="world")` renvoie `(séquences, répétitions)` : une séquence C8 par personne
  et par caméra ; une ligne de répétitions par répétition et par caméra, colonnes `seq` (position de la séquence),
  `person`, `cam`, `view` (orientation en °), `rep`, `start`, `end` (images, incluses), `label`, `errors` (codes C5).
- MLflow : expériences `squat-classifier` et `arm-abduction-classifier`, alias `production`, métriques obligatoires `f1_macro`, `recall_incorrect`, `rep_count_mae` (+ `f1_<CODE>`), tags `owner`, `dataset`, `split`.
- Évaluation toujours par participant (GroupKFold).
- Serveur MLflow lu dans `MLFLOW_TRACKING_URI` : conteneur `mlflow` du Compose au Sprint 1, MLflow hébergé par DagsHub à partir du Sprint 2 (identifiants dans `MLFLOW_TRACKING_USERNAME` / `MLFLOW_TRACKING_PASSWORD`).

## Sources de points clés (validées en M2.2)

| Source | Espace `image` | Espace `world` | Écarts avec le contrat, et qui les corrige |
|---|---|---|---|
| MediaPipe Pose 1.2.2, API Tasks (`PoseLandmarker`), utilisée par `pose.py` | `pose_landmarks` | `pose_world_landmarks` | Le champ `presence` n'est pas conservé ; personne non détectée → `pose.py` écrit NaN |
| REHAB26 (`datasets/rehab26/mediapipe/ex<N>/`) | `*_2d.npy` | `*_3d.npy` | Livré en **float64**, avec des images sans personne codées **0** (701 images sur 214 097 pour le squat) ; coordonnées `image` de −1,78 à 2,51. `toolkit.load_rehab26` convertit en float32 et remplace les 0 par NaN |

L'ancienne API `mp.solutions.pose` n'existe plus dans MediaPipe 1.2.2 : `pose.py` utilise `PoseLandmarker`, qui demande un fichier de modèle `.task`.

## Historique

| Version | Date | Changement | PR |
|---|---|---|---|
| 1.0 | J2 | Version initiale | — |
| 1.0 | 2026-11-06 | M2.2 : format confronté à REHAB26 et à MediaPipe 1.2.2 ; coordonnées `image` hors de [0, 1] autorisées (déjà le cas dans `validate_keypoints`, désormais écrit) ; sources documentées ; tests des cas réels. Format inchangé | M2.2 |
