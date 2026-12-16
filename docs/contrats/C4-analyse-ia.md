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
- Contrôle de la vidéo, avant toute analyse (M3.3) : fichier introuvable → INTERNAL_ERROR ; extension autre que `.mp4` / `.mov`, ou aucune image lisible → UNSUPPORTED_FORMAT ; durée arrondie au dixième > 60 s → VIDEO_TOO_LONG. Vidéo illisible : `fps` = 30 (C1) et `duration_s` = 0. Pas de contrôle de taille dans l'IA : la limite de 50 Mo (C1) est appliquée avant l'analyse, par le frontend et par l'API (`VIDEO_TOO_LARGE`).
- Suite de l'analyse (M3.4, décision 0008) : `pose.extract()` → personne absente sur plus de 50 % des images → NO_PERSON_DETECTED ; sur les images avec personne, moins de 50 % où tous les `REQUIRED_POINTS` de l'exercice ont une visibilité ≥ 0,5 → LOW_VISIBILITY ; sinon le module de l'exercice renvoie les répétitions. Toute erreur inattendue → INTERNAL_ERROR, jamais d'exception.
- Module d'exercice (`ai/exercises/<exercice>.py`, décision 0008) : `REQUIRED_POINTS` (noms C8) et une fonction `@register` de signature `fn(world, image, fps, model=None) -> list[Repetition]`, qui reçoit les tableaux bruts de `pose.extract()` et les nettoie elle-même. `analyze()` passe `model=None` jusqu'au Sprint 3 (modèle MLflow `<modèle>@production`) ; `annotated_video` reste vide jusqu'à la vidéo annotée (Sprint 2).
- Extraction de pose factice (M3.5), en attendant `pose.py` (M2.5) : avec la variable d'environnement `AI_POSE=fake`, `analyze()` remplace `pose.extract()` par un squelette synthétique au format C8 (personne debout qui lève le bras droit sur le côté toutes les 3 s ; seules la cadence et la durée viennent de la vidéo) et le signale dans les journaux. Sans cette variable, `pose.py` est utilisé. Pour les tests de bout en bout et les démonstrations seulement : jamais en ligne, ni pour l'entraînement ou le réglage des seuils.
- Analyse de bout en bout (M3.6) : sans `AI_POSE`, `analyze()` enchaîne le contrôle de la vidéo, `pose.extract()` (M2.5) et le module de l'exercice ; vérifié sur une vraie vidéo de squat (module M2.8). Bras (M3.8) : un pic de l'angle bras / tronc par répétition, étiquette de la baseline par règles en attendant le modèle (Sprint 3).
- Une répétition `incorrect` a au moins un code d'erreur du catalogue C5 ; une répétition `correct` n'en a aucun.
- `repetitions` = nombre de répétitions, `correct` = nombre de correctes : vérifiés par le schéma.
- `model_version` au format `<modèle MLflow>@<version>` (ex. `squat-classifier@3`).
- Vidéo annotée (M3.13) : après le module de l'exercice, `analyze()` écrit la vidéo annotée (`overlay.render()`, M2.14) à côté de la vidéo analysée, sous le nom `<nom>_annotee.mp4`, et met ce nom de fichier, sans dossier, dans `annotated_video` ; le backend (M4) la range dans son stockage et remplace ce nom par sa clé. Un rendu qui échoue laisse `annotated_video` vide sans faire échouer l'analyse ; `AI_ANNOTATED_VIDEO=0` coupe le rendu.
- Stub : `ai/stub.py` renvoie l'exemple officiel d'analyse réussie de l'exercice demandé (un exemple par exercice, vérifié par les tests) ; le backend l'utilise jusqu'au Sprint 3 (`AI_MODE=stub`), puis passe au vrai modèle (`AI_MODE=local`).

## Historique

| Version | Date | Changement | PR |
|---|---|---|---|
| 1.0 | J2 | Version initiale | — |
| 1.0 | 2026-12-13 | Taille des vidéos : « pas de limite » remplacé par la limite de 50 Mo de C1, contrôlée avant l'IA. Format inchangé | M1.15 |
| 1.0 | 2026-12-16 | Vidéo annotée : `analyze()` met dans `annotated_video` le nom du fichier écrit à côté de la vidéo ; le backend le range et le remplace par sa clé. Format inchangé | M3.13 |
