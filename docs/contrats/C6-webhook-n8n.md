# C6 — Webhook n8n

| | |
|---|---|
| Propriétaire | M1 (avec M4) |
| Consommateurs | M4 |
| Source de vérité | `contracts/coach_contracts/webhook.py` |
| Exemples | `webhook_analysis_completed.json`, `webhook_weekly_report.json` |
| Version | 1.0 (version de travail) — **en réserve** |

> **En réserve** (décision [0007](../decisions/0007-n8n-en-reserve.md)) : n8n n'est pas utilisé tant que le
> professeur ne le demande pas. Ce contrat n'est pas figé au Sprint 0 ; le backend n'envoie rien tant que
> `N8N_WEBHOOK_URL` est vide.

## Règles

- W1 `analysis.completed` : envoyé par le backend à la fin de chaque analyse ; n8n notifie le kiné.
- W2 `usage.weekly_report` : construit par n8n chaque lundi à partir de `GET /admin/usage`.
- Uniquement des identifiants et des chiffres : jamais de nom, d'e-mail, de commentaire ni de vidéo.
- URL du webhook dans la variable `N8N_WEBHOOK_URL`.

## Historique

| Version | Date | Changement | PR |
|---|---|---|---|
| 1.0 | J2 | Version initiale | — |
