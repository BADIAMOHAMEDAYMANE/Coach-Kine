# Le projet en une page (à connaître par cœur)

**Coach-Kine** est une application web de rééducation à domicile. Le **patient** envoie la vidéo d'un exercice ; une **IA de vision par ordinateur** compte les répétitions, classe chacune en correcte ou incorrecte avec le type d'erreur, et affiche un message de correction. Le **kinésithérapeute** suit ses patients, commente et prescrit un programme. L'**administrateur** ne voit que des statistiques d'usage, **jamais** les vidéos ni les résultats.

**Périmètre :** deux exercices (`squat`, `arm_abduction`), vidéos téléversées (pas de temps réel), pas de modèle de langage. Projet Capstone IA de 30 jours, équipe de six.

![Architecture globale](../images/architecture.png)
*Architecture globale : frontend sur Vercel, API et IA sur une VM Azure, modèles sur DagsHub.*

## Chiffres clés (vérifiés au 21 décembre 2026)

| Élément | Valeur |
|---|---|
| Période de développement | 2 novembre – 20 décembre 2026 (historique analysé) |
| Blocs | frontend, backend, IA, contrats, infrastructure/qualité |
| Contrats | 8 (C1 à C8), figés à J2, 7 actifs (C6 en réserve) |
| Fiches de décision | 16 |
| Jobs de la CI | 10, dont 6 conditionnent le déploiement |
| Tests | backend 229 (journal), IA environ 290, frontend 165, infra 17 |
| IA, F1 macro sur personne jamais vue | squat 0,43 ; bras 0,44 ; objectif de 0,80 **non atteint** |
| En ligne depuis | 14 décembre 2026 ; vrais modèles depuis le 20 décembre |

## Les six rôles

| Membre | Rôle | Votre phrase d'accroche |
|---|---|---|
| M1 — Aymane | Chef de projet et plateforme de livraison | « Je pilote l'équipe et je livre le code jusqu'en ligne. » |
| M2 — Adil-Bouhoum | IA du squat et extraction de pose | « Je transforme une vidéo en squelette et je juge chaque squat. » |
| M3 — AchrafAbderrazik | IA du bras et module d'analyse | « Mon `analyze()` relie tout et ne plante jamais. » |
| M4 — younesmach04v2 | Backend et base de données | « Mon API reste en ligne quoi qu'il arrive à l'IA. » |
| M5 — Othmanno | Frontend et test utilisateur | « Le site marche sur un mode démo puis sur l'API réelle, sans réécriture. » |
| M6 — Ilias | Qualité, validation et surveillance | « Une version défaillante ne part pas en ligne, et la production reste visible. » |

## Le chemin d'une vidéo (à pouvoir raconter en 30 secondes)

1. Le patient envoie la vidéo **directement à l'API** (jamais via Next.js). 2. L'API contrôle (rôle, extension, 50 Mo, 60 s), range le fichier, répond tout de suite « en attente ». 3. En tâche de fond, `analyze()` extrait le squelette (MediaPipe), vérifie qu'une personne est visible, compte les répétitions et classe chacune. 4. Le résultat (format C4, **codes d'erreur** seulement) est enregistré. 5. Le navigateur interroge l'API toutes les 5 s, puis affiche le résultat ; le texte vient du catalogue C5.

## Vocabulaire minimal

| Terme | Sens |
|---|---|
| **Contrat (C1–C8)** | Format d'échange entre blocs, écrit et figé à J2 ; modifié seulement par une PR « contrat » |
| **Stub** | Simulation d'un composant (`ai/stub.py` renvoie l'exemple officiel de C4) : personne n'attend personne |
| **C4** | Format de sortie de l'IA (`AnalysisResult`, `Repetition`) |
| **C5** | Catalogue des codes d'erreur et des messages |
| **`AI_MODE`** | `stub` ou `local`, lu par le backend ; la VM est en `local` depuis le 20/12 |
| **REHAB26** | Jeu de données public de gestes de rééducation (5 personnes) |
| **F1 macro** | Moyenne des F1 par type d'erreur |
| **Champion / challenger** | Un nouveau modèle ne devient `production` que s'il passe la porte (`gate.py`) |
| **Quality Gate** | Seuils de SonarQube (≥ 80 % de couverture et ≤ 3 % de duplication sur le nouveau code) |
| **P95** | Temps de réponse sous lequel se trouvent 95 % des requêtes |
| **NaN** | « Pas de valeur » : une image sans personne est en NaN, **jamais** en 0 |

> **Règle d'or devant le jury :** dire ce qui est fait, ce qui n'est pas fait, et ne jamais inventer. « C'est une limite connue, voici pourquoi et ce que nous ferions » est toujours meilleur qu'une réponse improvisée.


# Votre partie en détail

Les sections suivantes sont numérotées de 1 à 13. Elles sont tirées du code et des journaux du dépôt ; ce qui n'y est pas confirmé est signalé comme tel.


