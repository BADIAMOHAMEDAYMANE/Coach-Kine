# Backend (propriétaire : M4)

API FastAPI + PostgreSQL ; l'analyse IA tourne dans le même processus, en tâche de fond.
Contrats produits : **C2** (API), **C3** (base de données).
Contrats consommés : C4 (analyse IA), C5 (catalogues de messages), C6 (webhook n8n), C7 (données de démo).

Structure prévue (à créer au Sprint 1) :

```
backend/
├── app/
│   ├── main.py          application FastAPI, /health, CORS (ALLOWED_ORIGINS)
│   ├── config.py        lecture de toutes les variables d'environnement
│   ├── db.py            connexion PostgreSQL (SQLAlchemy, DATABASE_URL)
│   ├── models.py        tables (contrat C3)
│   ├── auth.py          JWT, mots de passe hachés, dépendances par rôle
│   ├── routers/         auth, videos, kine, patients, admin
│   └── services/
│       ├── analysis.py  tâche de fond ; AI_MODE=stub → ai.stub.analyze, AI_MODE=local → ai.core.analyze.analyze
│       ├── storage.py   interface de stockage des vidéos (local maintenant, Supabase si Plan 2)
│       ├── catalog.py   traduit les codes d'erreur en messages (data/catalogs/)
│       └── webhook.py   envoie les événements C6 à n8n
└── tests/               dont les tests d'autorisation (l'admin ne voit aucune vidéo)
```

Les schémas de requête et de réponse viennent de `coach_contracts.api` : ne pas les redéfinir ici.

## Règles qui gardent les deux plans de déploiement possibles

- **Configuration par variables d'environnement** uniquement : `DATABASE_URL`, `JWT_SECRET`, `ALLOWED_ORIGINS`,
  `AI_MODE`, `STORAGE_BACKEND`, `MLFLOW_TRACKING_URI`, `N8N_WEBHOOK_URL`. Jamais de `localhost` dans le code.
- **Stockage des vidéos derrière une interface** (`save`, `open`, `delete`) : une seule implémentation au départ
  (dossier local) ; une implémentation Supabase Storage ne sera ajoutée que si le Plan 2 est retenu.
- **CORS piloté par `ALLOWED_ORIGINS`** : inutile en Plan 1 (même domaine), domaine Vercel en Plan 2.
- **Upload reçu directement du navigateur** (multipart sur `POST /videos`).
