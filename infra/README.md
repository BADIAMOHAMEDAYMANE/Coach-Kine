# Déploiement (propriétaire : M1)

> **Plan retenu : plateformes gratuites** (décision [0006](../docs/decisions/0006-plan-de-deploiement.md), acceptée).
> Les Sprints 0 à 2 se font **en local** (`docker compose up`, stubs) : personne n'a besoin du déploiement
> pour travailler. Premier déploiement en ligne à **J18** ; `docker compose up` reste le plan B de la démo.

## Vue d'ensemble

```
                         ┌────────────────────────────┐
  Navigateur ──pages────►│ ① Vercel : Next.js          │  M5 (contenu) · M1 (projet)
  patient / kiné / admin └────────────────────────────┘
      │
      │ API + upload direct de la vidéo (jamais via Vercel)
      ▼
┌──────────────────────────────────┐        ┌──────────────────────────────────┐
│ ② Hugging Face Space (Docker)    │───────►│ ③ Supabase PostgreSQL : tables   │  M4
│ FastAPI + analyze() + modèles    │───────►│ ④ Supabase Storage : vidéos      │  M4
│ M4 (API) · M2, M3 (IA) · M1 (Space)│       └──────────────────────────────────┘
└──────────────────────────────────┘
      ▲ charge le modèle « production »
┌──────────────────────────────────┐        ┌──────────────────────────────────┐
│ ⑤ DagsHub : MLflow               │◄───────│ PC de M2 et M3 : entraînements   │
└──────────────────────────────────┘        └──────────────────────────────────┘
⑥ GitHub Actions : à chaque fusion sur main, tests puis mise à jour du Space (Vercel se met à jour seul)
```

## Les éléments et leurs responsables

| # | Élément | Plateforme | Ce qui y tourne | Met en place | Responsable du contenu | Quand |
|---|---|---|---|---|---|---|
| ① | Interface | **Vercel** (Hobby, gratuit) | Next.js, dossier `frontend/` | M1 : projet Vercel relié au dépôt | **M5** | J17–J18 |
| ② | API + IA | **Hugging Face Space Docker** (CPU basic, gratuit) | FastAPI, `analyze()`, modèles | M1 : Space, `infra/backend.Dockerfile`, secrets | **M4** (API), **M2 / M3** (IA) | Test S1, en ligne J18 |
| ③ | Base de données | **Supabase PostgreSQL** (gratuit) | Tables du contrat C3 | M1 : projet Supabase, région Europe | **M4** | Sprint 2 |
| ④ | Stockage des vidéos | **Supabase Storage** (bucket privé) | Vidéos ≤ 50 Mo | M1 : bucket `videos` | **M4** : `storage.py` (implémentation Supabase) | Sprint 2 |
| ⑤ | Suivi des modèles | **DagsHub** (MLflow hébergé) | Expériences, registre des modèles | M1 : dépôt DagsHub, accès M2 / M3 | **M2** (squat), **M3** (bras) | Sprint 2 |
| ⑥ | Déploiement continu | **GitHub Actions** | Tests puis push vers le Space | **M1** | M1 | J18 |

**Règle :** M1 crée les comptes et branche les plateformes ; chaque membre reste responsable de ce qu'il y met.
Les secrets ne circulent jamais par message ni dans le code.

## Configuration par plateforme