Sources : dépôt `Coach-Kine` au 2026-12-21 (`main` au commit `7348b67`, fusion de la #105), `docs/journal/M1.md`
(37 entrées), `docs/decisions/`, `docs/sprints/`, `infra/README.md`. Chaque affirmation cite sa source ; « non
confirmé dans le dépôt » signale ce qu'aucun fichier ne prouve. Les « pistes » de la section 8 ne sont pas des
décisions de l'équipe.

# 1. Rôle et périmètre

M1 pilote et livre. Il pilote : `docs/` (contexte, installation, sprints, décisions, journaux), revues de PR, démo,
règle des contrats figés, encadrement des assistants IA (`AGENTS.md`). Il livre : VM Azure, Docker Compose, Caddy,
exécuteur GitHub, sauvegardes, comptes Vercel et DagsHub, secrets. Il possède les contrats C1 (conventions) et C6
(webhook n8n, en réserve). Limites : M2, M3, M4, M5 possèdent le contenu applicatif (IA, API, interface) ; M6 possède
la qualité, la validation et la surveillance (jobs `lint`, `model`, `performance`, `sonarqube`, SonarQube, JMeter,
`infra/ci/check_models.py`, `infra/monitoring/`) : M1 n'en est que l'interface, car son job `deploy` en dépend.
Honnêteté : le dépôt parle encore de « 5 rôles » (`docs/CONTEXT.md`), `CODEOWNERS` donne tout `.github/` et `infra/`
à M1, et ni M6 ni Ilias n'apparaissent (aucun commit, aucun `M6.md`) : la répartition à 6 est **non confirmée dans
le dépôt** (elle vient de la validation de l'équipe).

# 2. Fichiers et composants

| Chemin | Rôle | Points clés |
|---|---|---|
| `AGENTS.md`, `docs/CONTEXT.md` | Règles et contexte pour tout assistant IA | Lire contexte, contrat, journal ; ne modifier que ses dossiers ; ne pas toucher `contracts/` ni `data/catalogs/` sans le signaler ; proposer une entrée de journal en fin de session |
| `docs/` | Pilotage écrit | 16 fiches de décision ; sprints 0 à 3 et `plan-tp-integrateur.md` ; un journal par membre au format imposé |
| `.github/CODEOWNERS` | Qui relit quoi | Dernière ligne qui correspond l'emporte ; propriétaire + consommateurs par contrat ; **non appliqué par GitHub** sur ce dépôt privé gratuit |
| `.github/pull_request_template.md` | Liste de contrôle des PR | 6 cases : dossiers, journal, tests et Ruff, job `sonarqube`, contrat, décision |
| `contracts/coach_contracts/conventions.py` (C1) | Conventions partagées | `SCHEMA_VERSION`, `FPS = 30`, `MAX_VIDEO_SECONDS = 60`, `MAX_VIDEO_MB = 50`, `CODE_PATTERN`, énumérations `Role`, `Exercise`, `Status`, `RepLabel` |
| `contracts/coach_contracts/webhook.py` (C6), `n8n/README.md` | Webhook n8n **en réserve** | `AnalysisCompleted` (W1), `WeeklyUsageReport` (W2) ; identifiants et chiffres seulement ; `N8N_WEBHOOK_URL` vide = aucun appel |
| `docker-compose.yml` | Local et plan B de la démo | `postgres`, `mlflow` v3.18.0, `backend` (image de la VM), profil `monitoring` ; `JWT_SECRET` obligatoire (`${JWT_SECRET:?…}`) |
| `infra/docker-compose.prod.yml` | Production | 5 services ; `restart: unless-stopped` ; journaux 3 × 10 Mo (`x-logging`) ; seul Caddy publie 80 et 443 ; `prometheus` et `grafana` sur `127.0.0.1` ; variables obligatoires par `:?` |
| `infra/Caddyfile` | Proxy HTTPS | `{$API_DOMAIN}`, `encode gzip`, `max_size 100MB`, `/metrics` → 404, `reverse_proxy backend:8000`, HSTS, `nosniff`, `-Server` |
| `infra/backend.Dockerfile` | Image API + IA | `python:3.11-slim` ; `pip install --only-binary=:all: --require-hashes --no-deps` ; modèle MediaPipe figé par `ADD --checksum=sha256` ; utilisateur non-root `coach` |
| `infra/backend-requirements.lock` (108 paquets), `infra/ai-requirements.lock` (96) | Dépendances verrouillées | Versions et empreintes, générées par `uv pip compile --generate-hashes` ; à régénérer quand un `requirements.txt` change |
| `infra/vm/setup.sh` | Prépare la VM, 6 étapes, relançable | Docker au démarrage, `unattended-upgrades`, `.env` en 600, dossier de sauvegarde, minuteur, SSH par clé seule, `fail2ban` |
| `infra/vm/backup.sh`, `coach-kine-backup.service`, `.timer` | Sauvegarde quotidienne | `pg_dump --format=custom` dans un `.part`, relu par `pg_restore --list`, renommé ; `KEEP=7` ; minuteur 22:45 UTC, `Persistent=true` |
| `infra/vm/pull-backup.sh` | Copie vers le poste de M1 | Lance `backup.sh` à distance ; `rsync` de la base et du volume `videos` ; dossier en 700 |
| `infra/vm/restore.sh` | Restauration | Relit la sauvegarde, confirmation (`--yes`), arrête le backend, `pg_restore --single-transaction`, copie les vidéos, relance (trap) |
| `infra/vm/check.sh` (216 lignes) | « VM prête ? » | 8 sections ; fonctions `ok`, `fail`, `warn`, `check`, `env_value` ; n'affiche jamais un secret ; sortie 1 au moindre ÉCHEC |
| `infra/vm/install-runner.sh` | Exécuteur GitHub | Version 2.339.0 et SHA-256 fixés ; `curl --proto '=https' --tlsv1.2` ; utilisateur `deploy` sans `sudo` ; jeton saisi sans affichage ; service systemd |
| `.github/workflows/ci.yml` | Pipeline, 336 lignes, 10 jobs | M1 : `deploy`, `journal` ; le reste en section 3 |
| `sonar-project.properties` | Lu par le job `sonarqube` (M6) | `sonar.qualitygate.wait=true` : Quality Gate refusée, pas de déploiement |

# 3. Architecture et fonctionnement

## 3.1 Du `git push` à la mise en ligne

1. Un membre pousse une branche et ouvre une PR. Le workflow réagit à `push` sur `main`, `pull_request` (`opened`,
   `synchronize`, `reopened`, `labeled`) et `workflow_dispatch` (bouton « Run workflow »).
2. `concurrency` (groupe `ci-<ref>`) : un nouveau commit annule l'exécution précédente d'une PR (2 000 minutes
   d'Actions par mois) ; sur `main`, rien n'est annulé, un déploiement n'est jamais coupé.
3. Étage 1 : `lint` (Ruff 0.17.5) et, sur les PR, `journal` : échec si du code (hors `docs/` et `.md`) change sans
   entrée dans `docs/journal/` ; aucun job n'en dépend. Étage 2 : `contracts`. Étage 3, en parallèle : `frontend`
   (typecheck, `git diff --exit-code src/types/contracts.ts`, Vitest, build), `backend` et `ai` (installation depuis
   les `.lock` en `--require-hashes`, pytest avec couverture), `model`. `performance` (JMeter) tourne sur `main` ou
   sur une PR étiquetée `performance` ; `sonarqube` attend la Quality Gate.
4. M1 relit, vérifie la case SonarQube et fusionne par « commit de fusion » : Vercel (Hobby, dépôt privé) ne déploie
   pas les commits d'un autre auteur (journal 2026-12-16).
5. Le `push` sur `main` relance la CI. `deploy` a `needs: [frontend, backend, ai, model, performance, sonarqube]`
   (donc aussi `lint` et `contracts`) et `if: github.ref == 'refs/heads/main'` pour un `push` ou un `workflow_dispatch`,
   jamais pour une PR ; `runs-on: [self-hosted, coach-kine-vm]`, `permissions: contents: read`, 30 min au plus.
6. Étapes de `deploy` : `checkout` ; « Copier le code dans /opt/coach-kine » (`rsync -a --delete --exclude=/.env
   --exclude=/.git/`, empreinte du Caddyfile avant et après, variable `CADDYFILE_CHANGED`) ; « Construire l'image et
   relancer les services » (`docker compose -f infra/docker-compose.prod.yml --env-file .env up -d --build --wait`,
   puis recréation de `caddy` si son fichier a changé) ; « Vérifier l'API » (`python -m app.check_connections` dans le
   conteneur, puis `curl` de `https://<API_DOMAIN>/health`, 5 essais) ; « Vérifier les modèles en production
   (AI_MODE=local) » (script de M6 passé par l'entrée standard) ; « Supprimer les anciennes images » (`docker image
   prune -f`, `if: always()`, pour le disque de 30 Go).
7. Vercel reconstruit le frontend à chaque fusion sur `main`. VM arrêtée : le job attend jusqu'à 24 h, puis échoue (0013).

## 3.2 Du navigateur à la VM

```
 Navigateur ── pages ───────────► Vercel (Next.js, https://coach-kine.vercel.app)
     │
     │ HTTPS direct : API et envoi de la vidéo (jamais via Vercel : limite de 4,5 Mo)
     ▼
 Azure NSG : 22 (SSH, clé seule), 80 (certificat), 443 ; jamais 5432 ni 8000
     ▼
 VM Standard_D2as_v7 Spot, Ubuntu 24.04, SSD 30 Go, Docker Compose
   caddy ──► backend (FastAPI + analyze() + modèles) ──► postgres (réseau interne, volume pgdata)
     │                    ├──► volume « videos » (/storage)
     │                    └──► DagsHub (MLflow, modèles @production, lecture sans jeton)
     └─ /metrics → 404 ; prometheus et grafana sur 127.0.0.1 (tunnel SSH)
 GitHub Actions ──► exécuteur « coach-kine-vm » (connexion sortante) ──► job deploy ──► /opt/coach-kine
```

Caddy obtient et renouvelle le certificat Let's Encrypt du nom DNS Azure : un navigateur refuse qu'une page HTTPS
appelle une API en HTTP. CORS : `ALLOWED_ORIGINS=https://coach-kine.vercel.app` seulement ; les adresses propres aux
déploiements Vercel (bouton « Visit ») sont refusées (journal M1.16).

## 3.3 Sauvegardes

Chaque jour à 22:45 UTC (juste avant l'arrêt de 23:00), `backup.sh` produit un dump relu avant d'être gardé ; 7 sont
conservés dans `/var/backups/coach-kine/db/` (root seul) ; `Persistent=true` rattrape une VM arrêtée. Les vidéos ne
sont pas dupliquées sur la VM. Hors de la VM, `pull-backup.sh` est lancé **à la main** depuis le poste de M1 « chaque
semaine et avant chaque démo ».

## 3.4 Sécurité

- **Secrets** : `/opt/coach-kine/.env` (600, propriétaire `deploy`, non versionné, épargné par `rsync --delete`) ;
  secret GitHub `SONAR_TOKEN` ; variable (non secrète, registre public) `MLFLOW_TRACKING_URI` ; jeton DagsHub
  personnel pour M2 et M3. Le déploiement n'utilise aucun secret GitHub. Le Compose refuse de démarrer sans
  `JWT_SECRET`, `POSTGRES_PASSWORD` ou `GRAFANA_ADMIN_PASSWORD` ; `check.sh` refuse `change-me`, un `JWT_SECRET` de
  moins de 32 caractères, des droits autres que 600.
- **Ports** : 22, 80, 443 ouverts ; PostgreSQL et FastAPI jamais ; Prometheus et Grafana sur `127.0.0.1`.
- **HTTPS** : Caddy, HSTS, plafond de 100 Mo (50 Mo contrôlés par le backend, `VIDEO_TOO_LARGE`).
- **SSH** (0013, 0014) : le déploiement n'en dépend pas. Port 22 ouvert à tous depuis le 2026-12-16, avec
  `00-coach-kine.conf` (mots de passe et `root` refusés), `fail2ban`, `azureuser` sans mot de passe ; `check.sh`
  contrôle avec `sshd -T`.
- **Chaîne d'approvisionnement** : empreintes des dépendances, SHA-256 de l'exécuteur, modèle de pose figé, action
  SonarQube fixée par son commit, `npm ci --ignore-scripts`.
- **Risque accepté** (0013) : l'exécuteur exécute le code des workflows ; le groupe `docker` vaut root.


![Déploiement continu sans port ouvert (décision 0013)](../images/deploiement.png)
*Déploiement continu sans port ouvert (décision 0013)*

![Chaîne CI/CD : les six jobs dont dépend « deploy »](../images/cicd.png)
*Chaîne CI/CD : les six jobs dont dépend « deploy »*

# 4. Technologies et justification des choix

| Technologie | Usage ici | Pourquoi | Alternative écartée (fiche) |
|---|---|---|---|
| Docker Compose | Mêmes services en local, en CI (`performance`) et sur la VM | Un déploiement unique, démarrage en une commande (M1.10), plan B de la démo | Microservices (0001) ; orchestrateur : non étudié dans le dépôt |
| Caddy | HTTPS automatique, filtre `/metrics`, plafond d'envoi | Certificat Let's Encrypt obtenu seul (test M1.8) ; 23 lignes | Comparaison avec nginx : **non confirmé dans le dépôt** |
| GitHub Actions | CI en étages et `deploy` | Lié au dépôt ; échec tôt par `needs` ; minutes comptées | `git pull` planifié sur la VM : aucune garantie de tests (0013) |
| Exécuteur auto-hébergé | Exécute `deploy` sans port ouvert | Port 22 alors limité à M1, adresses de GitHub changeantes ; ni clé ni secret Azure dans GitHub | SSH depuis Actions (port ouvert ou plages de GitHub), Tailscale, Azure Bastion (0013) ; OIDC (`plan-tp-integrateur.md`) |
| Azure VM Spot `Standard_D2as_v7` (2 vCPU, 8 Go) | API, IA, base, vidéos | MediaPipe, mémoire, volume et PostgreSQL réunis ; quota standard à 0 sur Azure for Students ; 0,0198 $/h contre 0,1070 $/h (0010) | Space Hugging Face + Supabase (0006) ; VM ARM `B2ps_v2` ; VM standard ; « App Service » cité seulement dans `plan-tp-integrateur.md` |
| Vercel Hobby | Interface Next.js | Gratuit, reconstruit à chaque fusion | Interface sur la VM : non étudié |
| DagsHub | MLflow hébergé, registre | Compatible client 3.18 (2026-11-28) ; plan B sur la VM inutile | Plan Team à 119 $ par personne et par mois ; rotation des accès (journal 2026-12-01) |
| PostgreSQL 16 en conteneur, volumes `pgdata` et `videos` | Données qui survivent aux mises à jour | Seuls les volumes survivent (AGENTS.md) ; stockage derrière l'interface `STORAGE_DIR` | Supabase (0006) |
| Fichiers `*.lock` | Mêmes versions en CI et en production | Exigence SonarQube (4 alertes à M1.7) ; la CI teste ce qui est déployé | `pip install -r requirements.txt`, refusé par SonarQube |
| n8n (réserve) | Automatisations W1, W2 | Non demandé par le professeur (0007) | — |

# 5. Scénarios concrets

## A — Fusion d'une PR sur `main`
1. Le membre ouvre la PR avec le modèle ; la CI passe les étages 1 à 3.
2. M1 vérifie dossiers, journal, job `sonarqube`, contrat ; il ajoute lui-même les relecteurs (`CODEOWNERS` n'est pas
   appliqué) et remet la branche à jour avec `main` si d'autres PR sont entrées (journal 2026-12-20).
3. Fusion par commit de fusion ; le `push` relance la CI, puis `deploy` copie, construit, relance, vérifie.
4. Mesures du journal 2026-12-13 : premier `deploy` 2 min 20 s (#87), deuxième 22 s (#88), « Base OK », « Stockage OK »,
   `/health` en HTTPS. Contrôle final : `sudo infra/vm/check.sh`.

## B — La VM est arrêtée (23:00 UTC, ou éviction Spot)
1. Le site ne répond plus, ou `deploy` attend dans la file.
2. Démarrer la VM depuis le portail (disque conservé, 0010).
3. Docker et les conteneurs repartent seuls (`restart: unless-stopped`) ; la sauvegarde manquée se rattrape ; le job
   en attente part (24 h au plus).
4. `sudo infra/vm/check.sh`. Le 2026-12-14, comptes, base et `.env` étaient intacts après un arrêt.
5. Plan B : `docker compose up -d --build --wait` en local. Éviction Spot réellement subie : **non confirmé dans le
   dépôt** (seul l'arrêt du soir est documenté).

## C — Restaurer la base
1. Depuis le poste de M1, `pull-backup.sh` (VM vivante) ou `~/coach-kine-backups/`.
2. Copier sauvegarde et vidéos sur la VM (`rsync … /tmp/restauration/`).
3. `sudo infra/vm/restore.sh /tmp/restauration/db/coach-<date>.dump /tmp/restauration/videos`.
4. Le script refuse une sauvegarde sans table, demande « o/N », arrête le backend, restaure en une transaction, copie
   les vidéos, relance l'API.
5. `rm -rf /tmp/restauration` (données de patients), puis `check.sh`.
6. Preuve (2026-12-13, copie locale de la VM) : 4 comptes, 2 programmes, 3 vidéos retrouvés, vidéo identique (md5).

## D — Ajouter ou changer un secret
1. Générer la valeur **sur la VM** ; jamais par message ni dans le dépôt.
2. `sudo nano /opt/coach-kine/.env` : le déploiement ne touche pas ce fichier.
3. Recréer le conteneur : `docker compose … up -d --force-recreate --no-deps --wait backend` (le `.env` n'est lu qu'à
   la création).
4. Variable obligatoire nouvelle (`GRAFANA_ADMIN_PASSWORD`, 0016) : l'ajouter **avant** la fusion, sinon toute
   commande Compose de la VM échoue, déploiement compris ; l'ajouter à `check.sh` et `.env.example` (sans valeur).
5. Cas particuliers : `POSTGRES_PASSWORD` n'est lu qu'à la création de `pgdata` ; variables Vercel `NEXT_PUBLIC_*`
   en type « Config », puis Redeploy ; secret GitHub dans Settings, Secrets and variables, Actions.
6. Jeton exposé : le révoquer aussitôt.

## E — Modifier un contrat
1. PR « contrat » : modèle Pydantic, exemple de `contracts/examples/`, tests et page `docs/contrats/Cx-*.md` avec une
   ligne d'historique, dans la même PR.
2. Champ optionnel : permis (version 1.1) ; suppression ou renommage : interdits après J10.
3. L'auteur ajoute lui-même propriétaires et consommateurs de `CODEOWNERS` et attend leur accord.
4. La CI vérifie `contracts` et `git diff --exit-code src/types/contracts.ts` (types TypeScript générés).
5. Cas réel : M1.15 (#88), taille des vidéos, commentaire de `MAX_VIDEO_MB` ; valeur inchangée, version 1.0 gardée ;
   fusionnée sans approbation (section 6).

# 6. Difficultés rencontrées et solutions

| Date, tâche | Difficulté | Solution et résultat |
|---|---|---|
| 2026-12-21 | **Défaut Caddy / `/metrics`** : `check.sh` voit `/metrics` à 200 depuis Internet (404 attendu). Le Caddyfile est monté ; `rsync` le remplace par un nouveau fichier et `up -d` ne recrée pas `caddy` : défaut présent depuis le début | `deploy` compare l'empreinte du Caddyfile avant et après la copie et recrée `caddy` (`--force-recreate --no-deps --wait`) ; correction immédiate à la main. Non testé en CI avant fusion (`deploy` ne tourne que sur `main`) |
| 2026-11-16 et 2026-11-28 (M1.8, M1.13) | **Quota Azure** : 0 vCPU par famille standard ; demande Dasv7 0 → 2 refusée, support sans ticket (Azure for Students) | VM en Spot (quota Spot de 3 vCPU) ; démarrage depuis le portail, arrêt à 23:00 UTC, plan B local (0010) |
| 2026-11-28 puis 2026-12-16 (M1.13, 0014) | **SSH** limité à l'adresse de M1, qui change (« Operation timed out » à M1.16) | Exécuteur GitHub (0013, M1.14) ; puis port 22 ouvert avec clé seule, `fail2ban`, `check.sh` : 0 échec |
| 2026-12-13 (M1.15, M1.17) | **#88 fusionnée sans approbation** : GitHub n'applique pas `CODEOWNERS` (aucune demande de relecture sur #84 à #88) | Tâches cochées « sous réserve » ; règle : l'auteur ajoute les relecteurs et attend leur accord ; levée de la réserve = M1.21, non faite |
| 2026-11-14 (M1.30) | **Protection de `main` impossible** : « rulesets won't be enforced on this private repository » | Reportée (`docs/sprints/README.md`) ; M1 vérifie la case SonarQube avant chaque fusion |
| 2026-11-09 à 11-14 (M1.26 à M1.28) | **SonarQube** : 15 alertes (sécurité C) | Corrections de `ci.yml`, 6 alertes acceptées avec commentaire, 2 bibliothèques de développement acceptées : 0 alerte ouverte au 2026-11-14 |
| 2026-11-18 (M1.7) | `pip install -r requirements.txt` refusé (4 alertes) | `.lock` avec empreintes, `--require-hashes --no-deps` |
| 2026-11-22 (M1.18) | Client MLflow 3.18, serveur 2.16.2 : `log_model` « Failed » | Serveur du Compose en `v3.18.0` |
| 2026-11-27 | JMeter : toutes les analyses `failed`, l'image n'avait pas `ai/` | `COPY ai/__init__.py ai/stub.py` ; sans lui M1.16 aurait échoué |
| 2026-12-01 | DagsHub privé : 2 personnes, M3 exclu | Dépôt public (lecture ouverte, écriture par jeton) |
| 2026-12-14 (M1.16, M4.14) | Comptes en ligne : mots de passe publics en `DEMO_MODE=1` | M1 reprend M4.14 (`app.create_user`) ; sauvegarde, puis base et volumes de test vidés ; `DEMO_MODE=0` |
| 2026-12-16 | Vercel Hobby bloque les commits d'un autre auteur | Commit de fusion au nom de M1 |
| 2026-12-20 (#94, #96, #98, #97) | Deux PR sans conflit Git mais cassées ensemble (`ImportError`, `per_person_table`) | Repéré avant fusion ; corrigé par M2 dans #98 ; ordre fixé, #97 remise à jour |
| 2026-12-20 (M1.19) | VM encore en `AI_MODE=stub` : toute analyse renvoyait l'exemple fixe | `AI_MODE=local`, backend recréé ; phrase fausse de l'entrée précédente corrigée publiquement |
| 2026-12-20 | Première analyse Sonar de `main` refusée : couverture 65,1 % (frontend à 0 %) ; `deploy` n'est pas parti | Ni seuil baissé ni gate contournée : fusion de M5.20, puis reprise |

# 7. Tests, vérifications et résultats

- **`check.sh`** : « 0 échec, 2 points d'attention » à M1.11 (disque à 31 %) ; 0 échec après M1.14 et après le SSH ;
  section « Comptes » essayée en local sur PostgreSQL 16 dans 5 états.
- **`app.check_connections`** (fichier de M4) : « Base OK : postgresql 16.16 », « Stockage OK » ; appelé par `deploy`.
- **Test de la VM (M1.8, 2026-11-16)** : image en 30 s ; services sains en 17 s environ ; certificat Let's Encrypt ;
  vidéo de 45 Mo acceptée (201 en 3,6 s) ; fichier de 60 Mo refusé (413) ; environ 110 Mo de mémoire en mode `stub`.
- **Restauration** essayée le 2026-12-13 (scénario C) ; copie sur le poste de M1 : base de 7 tables, vidéo de 45 Mo.
- **Compose local** sur une copie neuve : refus sans `JWT_SECRET` ; avec, 3 services prêts en 33 s (M1.10).
- **Mise en ligne (M1.16)** : `smoke-api.mjs` 20/20 avec l'origine Vercel ; parcours des 3 rôles fait par M1.
- **Contrats** : `pytest contracts`, 20 réussis (2026-12-13).
- **Surveillance** (essai local, 2026-12-20) : alerte « API indisponible » *Pending* à 1 min, *Firing* à 2 min ;
  Compose refuse de démarrer sans `GRAFANA_ADMIN_PASSWORD`.
- **Non confirmé dans le dépôt** : durée des runs de CI complets ; temps d'analyse et mémoire de l'IA sur la VM
  (M1.20 non cochée) ; expériences de la partie 11 faites à 5 sur 6 le 2026-12-21 (journal M1 ; M1.39 non cochée : la mise en forme et les expériences Grafana restent à faire) ; `/metrics` en 404 après correction.

# 8. Limites et perspectives

**Limites assumées**
- **`main` non protégée techniquement** (M1.30 reportée) : PR, SonarQube et approbation reposent sur la discipline ;
  `sonarqube` bloque le déploiement, pas la fusion.
- **Décisions 0013, 0014, 0016 encore « Proposée »**, comme 0001 à 0004 et 0015 : 7 sur 16 sont « Acceptée ». M1.21
  (faire accepter 0013, lever les réserves) n'est pas faite.
- **Un seul administrateur** : la clé SSH reste sur le poste de M1.
- **Une VM Spot** : pas de haute disponibilité ; arrêt chaque nuit à 23:00 UTC (la surveillance ne voit rien alors,
  0016) ; 2 vCPU et 8 Go partagés entre API, IA, base, Prometheus, Grafana.
- **Sauvegardes** : sur le disque de la VM ; copie hors VM manuelle, non chiffrée par le script ; vidéos non dupliquées.
- **Exécuteur** : exécute du code de workflow ; `docker` vaut root (0013).
- **Compose local** : `postgres`, `mlflow`, `backend` publient 5432, 5000, 8000 sur toutes les interfaces (seuls
  `prometheus` et `grafana` sont à `127.0.0.1`) ; le journal du 2026-12-16 le note « prochaine étape », non fait.
- **En attente** : M1.20 (mesure), M1.22 (revue du Sprint 3), M1.36 (`ruff format`), M1.39 (expériences : 5 sur 6 faites dans la CI le 2026-12-21, restent la mise en forme et les trois expériences Grafana).
- **Pas de temps réel** : vidéos envoyées puis analysées en tâche de fond (`docs/CONTEXT.md`).

**Pistes, non décidées** : GitHub Pro (Student Developer Pack) ou dépôt public pour protéger `main` ; copie hors VM
automatisée et chiffrée ; VM standard si le quota change ; IA en service séparé (C4 le permet, 0001) ; passer les
décisions « Proposée » en « Acceptée ».

# 9. Questions probables du jury et réponses

**1. Pourquoi une VM plutôt qu'un service géré comme App Service ?**

L'analyse vidéo demande MediaPipe, de la mémoire, un volume pour les vidéos et PostgreSQL : une VM avec Docker Compose
réunit tout (`plan-tp-integrateur.md`). L'ancien plan (Space Hugging Face, Supabase) tombait en veille et dispersait
des données de santé (0010). Le quota des VM standard était à 0 sur notre abonnement étudiant, d'où le Spot. La fiche
0010 compare surtout avec l'ancien plan ; App Service n'est cité que dans le plan du TP.

**2. Comment protégez-vous les secrets ?**

Rien dans le code : tout vient d'un `.env` sur la VM, en droits 600, jamais versionné ni écrasé par le déploiement. Le
Compose refuse de démarrer si une variable obligatoire manque ; `check.sh` vérifie droits, longueur de `JWT_SECRET` et
absence de mot de passe d'exemple, sans rien afficher. Le déploiement n'utilise aucun secret GitHub ; le seul secret
actif y est `SONAR_TOKEN`.

**3. Expliquez votre chaîne CI/CD.**

À chaque PR : qualité, contrats, tests des blocs, modèles, SonarQube ; un étage en échec arrête les suivants. À la
fusion sur `main`, `deploy` ne part que si tout est vert : il copie le code, reconstruit l'image, relance les services
et vérifie base, stockage, HTTPS et modèles. Vercel reconstruit l'interface de son côté.

**4. Pourquoi un exécuteur sur la VM plutôt que SSH ? Et le SSH ouvert à tous ?**

Le port 22 n'acceptait alors que l'adresse de M1 et celles de GitHub changent sans cesse. L'exécuteur appelle GitHub par
une connexion sortante : aucun port, aucune clé confiée. Risque accepté et écrit : il exécute les workflows. Plus tard,
l'adresse de M1 changeait trop : le port 22 a été ouvert (0014) avec clé seule, `root` refusé, `fail2ban` et contrôle
par `check.sh`. La clé devient la seule protection, elle reste sur le poste de M1.

**5. Que veut dire « contrats figés » ?**

Les formats échangés sont des modèles Pydantic figés en version 1.0 à J2, avec exemples et tests : chacun travaille sur
des stubs sans attendre les autres (0002). Toute modification passe par une PR « contrat » validée par les
consommateurs, et la CI échoue si un format dévie. Champ optionnel permis ; suppression ou renommage interdits après J10.

**6. Comment travaillez-vous sans réunion quotidienne ?**

Par écrit : un journal par membre, une CI qui refuse du code sans entrée de journal, une fiche pour chaque décision
multi-blocs, des tâches numérotées (M1.x, M4.x). M1 teste les branches, fixe l'ordre de fusion et relit. Limite : ce
contrôle est humain, GitHub n'appliquant pas `CODEOWNERS` sur notre dépôt privé gratuit.

**7. Comment encadrez-vous l'usage des assistants IA ?**

`AGENTS.md` impose de lire contexte, contrat et journal, de ne modifier que ses dossiers, de signaler tout changement
de contrat. Chaque entrée de journal indique ce que l'assistant a généré ; le membre relit et reste responsable (0003).
La relecture sert : le 2026-12-20, une phrase fausse (« le site tourne avec les vrais modèles », alors que la VM était
en `stub`) a été corrigée publiquement.

**8. Que se passe-t-il si la base est perdue ?**

Un dump est fait chaque jour à 22:45 UTC (7 gardés sur la VM) et une copie hors VM est tirée à la main chaque semaine et
avant chaque démo. `restore.sh` restaure en une transaction, avec confirmation. L'essai du 2026-12-13 a retrouvé
4 comptes, 2 programmes et 3 vidéos identiques à l'octet près. Point faible : la copie dépend de la discipline de M1.

**9. Combien coûte l'infrastructure ?**

Vercel Hobby, DagsHub, SonarQube Free, GitHub et Let's Encrypt sont gratuits. Seule la VM consomme le crédit Azure for
Students : 0,0198 $/h en Spot contre 0,1070 $/h en standard (prix affichés le 2026-11-16), avec arrêt automatique à
23:00 UTC. Le montant du crédit et la consommation réelle ne sont pas dans le dépôt.

**10. Est-ce scalable ? Tient-elle la charge ?**

Pas démontré en ligne : l'analyse tourne dans le processus de l'API, sur 2 vCPU. La décision 0001 le dit : plusieurs
analyses simultanées ralentissent l'API ; parades prévues : processus séparé, puis service d'IA à part grâce au contrat C4.
Le test JMeter (5 patients, 1 kiné) vise l'API locale en `stub`, jamais la VM. La mémoire de l'IA sur la VM reste à
mesurer (M1.20).

**11. Et si Azure arrête la VM Spot ?**

Elle est désallouée, le disque est conservé ; on la redémarre depuis le portail et conteneurs, base et `.env`
reviennent. Un déploiement demandé entre-temps attend jusqu'à 24 h. Plan B de la démo : `docker compose up -d --build
--wait` en local. Nous n'avons documenté que l'arrêt automatique du soir, pas d'éviction réelle.

**12. Pourquoi Vercel et la VM ?**

Vercel sert l'interface Next.js gratuitement et se met à jour seul, mais limite les requêtes à 4,5 Mo : le navigateur
envoie donc les vidéos (50 Mo au plus) directement à l'API de la VM en HTTPS, d'où un CORS strict. Seul Caddy est
exposé côté VM.

**13. Qu'avez-vous retenu de l'incident `/metrics` ?**

Qu'un contrôle automatique vaut mieux que la confiance : `check.sh` a vu `/metrics` à 200 alors que Caddy devait
répondre 404. Cause : un fichier de configuration remplacé sans que le conteneur le relise. `deploy` recrée désormais
Caddy quand le Caddyfile change. Ce correctif n'a pas été testé en CI avant fusion.

**14. Pourquoi n8n est-il en réserve ?**

Il devait notifier le kiné et envoyer un rapport hebdomadaire, mais il n'est pas indispensable au parcours et le
professeur ne l'a pas demandé (0007). C6 est écrit mais non figé ; sans `N8N_WEBHOOK_URL`, le backend n'envoie rien.
Réactivation estimée à environ 2 jours (0007).

**15. `main` est-elle protégée ?**

Non, pas techniquement : GitHub n'applique ni protection ni `CODEOWNERS` sur un dépôt privé gratuit (M1.30
reportée). Nous compensons par une règle d'équipe, la case SonarQube vérifiée par M1, et `sonarqube` qui empêche de
déployer une version refusée. Le cas de la #88, fusionnée sans approbation, le montre.

# 10. Questions pièges et erreurs à éviter

1. **« Main est protégée »** : faux. Protection reportée (M1.30), compensée par une règle d'équipe et un déploiement
   conditionné à `sonarqube`.
2. **« Toutes les décisions sont acceptées »** : faux. 7 sur 16 ; 0013, 0014 et 0016 sont « Proposée ».
3. **« L'analyse prend X secondes en ligne »** : aucune mesure sur la VM (M1.20 non cochée) ; les 12,9 à 19,3 s du
   journal viennent d'un Mac. Ne pas parler de temps réel : la vidéo est analysée après envoi.
4. **« La VM est toujours disponible »** : faux (Spot, arrêt à 23:00 UTC, un administrateur). Dire : disponibilité de
   démonstration, plan B local, sauvegardes.
5. **« Pas de SSH donc déploiement sûr »** : nuancer. L'exécuteur exécute du code de workflow, `docker` vaut root, et
   le SSH est ouvert à tous (0014), protégé par clé seule et `fail2ban`.
6. **« Nous avons testé la charge de la production »** : faux. JMeter vise l'API locale en `stub` (garde-fou
   `allow_remote`) : 90 requêtes, 0 erreur, P95 de 8 à 16 ms, en local.
7. **« Les sauvegardes sont automatiques et hors site »** : faux. Le dump quotidien reste sur la VM ; la copie hors VM
   est manuelle, sur le poste de M1.
8. **« L'IA a tout écrit » ou « l'IA ne se trompe jamais »** : deux faux. L'assistant produit, M1 relit, teste et
   fusionne ; des erreurs ont été corrigées dans les journaux (2026-12-20, 2026-11-25).

Pièges proches : « n8n est déployé » (non, en réserve) ; « les expériences de la partie 11 sont faites » (5 sur 6 dans la CI le 2026-12-21, avec lien de run ; la mise en forme attend M1.36 et les expériences Grafana ne sont pas faites).

# 11. Discours oral (≈ 2 minutes, ≈ 300 mots)

Bonjour, je suis Aymane, chef de projet et responsable de la plateforme de livraison. Mon rôle tient en deux verbes :
piloter et livrer.

Piloter, c'est faire avancer six personnes en parallèle sans qu'elles se marchent dessus. Nous avons figé les formats
d'échange, les contrats, dès le deuxième jour : chaque bloc a pu travailler sur des versions factices des autres. Tout
est écrit : un journal par membre, seize fiches de décision, des sprints aux tâches numérotées. Et nous avons encadré
les assistants IA : ils lisent le contexte et les contrats, ne touchent qu'au dossier du membre, chaque entrée de
journal dit ce qu'ils ont généré, et je relis.

Livrer, c'est la chaîne qui va d'un push à un site en ligne. Une PR passe par la qualité, les contrats, les tests, la
vérification des modèles et SonarQube. À la fusion sur main, un exécuteur GitHub installé sur notre machine virtuelle
Azure copie le code, reconstruit l'image Docker, relance les services et vérifie la base, le HTTPS et les modèles. Pas
de port à ouvrir, pas de clé confiée à GitHub. Caddy sert l'API en HTTPS, l'interface est sur Vercel, les modèles sur
DagsHub, et la base et les vidéos vivent sur des volumes sauvegardés chaque jour.

Nous avons eu de vraies difficultés : un quota Azure à zéro, qui nous a menés à une VM Spot ; un accès SSH qu'il a
fallu repenser ; un défaut de Caddy qui laissait la route de métriques publique, détecté par notre propre script de
contrôle.

Je suis honnête sur les limites : sur un dépôt privé gratuit, la branche main n'est pas protégée techniquement ; la copie
des sauvegardes hors de la VM est manuelle ; le temps d'analyse sur la VM reste à mesurer.

Ce que j'en retiens : un projet d'équipe tient moins par le code que par des règles écrites, des vérifications
automatiques, et le courage de noter ce qui ne marche pas. Merci.

# 12. Checklist de maîtrise

- [ ] Je cite les 6 rôles, ce que M1 possède et l'interface avec M6 (`deploy` dépend de ses jobs).
- [ ] Je décris les 10 jobs de `ci.yml` et ceux de M1 (`deploy`, `journal`).
- [ ] Je sais pourquoi `deploy` ne tourne jamais sur une PR et à quoi sert `concurrency`.
- [ ] Je déroule les 5 étapes de `deploy` dans l'ordre.
- [ ] J'explique l'exécuteur auto-hébergé, son avantage et son risque (0013).
- [ ] Je décris le chemin navigateur, Vercel, Caddy, backend, PostgreSQL, volumes, DagsHub.
- [ ] Je cite les ports ouverts (22, 80, 443) et ceux jamais ouverts (5432, 8000).
- [ ] Je sais où vit chaque secret et ce que `check.sh` vérifie.
- [ ] J'explique l'incident Caddy / `/metrics` et son correctif (empreinte du Caddyfile).
- [ ] Je raconte le quota Azure et le choix du Spot, avec les prix de la fiche 0010.
- [ ] Je justifie le SSH ouvert à tous (0014) et ses garde-fous.
- [ ] Je raconte la #88 fusionnée sans approbation et la réserve M1.15 / M1.17.
- [ ] J'explique pourquoi M1.30 est reportée et ce qui compense.
- [ ] Je déroule sauvegarde (22:45 UTC, 7 gardées, relecture) et restauration (une transaction).
- [ ] Je décris une PR « contrat » (modèle, exemple, tests, page, relecteurs).
- [ ] Je cite les statuts des décisions (7 acceptées, 3 de M1 encore proposées) sans les embellir.
- [ ] Je connais ce qui n'est pas mesuré : temps d'analyse sur la VM, charge en ligne, éviction Spot.
- [ ] Je sais dire ce que font `.lock`, `--require-hashes` et `--only-binary`.
- [ ] Je rappelle les règles d'usage de l'IA avec un exemple d'erreur corrigée.
- [ ] Je récite mon discours de 2 minutes sans notes.

# 13. Faits chiffrés vérifiés

| Fait | Valeur | Source ou commande |
|---|---|---|
| Commits sur `main` | 256 (257 sur la branche `m5/email-sans-regex`) | `git rev-list --count main` |
| Commits de fusion | 109, dont 101 « Merge pull request » (jusqu'à #105) | `git rev-list --count --merges main` ; `git log main --merges --format=%s \| grep -c "^Merge pull request"` |
| Fusions par auteur | 105 au nom de M1, 2 Adil-Bouhoum, 2 Achraf Abderrazik | `git log main --merges --format=%an \| sort \| uniq -c` |
| Commits hors fusion par auteur | M1 70, Adil-Bouhoum 26, Achraf Abderrazik 23, Othmanno 18, Younes Mach 10 (total 147) | `git shortlog -sn --no-merges main` |
| Période | premier commit 2026-11-02 ; 32 jours distincts avec commits | `git log main --format='%ad' --date=short \| sort -u \| wc -l` |
| Journal M1 | 37 entrées, 529 lignes | `grep -c '^## 20' docs/journal/M1.md` |
| Décisions | 16 (0001 à 0016) : 7 Acceptée, 1 Remplacée en partie, 8 Proposée | `docs/decisions/README.md` |
| Contrats | 8 (C1 à C8), C6 en réserve, 7 actifs | `docs/contrats/README.md` |
| Jobs CI | 10 : `lint`, `contracts`, `frontend`, `backend`, `ai`, `model`, `performance`, `sonarqube`, `journal`, `deploy` | `grep -nE '^  [a-z_]+:$' .github/workflows/ci.yml` |
| Prérequis de `deploy` | 6 jobs : `frontend`, `backend`, `ai`, `model`, `performance`, `sonarqube` | `needs:` de `deploy` |
| `ci.yml` | 336 lignes, 15 commits | `wc -l` ; `git log --oneline -- .github/workflows/ci.yml \| wc -l` |
| Scripts de la VM | 6 `.sh`, 540 lignes (`check.sh` 216, `restore.sh` 74, `setup.sh` 73, `install-runner.sh` 64, `backup.sh` 59, `pull-backup.sh` 54) ; 8 fichiers avec les 2 unités systemd, 565 lignes | `wc -l infra/vm/*` |
| Production | 5 services, 6 volumes | `infra/docker-compose.prod.yml` |
| Dépendances verrouillées | 108 paquets (backend), 96 (IA) | `grep -c '^[a-zA-Z0-9_.-]*==' infra/*.lock` |
| Commits touchant `infra/`, `docs/` | 34 et 159 | `git log --oneline -- infra \| wc -l` ; `-- docs` |
| Déploiements du 2026-12-13 | 2 min 20 s puis 22 s | journal 2026-12-13 |
| Vercel | « Ready » en 36 s | journal 2026-12-14 |
| Test de la VM (M1.8) | image 30 s, 45 Mo en 3,6 s, environ 110 Mo de mémoire, disque 13,7 % de 28 Go | décision 0010 |
| Restauration essayée | 4 comptes, 2 programmes, 3 vidéos, md5 identique | `infra/README.md`, « Sauvegardes » |
| Prix et quota Azure | 0,0198 $/h Spot contre 0,1070 $/h ; quota standard 0 vCPU, Spot 3 vCPU ; Dasv7 0 → 2 refusée | décision 0010 |
| Limites de plateformes | 2 000 min d'Actions par mois ; DagsHub privé 2 personnes ; plan Team 119 $ par personne et par mois | `ci.yml`, journal 2026-12-01 |
| SonarQube | 15 alertes (2026-11-09), 0 ouverte (2026-11-14) ; couverture 65,1 % pour 80 % exigés (2026-12-20) | décision 0009 |
| Surveillance (interface M6) | 14 panneaux, 4 alertes, scrutation 15 s, conservation 15 j et 2 Go | journal 2026-12-20, `docker-compose.prod.yml` |

**Non confirmé dans le dépôt** : existence et rôle de M6 ; éviction Spot réelle ; montant du crédit Azure ; temps
d'analyse et mémoire sur la VM ; expériences restantes de la partie 11 (mise en forme, Grafana) ; durée des runs de CI complets ;
comparaison explicite de Caddy avec un autre proxy ; `/metrics` en 404 après correction.


# Questions transversales (toute l'équipe doit savoir répondre)

**1. Pourquoi un monolithe modulaire et pas des microservices ?**
Une équipe de six sur 30 jours n'a pas besoin de la complexité des services répartis. Un seul processus d'API lance l'analyse en tâche de fond ; l'IA est un module Python. Le contrat C4 permettrait de la séparer plus tard si la charge l'exigeait (décision 0001).

**2. À quoi servent les contrats figés ?**
À travailler en parallèle. Chaque bloc s'appuie sur un format écrit à J2 et testé ; jusqu'à J18, chacun a utilisé des simulations (stub de l'IA, mode démo du frontend). Modifier un contrat exige une PR approuvée par les consommateurs.

**3. Quel est le résultat de l'IA, et l'objectif est-il atteint ?**
Non. L'objectif était un F1 supérieur à 0,80 par type d'erreur ; nous obtenons un F1 macro de 0,43 (squat) et 0,44 (bras) sur une personne jamais vue. La cause principale est le jeu de données : 5 personnes. Nous l'assumons et avons ajouté des garde-fous (repli sur les règles, refus des vidéos inexploitables, seuil qui limite les fausses alertes).

**4. Pourquoi ne pas avoir utilisé un grand modèle de langage ?**
Le périmètre l'exclut : l'objectif est un retour structuré et reproductible (codes d'erreur et messages validés d'un catalogue), pas un texte généré. C'est une vision par ordinateur classique plus un apprentissage supervisé.

**5. Comment protégez-vous les données de santé ?**
Ce qui est en place : rôles relus en base à chaque requête, droits dans les requêtes (404 pour une ressource d'autrui), l'admin n'accède qu'à des statistiques, HTTPS avec HSTS, secrets hors du code, base jamais exposée. Ce qui n'est **pas** fait : aucune étude RGPD, pas de limitation des tentatives de connexion. Les données actuelles sont des données de démonstration.

**6. Qu'est-ce qui empêche de mettre en ligne une version cassée ?**
La CI : le déploiement dépend de six jobs (tests frontend, backend et IA, vérification des modèles, performance JMeter, Quality Gate SonarQube). Limite honnête : la branche `main` n'est pas protégée techniquement (dépôt privé gratuit) : la chaîne bloque la **mise en ligne**, pas la **fusion**.

**7. Pourquoi une machine virtuelle Azure et pas un service géré ?**
L'analyse vidéo demande MediaPipe, de la mémoire, un volume pour les vidéos et PostgreSQL : une VM avec Docker Compose réunit tout. Le quota Azure standard était à 0 : la VM est en **Spot** (moins chère, mais interruptible, arrêtée la nuit). Décision 0010.

**8. Que se passe-t-il si le modèle ne se charge pas ?**
`analyze()` retombe sur les règles : le résultat reste « done », `model_version` est vide. Une alerte Grafana « modèle non chargé » le rend visible. Un retour silencieux aux règles a été constaté le 20 décembre et a justifié cette alerte et un contrôle après chaque déploiement.

**9. Comment avez-vous utilisé les assistants d'IA ?**
De façon encadrée : `AGENTS.md` fixe les règles (ne modifier que ses dossiers, ne pas toucher aux contrats sans le signaler), chaque journal indique ce que l'assistant a produit, et le membre relit et reste responsable. Nous ne présentons pas ce code comme écrit sans assistance.

**10. Quelle a été la plus grande difficulté ?**
Techniquement : peu de personnes dans les données (risque de sur-apprentissage sur les individus), traité par une validation par participant. Organisationnellement : une PR « contrat » fusionnée sans approbation parce que GitHub n'applique pas CODEOWNERS sur un dépôt privé gratuit ; nous avons posé une règle d'équipe et obtenu l'accord après coup.

**11. Qu'est-ce qui n'est pas terminé ?**
La vidéo annotée n'est pas servie à l'interface, la gestion des comptes admin et l'ajout de patient depuis l'interface manquent, le temps d'analyse sur la VM n'est pas mesuré, les expériences de validation de la chaîne ne sont pas faites, et le test utilisateur n'est pas documenté.

**12. Que feriez-vous avec plus de temps ?**
Plus de personnes et de vidéos réelles, messages relus par un kinésithérapeute, protection de `main` (GitHub Pro), limitation des tentatives de connexion et étude RGPD, notification des alertes, vidéo annotée lisible.

**13. Quelle est la place d'Ilias (M6) dans le projet ?**
M6 reprend la responsabilité de la qualité, de la validation et de la surveillance (jobs de CI, SonarQube, JMeter, Prometheus, Grafana). Ces composants ont été construits avant son attribution ; il en assume l'exploitation et l'évolution et reprend les tâches ouvertes de ce domaine. Ne jamais dire qu'il a écrit ce qui existait déjà.
