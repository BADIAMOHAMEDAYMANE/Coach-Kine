# C3 — Base de données

| | |
|---|---|
| Propriétaire | M4 |
| Consommateurs | M1 (Compose) |
| Source de vérité | `backend/app/models.py` (interne au backend) |
| Exemples | — |
| Version | 1.0 (version de travail, à figer à J2) |

## Règles

- Tables : `users`, `patient_links`, `programs`, `videos`, `analyses`, `comments`, `usage_events`.
- `analyses.result_json` stocke l'`AnalysisResult` (C4) tel quel ; `analyses.model_version` en est extrait.
- `usage_events` (user_id, type, valeur, date) est la **seule** source de l'espace admin.
- Les vidéos ne sont pas en base : seul leur chemin dans le stockage y figure (dossier local, Supabase Storage en ligne).
- En ligne, la base est hébergée par Supabase (PostgreSQL) ; le schéma reste le même qu'en local.

## Historique

| Version | Date | Changement | PR |
|---|---|---|---|
| 1.0 | J2 | Version initiale | — |
