# coach-contracts

Package Python partagé qui définit **tous les formats échangés entre les blocs**.
Le guide lisible est dans [docs/contrats/](../docs/contrats/README.md).

```bash
pip install -e "./contracts[dev]"     # une fois, depuis la racine du dépôt
pytest contracts/tests                # vérifie exemples, catalogues et schéma JSON
python -m coach_contracts.export_schema   # après toute modification d'un modèle : régénère contracts/schemas/
```

Le frontend Next.js génère ses types TypeScript depuis `schemas/coach_contracts.schema.json` (`npm run gen:types`).

| Module | Contrat | Contenu |
|---|---|---|
| `conventions.py` | C1 | Énumérations (rôles, exercices, statuts), limites vidéo, version de schéma |
| `api.py` | C2 | Requêtes et réponses de l'API |
| `analysis.py` | C4 | `AnalysisResult`, `Repetition`, codes d'échec, protocole `Analyzer` |
| `catalog.py` | C5 | Format et chargement des catalogues de messages |
| `webhook.py` | C6 | Événements envoyés à n8n |
| `seed.py` | C7 | Données de démonstration |
| `keypoints.py`, `mlflow_conventions.py` | C8 | Format des points clés, conventions MLflow |

Le contrat C3 (schéma de la base) est interne au backend : il est décrit dans
`docs/contrats/C3-base-de-donnees.md` et implémenté dans `backend/app/models.py`.

`examples/` contient un exemple valide par format : ce sont aussi les versions factices
utilisées par le frontend (mode mock) et par le backend (stub IA).
