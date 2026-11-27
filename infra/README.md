# Déploiement (propriétaire : M1)

> **Plan retenu : une machine virtuelle Azure** pour l'API, l'IA (les modèles), la base de données et les vidéos ;
> Vercel pour l'interface ; DagsHub pour le suivi des modèles. Ce plan **remplace le Space Hugging Face et Supabase**
> de la décision [0006](../docs/decisions/0006-plan-de-deploiement.md) : décision [0010](../docs/decisions/0010-machine-virtuelle-azure.md).
> Les Sprints 0 à 2 se font **en local** (`docker compose up`, stubs) : personne n'a besoin du déploiement
> pour travailler. Premier déploiement en ligne à **J18** ; `docker compose up` reste le plan B de la démo.

## Vue d'ensemble

```
                         ┌────────────────────────────┐
  Navigateur ──pages────►│ ① Vercel : Next.js          │  M5 (contenu) · M1 (projet)
  patient / kiné / admin └────────────────────────────┘
      │
      │ HTTPS : API + upload direct de la vidéo (jamais via Vercel)
      ▼
┌────────────────────────────────────────────────────────────────┐
│ ② Machine virtuelle Azure (Ubuntu, Docker Compose)             │  M1 (VM)
│                                                                │
│   Caddy (HTTPS, port 443) ──► FastAPI + analyze() + modèles    │  M4 (API) · M2, M3 (IA)
│                              ├──► ③ PostgreSQL (conteneur)     │  M4
│                              └──► ④ Volume « videos » (disque) │  M4
└────────────────────────────────────────────────────────────────┘
      ▲ charge le modèle « production » (DagsHub)
┌──────────────────────────────────┐        ┌──────────────────────────────────┐
│ ⑤ DagsHub : MLflow               │◄───────│ PC de M2 et M3 : entraînements   │
└──────────────────────────────────┘        └──────────────────────────────────┘
⑥ GitHub Actions : à chaque fusion sur main, tests puis mise à jour de la VM par SSH (Vercel se met à jour seul)
```

## Les éléments et leurs responsables

| # | Élément | Plateforme | Ce qui y tourne | Met en place | Responsable du contenu | Quand |
|---|---|---|---|---|---|---|
| ① | Interface | **Vercel** (Hobby, gratuit) | Next.js, dossier `frontend/` | M1 : projet Vercel relié au dépôt | **M5** | J17–J18 |
| ② | API + IA | **Machine virtuelle Azure** (Docker Compose) | Caddy (HTTPS), FastAPI, `analyze()`, modèles | M1 : VM, Docker, `infra/docker-compose.prod.yml`, `.env` de la VM | **M4** (API), **M2 / M3** (IA) | Test S1, en ligne J18 |
| ③ | Base de données | **PostgreSQL 16 sur la VM** (conteneur, jamais exposé) | Tables du contrat C3 | M1 : volume `pgdata`, sauvegardes | **M4** | Sprint 2 |
| ④ | Stockage des vidéos | **Disque de la VM** (volume `videos`) | Vidéos ≤ 50 Mo (contrat C1) | M1 : volume, sauvegardes | **M4** : `storage.py` (implémentation locale, `STORAGE_BACKEND=local`) | Sprint 2 |
| ⑤ | Suivi des modèles | **DagsHub** (MLflow hébergé) | Expériences, registre des modèles | M1 : dépôt DagsHub, accès M2 / M3 | **M2** (squat), **M3** (bras) | Sprint 2 |
| ⑥ | Déploiement continu | **GitHub Actions** | Tests puis mise à jour de la VM par SSH | **M1** | M1 | J18 |

**Règle :** M1 crée les comptes et branche les plateformes ; chaque membre reste responsable de ce qu'il y met.
Les secrets ne circulent jamais par message ni dans le code.

## Configuration par plateforme

