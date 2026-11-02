# C2 — API REST

| | |
|---|---|
| Propriétaire | M4 (avec M5) |
| Consommateurs | M5, M1 (n8n) |
| Source de vérité | `contracts/coach_contracts/api.py` |
| Exemples | `video_detail.json` |
| Version | 1.0 (version de travail, à figer à J2) |

## Règles

- Toutes les réponses d'erreur ont le format `ApiError` : `{"code": "FORBIDDEN", "detail": "…"}`.
- Authentification : `Authorization: Bearer <jwt>` ; le rôle est vérifié côté API à chaque route.
- Routes : `POST /auth/login` · `GET /me` · `POST /videos` (multipart) · `GET /videos` · `GET /videos/{id}` → `VideoDetail` · `POST /videos/{id}/comments` · `GET /kine/patients` · `POST /kine/patients` · `PUT /kine/patients/{id}/program` · `GET /me/program` · `GET /admin/usage` → `UsageStats` · `GET /admin/users` · `PATCH /admin/users/{id}` · `GET /health`.
- Les routes `/admin/*` ne renvoient jamais de vidéo, de résultat, de commentaire ni de nom de patient.
- Le détail complet est publié par FastAPI sur `/docs` (OpenAPI).
- Côté frontend (Next.js), les mêmes schémas existent en TypeScript dans `frontend/src/types/contracts.ts`, générés depuis le contrat.
- **Upload :** le navigateur envoie la vidéo directement à `POST /videos` (multipart), jamais via une route Next.js.
- **CORS :** domaines autorisés lus dans `ALLOWED_ORIGINS` (inutile en Plan 1, domaine Vercel en Plan 2).

## Historique

| Version | Date | Changement | PR |
|---|---|---|---|
| 1.0 | J2 | Version initiale | — |
