# C4 — Entrée et sortie de l'IA

| | |
|---|---|
| Propriétaire | M3 (avec M2) |
| Consommateurs | M2, M4, M5 |
| Source de vérité | `contracts/coach_contracts/analysis.py` |
| Exemples | `analysis_result_done.json` (squat), `analysis_result_done_arm_abduction.json` (bras), `analysis_result_failed.json` |
| Version | 1.0 (version de travail, à figer à J2) |

## Règles

- Entrée : `analyze(video_path: str, exercise: Exercise) -> AnalysisResult` (protocole `Analyzer`).
- Un échec prévisible ne lève pas d'exception : `status = "failed"` et `failure.code` parmi NO_PERSON_DETECTED, LOW_VISIBILITY, VIDEO_TOO_LONG, UNSUPPORTED_FORMAT, INTERNAL_ERROR.
- Contrôle de la vidéo, avant toute analyse (M3.3) : fichier introuvable → INTERNAL_ERROR ; extension autre que `.mp4` / `.mov`, ou aucune image lisible → UNSUPPORTED_FORMAT ; durée arrondie au dixième > 60 s → VIDEO_TOO_LONG. Vidéo illisible : `fps` = 30 (C1) et `duration_s` = 0. Taille > 50 Mo : pas encore de code d'échec (à décider en équipe).
- Une répétition `incorrect` a au moins un code d'erreur du catalogue C5 ; une répétition `correct` n'en a aucun.
- `repetitions` = nombre de répétitions, `correct` = nombre de correctes : vérifiés par le schéma.
- `model_version` au format `<modèle MLflow>@<version>` (ex. `squat-classifier@3`).
- Stub : `ai/stub.py` renvoie l'exemple officiel d'analyse réussie de l'exercice demandé (un exemple par exercice, vérifié par les tests) ; le backend l'utilise jusqu'au Sprint 3 (`AI_MODE=stub`), puis passe au vrai modèle (`AI_MODE=local`).

## Historique

| Version | Date | Changement | PR |
|---|---|---|---|
| 1.0 | J2 | Version initiale | — |