| Plateforme | Variables (secrets en gras) | Où les saisir |
|---|---|---|
| Vercel | `NEXT_PUBLIC_API_URL` = adresse HTTPS de la VM (`https://<nom>.<région>.cloudapp.azure.com`), `NEXT_PUBLIC_MOCK=0` | Vercel → Settings → Environment Variables |
| Machine virtuelle Azure | `POSTGRES_USER`, **`POSTGRES_PASSWORD`**, `POSTGRES_DB`, **`DATABASE_URL`** (vers le conteneur `postgres`), **`JWT_SECRET`**, `ALLOWED_ORIGINS` = adresse Vercel, `AI_MODE`, `STORAGE_BACKEND=local`, `STORAGE_DIR=/storage`, `MLFLOW_TRACKING_URI`, `MLFLOW_TRACKING_USERNAME`, **`MLFLOW_TRACKING_PASSWORD`** | Fichier `/opt/coach-kine/.env` sur la VM, lisible par l'administrateur seul, jamais versionné |
| GitHub Actions | `AZURE_VM_HOST` (nom DNS de la VM), `AZURE_VM_USER`, **`AZURE_VM_SSH_KEY`** (clé SSH réservée au déploiement) | Dépôt → Settings → Secrets and variables → Actions |
| PC de M2 / M3 | `MLFLOW_TRACKING_URI`, `MLFLOW_TRACKING_USERNAME`, **`MLFLOW_TRACKING_PASSWORD`** | Fichier `.env` local, jamais versionné |

`SUPABASE_URL` et `SUPABASE_SERVICE_KEY` ne servent plus.
Le code ne change pas entre le local et la mise en ligne : seules ces valeurs changent (`.env.example`).

## La machine virtuelle Azure

### Caractéristiques (créée le 2026-11-16, M1.8)

| | |
|---|---|
| Abonnement | Azure for Students (compte EMSI de M1), groupe de ressources `rg-coach-kine` |
| Région | France Central |
| Taille | `Standard_D2as_v7` (2 vCPU, 8 Go) en **Spot** (éviction « capacité seulement », arrêt et désallocation) : le quota des VM standard est à 0 pour cet abonnement (décision 0010) |
| Système | Ubuntu Server 24.04 LTS (x64, Gen2, lancement fiable) ; Docker et Docker Compose installés par cloud-init |
| Disque | SSD Standard 30 Go (système, base et vidéos) |
| Adresse | IP publique statique, nom DNS `coach-kine.francecentral.cloudapp.azure.com` |
| Accès | SSH par clé (utilisateur `azureuser`), administré par M1 ; ports ouverts : 22, 80, 443 |
| Arrêt automatique | 23:00 UTC chaque soir, avec un e-mail d'avertissement ; la redémarrer depuis le portail |

### Règles

