# Workflows n8n (propriétaire : M1) — en réserve

> **n8n n'est pas utilisé** tant que le professeur ne le demande pas (décision
> [0007](../docs/decisions/0007-n8n-en-reserve.md)). Le service est commenté dans `docker-compose.yml`
> et le contrat C6 reste en réserve. Ce dossier décrit ce qui serait fait s'il est réactivé.

| Workflow | Déclencheur | Événement (contrat C6) |
|---|---|---|
| W1 — Notification du kiné | Webhook appelé par le backend | `analysis.completed` |
| W2 — Rapport d'usage hebdomadaire | Planifié (lundi 8 h), appelle `GET /admin/usage` | `usage.weekly_report` |

Les workflows seraient exportés en JSON dans `workflows/` (menu n8n « Download ») et réimportés au démarrage.

Tester W1 sans backend :

```bash
curl -X POST http://localhost:5678/webhook/analysis-completed \
     -H "Content-Type: application/json" \
     -d @../contracts/examples/webhook_analysis_completed.json
```
