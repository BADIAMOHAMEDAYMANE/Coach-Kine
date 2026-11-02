# Workflows n8n (propriétaire : M1)

| Workflow | Déclencheur | Événement (contrat C6) |
|---|---|---|
| W1 — Notification du kiné | Webhook appelé par le backend | `analysis.completed` |
| W2 — Rapport d'usage hebdomadaire | Planifié (lundi 8 h), appelle `GET /admin/usage` | `usage.weekly_report` |

Les workflows sont exportés en JSON dans `workflows/` (menu n8n « Download ») et réimportés au démarrage.

Tester W1 sans backend :

```bash
curl -X POST http://localhost:5678/webhook/analysis-completed \
     -H "Content-Type: application/json" \
     -d @../contracts/examples/webhook_analysis_completed.json
```
