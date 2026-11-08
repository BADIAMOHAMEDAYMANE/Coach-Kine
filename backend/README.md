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

## Utiliser Supabase

Déjà en place : `app/config.py` (variables), `app/db.py` (SQLAlchemy + psycopg 3) et `app/services/storage.py`
(`LocalStorage`, `SupabaseStorage` par l'API REST de Storage, avec `httpx` ; aucun SDK Supabase).
L'authentification reste celle du backend (JWT, contrat C2) : Supabase Auth n'est pas utilisé.

Dans le `.env` à la racine du dépôt (jamais versionné) :

| Variable | Où la trouver dans Supabase |
|---|---|
| `DATABASE_URL` | Bouton **Connect** → chaîne du **Session pooler** (port 5432) ou du **Transaction pooler** (port 6543). Pas la « Direct connection » : elle n'est joignable qu'en IPv6. Encoder les caractères spéciaux du mot de passe (`@` → `%40`). |
| `STORAGE_BACKEND` | `supabase` (sinon `local`, dossier `STORAGE_DIR`) |
| `SUPABASE_URL` | Project Settings → API : `https://<projet>.supabase.co` |
| `SUPABASE_SERVICE_KEY` | Project Settings → API Keys : clé `service_role` (ou clé secrète `sb_secret_…`). Donne tous les droits : backend uniquement. |
| `SUPABASE_BUCKET` | Facultative, `videos` par défaut : bucket **privé** créé dans Storage. |

Les adresses `postgresql://…` copiées depuis Supabase sont acceptées telles quelles (passage automatique à psycopg 3) ;
les requêtes préparées sont désactivées pour rester compatibles avec le pooler en mode transaction.

Vérifier les accès (dépose puis supprime un petit fichier `healthcheck/…` dans le bucket) :

```powershell
cd backend
python -m app.check_connections     # « Base OK » et « Stockage OK » attendus
python -m pytest                    # tests du backend, sans réseau (SQLite, Storage simulé)
```
