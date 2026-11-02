# Backend (propriétaire : M4)

API FastAPI + PostgreSQL ; l'analyse IA tourne dans le même processus, en tâche de fond.
Contrats produits : **C2** (API), **C3** (base de données).
Contrats consommés : C4 (analyse IA), C5 (catalogues de messages), C7 (données de démo) ; C6 (webhook n8n) en réserve.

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
│       ├── storage.py   interface de stockage des vidéos (local au Sprint 1, Supabase Storage au Sprint 2)
│       ├── catalog.py   traduit les codes d'erreur en messages (data/catalogs/)
│       └── webhook.py   événements C6, envoyés seulement si N8N_WEBHOOK_URL est renseignée (n8n en réserve)
└── tests/               dont les tests d'autorisation (l'admin ne voit aucune vidéo)
```

Les schémas de requête et de réponse viennent de `coach_contracts.api` : ne pas les redéfinir ici.

## Règles qui permettent la mise en ligne sans changer le code

En ligne, l'API tourne dans un Space Hugging Face (Docker, port 7860), avec la base et les vidéos chez Supabase
(détail : [infra/README.md](../infra/README.md)).

- **Configuration par variables d'environnement** uniquement : `DATABASE_URL`, `JWT_SECRET`, `ALLOWED_ORIGINS`,
  `AI_MODE`, `STORAGE_BACKEND`, `SUPABASE_URL`, `SUPABASE_SERVICE_KEY`, `MLFLOW_TRACKING_URI`. Jamais de `localhost` dans le code.
- **Stockage des vidéos derrière une interface** (`save`, `open`, `delete`) : dossier local au Sprint 1,
  implémentation Supabase Storage au Sprint 2 (`STORAGE_BACKEND=supabase`). Rien n'est écrit sur le disque du Space.
- **Accès à la base regroupé dans une couche unique** : si le test de M1 montre que le Space ne peut pas joindre
  PostgreSQL (ports sortants limités à 80, 443, 8080), cette couche passera par l'API REST de Supabase.
- **CORS piloté par `ALLOWED_ORIGINS`** : en ligne, l'adresse Vercel du frontend.
- **Upload reçu directement du navigateur** (multipart sur `POST /videos`), vidéos ≤ 50 Mo (contrat C1).
