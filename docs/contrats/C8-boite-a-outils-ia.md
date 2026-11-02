# C8 — Boîte à outils IA

| | |
|---|---|
| Propriétaire | M2 + M3 |
| Consommateurs | M2, M3 |
| Source de vérité | `contracts/coach_contracts/keypoints.py`, `contracts/coach_contracts/mlflow_conventions.py`, `ai/core/toolkit.py` |
| Exemples | — |
| Version | 1.0 (version de travail, à figer à J2) |

## Règles

- Points clés : float32 `(images, 33, 4)` = x, y, z, visibilité ; noms et indices MediaPipe (`LANDMARKS`).
- Deux espaces : `image` (x, y dans [0, 1], y vers le bas) pour dessiner ; `world` (mètres, centré sur les hanches) pour les angles.
- Image sans personne détectée = NaN partout, **jamais 0** (vérifié par `validate_keypoints`).
- Fonctions communes figées à J2 : `load_rehab26`, `clean`, `normalize`, `joint_angle`, `participant_split`.
- MLflow : expériences `squat-classifier` et `arm-abduction-classifier`, alias `production`, métriques obligatoires `f1_macro`, `recall_incorrect`, `rep_count_mae` (+ `f1_<CODE>`), tags `owner`, `dataset`, `split`.
- Évaluation toujours par participant (GroupKFold).
- Serveur MLflow lu dans `MLFLOW_TRACKING_URI` : conteneur `mlflow` du Compose au Sprint 1, MLflow hébergé par DagsHub à partir du Sprint 2 (identifiants dans `MLFLOW_TRACKING_USERNAME` / `MLFLOW_TRACKING_PASSWORD`).

## Historique

| Version | Date | Changement | PR |
|---|---|---|---|
| 1.0 | J2 | Version initiale | — |