- **HTTPS obligatoire.** L'interface Vercel est en HTTPS, et le navigateur refuse qu'une page HTTPS appelle une API
  en HTTP. **Caddy** obtient et renouvelle seul un certificat (Let's Encrypt) pour le nom DNS Azure de la VM.
- **Ports ouverts** (groupe de sécurité réseau) : 443 (API) et 80 (obtention du certificat) pour tous ; 22 (SSH)
  par clé uniquement, si possible limité aux adresses des membres. **Jamais** 5432 (PostgreSQL) ni 8000 (FastAPI) :
  Caddy, le backend et la base se parlent à l'intérieur de Docker.
- **Disque persistant.** Contrairement au Space, la base et les vidéos restent sur la VM (volumes `pgdata` et
  `videos`). Une **sauvegarde** de la base (`pg_dump`) et des vidéos est copiée hors de la VM chaque semaine et
  avant chaque démo.
- **Coût.** La VM consomme le crédit tant qu'elle est allumée : activer l'**arrêt automatique** la nuit, l'arrêter
  depuis le portail (état « Désallouée ») quand personne ne s'en sert, et vérifier le crédit chaque semaine.
- **Mises à jour de sécurité** automatiques du système (`unattended-upgrades`).
- **Secrets** uniquement dans `/opt/coach-kine/.env` sur la VM et dans les secrets GitHub ; jamais dans le dépôt
  ni dans un message.

### Déploiement continu

La VM récupère le dépôt avec une **clé de déploiement GitHub en lecture seule**. À chaque fusion sur `main`,
après les tests, GitHub Actions se connecte en SSH et lance :

```bash
cd /opt/coach-kine && git pull && docker compose -f infra/docker-compose.prod.yml up -d --build
```

### Test de faisabilité (M1, Sprint 1, avant J10)

1. Créer la VM, installer Docker, ouvrir les ports 80 et 443, donner un nom DNS à l'adresse IP.
2. Lancer `infra/docker-compose.prod.yml` avec `AI_MODE=stub` : Caddy, backend (`/health`) et PostgreSQL.
3. Ouvrir `https://<nom>.<région>.cloudapp.azure.com/health` dans un navigateur (cadenas HTTPS), envoyer une vidéo
   de 50 Mo, noter la mémoire utilisée (`docker stats`).
4. Noter le résultat dans la décision 0010 et le présenter à la démo interne de J10.

Commandes (sur la VM, après avoir copié le dépôt dans `/opt/coach-kine` et créé `/opt/coach-kine/.env`
à partir de `.env.example` : `API_DOMAIN`, mots de passe et `JWT_SECRET` propres à la VM, `DATABASE_URL` vers `postgres`) :

```bash
cd /opt/coach-kine
docker compose -f infra/docker-compose.prod.yml --env-file .env up -d --build
docker compose -f infra/docker-compose.prod.yml --env-file .env ps     # 3 services, backend « healthy »
curl https://$API_DOMAIN/health                                        # {"status":"ok",...}
docker stats --no-stream                                               # mémoire de chaque conteneur
```

## Limites à connaître

| Plateforme | Limite | Conséquence |
|---|---|---|
| Vercel Hobby | Usage non commercial ; requêtes limitées à 4,5 Mo | Upload direct vers l'API de la VM, jamais via Next.js |
| Machine virtuelle Azure | Payée sur le crédit tant qu'elle n'est pas désallouée ; une seule machine pour l'API, la base et les vidéos | Arrêt automatique, suivi du crédit, sauvegardes ; plan B local si la VM tombe |
| DagsHub Free | Dépôts privés pour usage non commercial ; 100 expériences suivies en dépôt privé | Largement suffisant pour 2 modèles |

**Taille des vidéos :** la limite de 50 Mo venait de Supabase Free. La VM ne l'impose plus, mais le contrat **C1**
garde 50 Mo tant qu'il n'est pas modifié par une pull request « contrat » (M1, validée par tous). La page C4
annonce déjà « pas de limite de taille » : les deux pages sont à mettre en cohérence.

## Calendrier

| Quand | Qui | Quoi |
|---|---|---|
| Sprints 0–2 | Tous | Développement en local (`docker compose up`, stubs) |
| Sprint 1 | M1 | Test de faisabilité de la VM (HTTPS, `/health`, upload) ; résultat présenté à J10 |
| Sprint 2 | M1 | VM prête : Docker, Caddy, `infra/docker-compose.prod.yml`, sauvegardes ; comptes Vercel et DagsHub ; job de déploiement GitHub Actions |
| Sprint 2 | M4 | Stockage des vidéos sur le volume de la VM (`STORAGE_BACKEND=local`) ; tables créées sur le PostgreSQL de la VM |
| Sprint 2 | M2, M3 | `MLFLOW_TRACKING_URI` vers DagsHub ; modèles v1 publiés |
| J17–J18 | M1, M5 | Premier déploiement (`AI_MODE=stub`), Vercel branché sur l'adresse HTTPS de la VM |
| Sprint 3 | M1, M4, M3 | `AI_MODE=local` en ligne ; modèles chargés depuis DagsHub (alias `production`) ; temps d'analyse mesuré sur la VM |
| Sprint 4 | M1 | Démarrer la VM et vérifier le crédit avant chaque démo ; sauvegarde ; plan B local prêt |

## Plans de secours

1. **`docker compose up` en local** : toujours prêt, c'est le plan B du jour de la démonstration.
2. **Recréer la VM** à partir du dossier `infra/` et de la dernière sauvegarde, si la VM est perdue.
3. **Ancien plan (décision 0006)** : Space Hugging Face existant et Supabase, si le crédit Azure est épuisé.
   Ne pas supprimer le Space existant tant que la VM n'a pas fait ses preuves.

## Fichiers

```
infra/
├── backend.Dockerfile        Python 3.11 + backend + contracts + stub de l'IA (AI_MODE=stub), port 8000 derrière Caddy (M1.8) ; ai/ complet ajouté par M4 (M4.13)
├── backend-requirements.lock dépendances de l'image, versions et empreintes verrouillées ; à régénérer quand backend/requirements.txt change (commande en tête du fichier)
├── frontend.Dockerfile       à venir : build Next.js standalone, pour la démo complète en local (Vercel construit lui-même)
├── docker-compose.prod.yml   VM Azure : caddy, backend, postgres ; volumes pgdata, videos, caddy_data, caddy_config (M1.8)
├── Caddyfile                 HTTPS automatique pour API_DOMAIN, corps de requête limité à 100 Mo (50 Mo contrôlés par le backend), renvoi vers backend:8000 (M1.8)
└── loadtest/                 test de charge JMeter de l'API, en local uniquement : plan coach-kine.jmx et mode d'emploi (README.md)

.dockerignore (racine)        contexte des images : ni .git, ni node_modules, ni données, ni .env
```

n8n est **en réserve** (décision [0007](../docs/decisions/0007-n8n-en-reserve.md)) : il n'est pas déployé.