| Plateforme | Variables (secrets en gras) | Où les saisir |
|---|---|---|
| Vercel | `NEXT_PUBLIC_API_URL` = adresse du Space, `NEXT_PUBLIC_MOCK=0` | Vercel → Settings → Environment Variables |
| Space Hugging Face | **`DATABASE_URL`**, **`JWT_SECRET`**, `ALLOWED_ORIGINS` = adresse Vercel, `AI_MODE`, `STORAGE_BACKEND=supabase`, `SUPABASE_URL`, **`SUPABASE_SERVICE_KEY`**, `MLFLOW_TRACKING_URI`, `MLFLOW_TRACKING_USERNAME`, **`MLFLOW_TRACKING_PASSWORD`** | Space → Settings → Variables and secrets |
| GitHub Actions | **`HF_TOKEN`** (jeton d'écriture Hugging Face) | Dépôt → Settings → Secrets and variables → Actions |
| PC de M2 / M3 | `MLFLOW_TRACKING_URI`, `MLFLOW_TRACKING_USERNAME`, **`MLFLOW_TRACKING_PASSWORD`** | Fichier `.env` local, jamais versionné |

Le code ne change pas entre le local et la mise en ligne : seules ces valeurs changent (`.env.example`).

## Le Space Hugging Face

- Hugging Face exige désormais l'offre PRO (9 $/mois, carte bancaire) pour **créer** un Space Docker
  (documentation officielle, vérifiée le 2026-11-02). Nous réutilisons donc un **Space Docker existant d'un membre**,
  créé avant ce changement : il sera renommé `coach-kine-api` au moment du premier déploiement (J17).
  **Ne jamais supprimer ce Space** : il ne pourrait pas être recréé gratuitement.
- Le Space est **public** (le navigateur doit pouvoir l'appeler) ; tous les secrets restent dans ses « Secrets ».
- Le Space écoute sur le port **7860** (`app_port: 7860` dans son `README.md`, `sdk: docker`).
- Son disque n'est **pas persistant** : rien n'y est stocké, tout va dans Supabase.
- Ses requêtes sortantes sont limitées aux ports **80, 443 et 8080** (documentation Hugging Face). La connexion à
  PostgreSQL (pooler Supabase, port 5432 ou 6543) doit donc être **testée au Sprint 1** (ci-dessous).
  Supabase Storage et DagsHub passent par HTTPS (443) : ils ne sont pas concernés.

### Test de faisabilité (M1, Sprint 1, avant J10)

1. Pousser sur le Space une petite application FastAPI qui ouvre une connexion PostgreSQL au pooler Supabase
   (port 6543, puis 5432) et dépose un fichier dans Supabase Storage.
2. Lire le résultat dans les journaux du Space, puis remettre le Space dans son état d'origine (`git revert`).
3. Noter le résultat dans la décision 0006 et le présenter à la démo interne de J10.

Si la connexion PostgreSQL est bloquée, M4 accède à la base par l'**API REST de Supabase** (HTTPS) en production,
derrière la même couche d'accès aux données ; le reste du plan ne change pas.

## Limites des offres gratuites (pages officielles, 2026-11-02)

| Plateforme | Limite | Conséquence |
|---|---|---|
| Vercel Hobby | Usage non commercial ; requêtes limitées à 4,5 Mo | Upload direct vers le Space, jamais via Next.js |
| Hugging Face CPU basic | 2 vCPU, 16 Go de RAM, disque non persistant ; veille après 48 h sans visite | Réveiller le Space avant chaque démo |
| Supabase Free | Base 500 Mo, stockage 1 Go, **50 Mo par fichier** ; pause après 1 semaine sans activité | Vidéos ≤ 50 Mo (contrat C1) ; ouvrir le projet chaque semaine |
| DagsHub Free | Dépôts privés pour usage non commercial ; 100 expériences suivies en dépôt privé | Largement suffisant pour 2 modèles |

## Calendrier

| Quand | Qui | Quoi |
|---|---|---|
| Sprints 0–2 | Tous | Développement en local (`docker compose up`, stubs) |
| Sprint 1 | M1 | Test de faisabilité du Space (PostgreSQL, Storage) ; résultat présenté à J10 |
| Sprint 2 | M1 | Comptes Vercel, Supabase, DagsHub ; `infra/backend.Dockerfile` ; job de déploiement GitHub Actions |
| Sprint 2 | M4 | Implémentation Supabase de `storage.py` ; tables créées sur Supabase |
| Sprint 2 | M2, M3 | `MLFLOW_TRACKING_URI` vers DagsHub ; modèles v1 publiés |
| J17–J18 | M1, M5 | Renommer le Space, premier déploiement (`AI_MODE=stub`), Vercel branché sur le Space |
| Sprint 3 | M1, M4, M3 | `AI_MODE=local` en ligne ; modèles chargés depuis DagsHub (alias `production`) |
| Sprint 4 | M1 | Réveiller le Space et Supabase avant chaque démo ; plan B local prêt |

## Plans de secours

1. **`docker compose up` en local** : toujours prêt, c'est le plan B du jour de la démonstration.
2. **Offre PRO Hugging Face** (9 $/mois, carte bancaire) si le Space existant devenait inutilisable.
3. **Analyse de pose dans le navigateur** (MediaPipe JavaScript) et API légère sur un hébergeur gratuit à 512 Mo
   de RAM : retenue seulement si les deux options précédentes échouent.

## Fichiers (Sprint 2)

```
infra/
├── backend.Dockerfile    Python 3.11 + backend + ai + contracts, port 7860 (Space Hugging Face)
└── frontend.Dockerfile   build Next.js standalone, pour la démo complète en local (Vercel construit lui-même)
```

n8n est **en réserve** (décision [0007](../docs/decisions/0007-n8n-en-reserve.md)) : il n'est pas déployé.
