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
⑥ GitHub Actions : à chaque fusion sur main, tests puis mise à jour de la VM par l'exécuteur GitHub installé dessus
  (aucun port à ouvrir, décision 0013) ; Vercel se met à jour seul
```

## Les éléments et leurs responsables

| # | Élément | Plateforme | Ce qui y tourne | Met en place | Responsable du contenu | Quand |
|---|---|---|---|---|---|---|
| ① | Interface | **Vercel** (Hobby, gratuit) | Next.js, dossier `frontend/` | M1 : projet Vercel relié au dépôt (fait, M1.12 : mode démo) | **M5** | J17–J18 |
| ② | API + IA | **Machine virtuelle Azure** (Docker Compose) | Caddy (HTTPS), FastAPI, `analyze()`, modèles | M1 : VM, Docker, `infra/docker-compose.prod.yml`, `.env` de la VM | **M4** (API), **M2 / M3** (IA) | Test S1, en ligne J18 |
| ③ | Base de données | **PostgreSQL 16 sur la VM** (conteneur, jamais exposé) | Tables du contrat C3 | M1 : volume `pgdata`, sauvegardes | **M4** | Sprint 2 |
| ④ | Stockage des vidéos | **Disque de la VM** (volume `videos`) | Vidéos ≤ 50 Mo (contrat C1) | M1 : volume, sauvegardes | **M4** : `storage.py` (implémentation locale, `STORAGE_BACKEND=local`) | Sprint 2 |
| ⑤ | Suivi des modèles | **DagsHub** (MLflow hébergé) | Expériences, registre des modèles | M1 : dépôt DagsHub, accès M2 / M3 (fait, M1.12) | **M2** (squat), **M3** (bras) | Sprint 2 |
| ⑥ | Déploiement continu | **GitHub Actions** | Tests puis mise à jour de la VM par l'exécuteur GitHub installé dessus (job `deploy`, décision 0013) | **M1** | M1 | J18 |

**Règle :** M1 crée les comptes et branche les plateformes ; chaque membre reste responsable de ce qu'il y met.
Les secrets ne circulent jamais par message ni dans le code.

## Configuration par plateforme

| Plateforme | Variables (secrets en gras) | Où les saisir |
|---|---|---|
| Vercel | `NEXT_PUBLIC_API_URL` = adresse HTTPS de la VM (`https://coach-kine.francecentral.cloudapp.azure.com`), `NEXT_PUBLIC_MOCK` (`0` en Production depuis M1.16, `1` en Preview) | Vercel → Settings → Environment Variables (voir « Vercel » ci-dessous) |
| Machine virtuelle Azure | `POSTGRES_USER`, **`POSTGRES_PASSWORD`**, `POSTGRES_DB`, **`DATABASE_URL`** (vers le conteneur `postgres`), **`JWT_SECRET`**, `ALLOWED_ORIGINS` = adresse Vercel, `AI_MODE=local` (vrais modèles depuis M1.19), `AI_ANNOTATED_VIDEO=0` (vidéo annotée coupée jusqu'à M4.16, voir `.env.example`), `STORAGE_BACKEND=local`, `STORAGE_DIR=/storage`, `MLFLOW_TRACKING_URI`, `MLFLOW_TRACKING_USERNAME`, **`MLFLOW_TRACKING_PASSWORD`**, **`GRAFANA_ADMIN_PASSWORD`** (décision 0016) | Fichier `/opt/coach-kine/.env` sur la VM, lisible par l'administrateur seul, jamais versionné |
| GitHub Actions | Déploiement : **aucun secret** (l'exécuteur de la VM lit `/opt/coach-kine/.env` ; ni SSH ni clé de déploiement, décision 0013). Variable (onglet *Variables*, pas *Secrets*) `MLFLOW_TRACKING_URI` = adresse DagsHub, lue par le job `model` (M1.35). Secret **`SONAR_TOKEN`** : jeton SonarQube Cloud du job `sonarqube` (M1.38, décision 0009). `MLFLOW_TRACKING_USERNAME`, **`MLFLOW_TRACKING_PASSWORD`** (jeton DagsHub de la VM, saisis à M1.12, inutilisés pour l'instant) | Dépôt → Settings → Secrets and variables → Actions |
| PC de M2 / M3 | `MLFLOW_TRACKING_URI`, `MLFLOW_TRACKING_USERNAME`, **`MLFLOW_TRACKING_PASSWORD`** (jeton DagsHub personnel) | Variables du terminal (voir « DagsHub » ci-dessous) : les scripts d'entraînement lisent l'environnement, pas le fichier `.env` |

`SUPABASE_URL` et `SUPABASE_SERVICE_KEY` ne servent plus.
Le code ne change pas entre le local et la mise en ligne : seules ces valeurs changent (`.env.example`).

## DagsHub et Vercel (comptes créés à M1.12)

### DagsHub : MLflow hébergé

| | |
|---|---|
| Dépôt | `BADIAMOHAMEDAYMANE/coach-kine` sur dagshub.com, administré par M1 (créé le 2026-11-28) ; **public depuis le 2026-12-01** (privé, le plan gratuit n'accepte que 2 personnes, propriétaire compris : M3 ne pouvait pas être ajouté) |
| Adresse MLflow | `https://dagshub.com/BADIAMOHAMEDAYMANE/coach-kine.mlflow` (valeur de `MLFLOW_TRACKING_URI`) |
| Accès | M1 invite chaque membre qui publie (Settings → Collaboration → Invite collaborators) : droit **Write** pour M2 et M3. Lire les essais et le registre ne demande ni compte ni jeton |
| Visibilité | tout le monde peut lire les essais (paramètres, métriques, étiquettes), les artefacts (dont les tableaux par personne, comme `reglages_par_personne.csv`, qui portent les identifiants des personnes de REHAB26) et les modèles publiés. Écrire demande toujours un jeton. Licence de REHAB26 à vérifier : si elle interdit de diffuser ce qui est tiré du jeu, repasser le dépôt en privé |
| Jetons | **un jeton par personne** (avatar → Your settings → Tokens), jamais partagé ni versionné ; un jeton à part pour la VM (`vm-coach-kine`), rangé dans les secrets GitHub |
| Compatibilité | vérifiée le 2026-11-28 avec le client MLflow 3.18 : essai, `log_model`, publication dans le registre, alias `production`, modèle relu par l'alias. Le plan B (serveur MLflow 3.18 du Compose sur la VM) n'est pas nécessaire |

Se connecter depuis son PC (zsh ; le jeton est saisi sans s'afficher ni entrer dans l'historique) :

```bash
export MLFLOW_TRACKING_URI="https://dagshub.com/BADIAMOHAMEDAYMANE/coach-kine.mlflow"
export MLFLOW_TRACKING_USERNAME="<nom DagsHub>"
read -s "MLFLOW_TRACKING_PASSWORD?Jeton DagsHub : " && export MLFLOW_TRACKING_PASSWORD
echo ${#MLFLOW_TRACKING_PASSWORD}   # 40 : le jeton est bien chargé (sa valeur ne s'affiche pas)
```

Sous Windows (PowerShell) : `$env:MLFLOW_TRACKING_URI="…"`, `$env:MLFLOW_TRACKING_USERNAME="…"`,
`$env:MLFLOW_TRACKING_PASSWORD = Read-Host "Jeton"`. Ne jamais coller un jeton dans une commande, un message ou
un fichier du dépôt ; un jeton exposé se révoque tout de suite et se remplace.

Publier : `python -m ai.training.arm_abduction.model --publish` (M3.11) ; squat : M2.12. Sans
`MLFLOW_TRACKING_URI`, les scripts écrivent dans la base locale `mlruns/` (hors Git), et rien ne part sur DagsHub.

### Vercel : l'interface

| | |
|---|---|
| Projet | `coach-kine` (plan Hobby, compte de M1), relié au dépôt GitHub (application Vercel limitée à ce seul dépôt) |
| Adresse | `https://coach-kine.vercel.app` (premier déploiement le 2026-11-28, en mode démo) |
| Import | **un seul projet**, dossier racine **`frontend`**, préréglage **Next.js** : ne pas importer en « Services » (le backend et l'IA sont sur la VM), pas de `vercel.json` |
| Build | réglages par défaut (`npm run build`, qui lance `npm run sync`). L'option « Include files outside the root directory in the Build Step » doit rester **activée** : `sync` lit `contracts/` et `data/catalogs/` |
| Variables | `NEXT_PUBLIC_MOCK` : `0` en Production (API de la VM, depuis M1.16), `1` en Preview (mode démo) ; `NEXT_PUBLIC_API_URL=https://coach-kine.francecentral.cloudapp.azure.com`. Type **Config**, jamais « Secret » : toute variable `NEXT_PUBLIC_*` est lisible dans le navigateur (Vercel le signale), et une variable « Secret » ne peut ni être relue ni redevenir « Config » (la supprimer, puis la recréer) |
| Mises à jour | Vercel reconstruit seul à chaque fusion sur `main` ; aucun secret GitHub n'est nécessaire pour lui |

**Bascule sur l'API de la VM (M5.12, M1.16)** : voir « Mise en ligne » dans la partie sur la VM ci-dessous ; côté
Vercel, `NEXT_PUBLIC_MOCK=0` en Production (Preview reste en mode démo), puis **Redeploy** sans cache (les variables
`NEXT_PUBLIC_*` sont figées au build).

Plan Hobby : M1 est le seul membre du projet Vercel ; M5 suit les déploiements depuis GitHub et demande à M1 tout
changement de variable (`frontend/docs/bascule-api-reelle.md`).

## La machine virtuelle Azure

### Caractéristiques (créée le 2026-11-16, M1.8)

| | |
|---|---|
| Abonnement | Azure for Students (compte EMSI de M1), groupe de ressources `rg-coach-kine` |
| Région | France Central |
| Taille | `Standard_D2as_v7` (2 vCPU, 8 Go) en **Spot** (éviction « capacité seulement », arrêt et désallocation) : le quota des VM standard est à 0 pour cet abonnement, et Azure for Students n'accepte pas d'augmentation (décision 0010, M1.13) |
| Système | Ubuntu Server 24.04 LTS (x64, Gen2, lancement fiable) ; Docker et Docker Compose installés par cloud-init |
| Disque | SSD Standard 30 Go (système, base et vidéos) |
| Adresse | IP publique statique, nom DNS `coach-kine.francecentral.cloudapp.azure.com` |
| Accès | SSH par clé seule (utilisateur `azureuser`, clé `coach-kine-vm_key.pem` gardée par M1), administré par M1 ; ports ouverts à toutes les adresses : 80, 443 et 22 (décision 0014) |
| Arrêt automatique | 23:00 UTC chaque soir, avec un e-mail d'avertissement ; la redémarrer depuis le portail |

### Règles

- **HTTPS obligatoire.** L'interface Vercel est en HTTPS, et le navigateur refuse qu'une page HTTPS appelle une API
  en HTTP. **Caddy** obtient et renouvelle seul un certificat (Let's Encrypt) pour le nom DNS Azure de la VM.
- **Ports ouverts** (groupe de sécurité réseau `coach-kine-vm-nsg`) : 443 (API), 80 (obtention du certificat) et
  22 (SSH), pour toutes les adresses. Le port 22 n'acceptait que les adresses de M1 (M1.13), mais elles changeaient
  trop souvent : règle `SSH` (priorité 300) ouverte à toute source depuis le 2026-12-16 (décision
  [0014](../docs/decisions/0014-ssh-ouvert-a-toutes-les-adresses.md)). **Jamais** 5432 (PostgreSQL) ni 8000
  (FastAPI) : Caddy, le backend et la base se parlent à l'intérieur de Docker.
- **SSH par clé seule**, puisque le port 22 est ouvert à tous : `setup.sh` installe
  `/etc/ssh/sshd_config.d/00-coach-kine.conf` (mots de passe et connexion `root` refusés ; lu avant les fichiers
  d'Azure, il l'emporte sur eux) et **fail2ban**, qui bannit un temps les adresses qui accumulent les échecs. Le
  compte `azureuser` n'a pas de mot de passe (verrouillé).
- **Ne jamais utiliser « Réinitialiser le mot de passe »** du portail Azure : elle peut réactiver la connexion par
  mot de passe. Clé perdue : VM → Aide → Réinitialiser le mot de passe → mode **« Réinitialiser la clé publique
  SSH »**, puis relancer `setup.sh`.
- **Vérifier** : `ssh -i ~/.ssh/coach-kine-vm_key.pem azureuser@coach-kine.francecentral.cloudapp.azure.com` ouvre
  une session depuis n'importe quel réseau ; sur la VM, `sudo /opt/coach-kine/infra/vm/check.sh` (partie « Accès
  SSH ») contrôle les réglages, et `sudo fail2ban-client status sshd` compte les adresses bannies.
- **Disque persistant.** Contrairement au Space, la base et les vidéos restent sur la VM (volumes `pgdata` et
  `videos`). La base est sauvegardée chaque jour sur la VM ; la base et les vidéos sont copiées hors de la VM
  chaque semaine et avant chaque démo (voir « Sauvegardes » ci-dessous).
- **Coût.** La VM consomme le crédit tant qu'elle est allumée : activer l'**arrêt automatique** la nuit, l'arrêter
  depuis le portail (état « Désallouée ») quand personne ne s'en sert, et vérifier le crédit chaque semaine.
- **Mises à jour de sécurité** automatiques du système (`unattended-upgrades`, réglé par `infra/vm/setup.sh`).
  Pas de redémarrage automatique : l'arrêt du soir et le démarrage suivant appliquent les mises à jour du noyau.
- **Journaux des conteneurs** limités à 3 × 10 Mo par service (`x-logging` de `infra/docker-compose.prod.yml`).
- **Secrets** uniquement dans `/opt/coach-kine/.env` sur la VM et dans les secrets GitHub ; jamais dans le dépôt
  ni dans un message.

### Préparer la VM (M1.11)

Tout se fait depuis le dossier du dépôt sur la VM, `/opt/coach-kine`, avec le `.env` de la VM à sa racine.

1. **Code à jour sur la VM.** Depuis M1.14, le job `deploy` copie `main` à chaque fusion (« Déploiement continu »
   ci-dessous). À la main (première installation, dépannage), depuis le poste de M1, à la racine du dépôt, sur la
   branche à déployer (seuls les fichiers suivis par Git partent : jamais le `.env` du poste) :

   ```bash
   export VM_HOST=coach-kine.francecentral.cloudapp.azure.com
   git archive --format=tar HEAD | ssh -i ~/.ssh/coach-kine-vm_key.pem azureuser@$VM_HOST \
     'sudo -u deploy tar -x --no-same-owner -C /opt/coach-kine'
   ```

   Avant l'installation de l'exécuteur, `/opt/coach-kine` appartient encore à `azureuser` : retirer `sudo -u deploy`.

2. **`.env` de la VM** (`/opt/coach-kine/.env`, droits 600), à partir de `.env.example` : `API_DOMAIN` = nom DNS de
   la VM ; `POSTGRES_PASSWORD` et `JWT_SECRET` générés **sur la VM**, jamais recopiés ailleurs
   (`openssl rand -hex 24`, `openssl rand -base64 48`) ; `DATABASE_URL=postgresql+psycopg://<POSTGRES_USER>:<POSTGRES_PASSWORD>@postgres:5432/<POSTGRES_DB>` ;
   `AI_MODE=local` (vraie IA depuis M1.19 ; `stub` renvoie l'exemple fixe de C4 quelle que soit la vidéo) ;
   `MLFLOW_TRACKING_URI` = adresse DagsHub (lecture sans jeton, dépôt public) ; à M1.16 :
   `ALLOWED_ORIGINS=https://coach-kine.vercel.app` et `DEMO_MODE=0`. Un changement du `.env` n'est lu qu'à la
   création du conteneur : `docker compose -f infra/docker-compose.prod.yml --env-file .env up -d --force-recreate --no-deps --wait backend`.
   **Piège :** PostgreSQL ne lit `POSTGRES_PASSWORD` qu'à la création du volume `pgdata`. Changer le mot de passe
   dans le `.env` ensuite ne change pas celui de la base : l'API ne peut plus se connecter. Pour repartir d'une base
   vide (aucune donnée à garder) : `docker compose ... down -v`, ce qui efface aussi les vidéos.
3. **Réglages du système**, une fois puis après chaque changement de `infra/vm/` :
   `sudo bash infra/vm/setup.sh` (Docker au démarrage, `unattended-upgrades`, droits du `.env`, dossier
   `/var/backups/coach-kine`, minuteur de sauvegarde).
4. **Services** : `docker compose -f infra/docker-compose.prod.yml --env-file .env up -d --build --wait`
   (image de 2,8 Go avec l'IA : environ 3 min la première fois).
5. **Vérification** : `sudo infra/vm/check.sh`. « VM prête » = aucun `ÉCHEC` ; les `ATTENTION` (CORS, `DEMO_MODE`)
   sont réglées au premier déploiement (M1.16). À relancer après chaque déploiement et avant chaque démo.
   En `AI_MODE=local`, vérifier aussi que les modèles de production se chargent (sinon l'IA applique les règles, sans
   erreur visible, et `model_version` vaut `null`) et atteignent leur plancher de `f1_macro` ; attendu : une ligne
   `ok` par exercice. Le job `deploy` fait le même contrôle après chaque déploiement (M1.35) :
   `docker compose -f infra/docker-compose.prod.yml --env-file .env exec -T backend python - < infra/ci/check_models.py`.

### Sauvegardes

| | |
|---|---|
| Base, sur la VM | `infra/vm/backup.sh` : `pg_dump` (format « custom ») relu avant d'être gardé, dans `/var/backups/coach-kine/db/` (root seul), **7 dernières** gardées. Chaque jour à 22:45 UTC (minuteur `coach-kine-backup.timer`, avant l'arrêt de 23:00) ; si la VM était arrêtée, au démarrage suivant |
| Hors de la VM | `infra/vm/pull-backup.sh`, depuis le poste de M1 (seule adresse admise sur le port 22) : nouvelle sauvegarde de la base, copie des sauvegardes, puis synchronisation du volume `videos` (seuls les nouveaux fichiers sont transférés). **Chaque semaine et avant chaque démo** |
| Où, sur le poste | `~/coach-kine-backups/` (`db/` et `videos/`, droits 700), variable `DEST` : vidéos de patients et empreintes des mots de passe, donc jamais dans le dépôt ni dans un dossier synchronisé (iCloud, Drive), disque chiffré (FileVault) |
| Vidéos, sur la VM | pas de seconde copie sur la VM : le disque de 30 Go ne peut pas garder chaque vidéo deux fois |
| Journal | `journalctl -u coach-kine-backup.service` ; prochain passage : `systemctl list-timers coach-kine-backup.timer` |

```bash
export VM_HOST=coach-kine.francecentral.cloudapp.azure.com     # sur le poste de M1
infra/vm/pull-backup.sh
```

**Restaurer** (VM recréée, mauvaise manipulation, déploiement raté) : copier la sauvegarde et les vidéos sur la VM
(`rsync -a ~/coach-kine-backups/ azureuser@$VM_HOST:/tmp/restauration/`), puis sur la VM :

```bash
sudo infra/vm/restore.sh /tmp/restauration/db/coach-<date>.dump /tmp/restauration/videos
rm -rf /tmp/restauration                                       # données de patients : ne pas les laisser traîner
```

Le script relit la sauvegarde, demande confirmation, arrête l'API, remplace les tables en une seule transaction
(rien n'est changé en cas d'erreur), copie les vidéos dans le volume, puis relance l'API. Essai du 2026-12-13 sur
une copie locale de la VM (projet Compose à part) : tables vidées et vidéos effacées, puis restauration : 4 comptes,
2 programmes et 3 vidéos retrouvés, vidéo identique à l'octet près (md5), API saine (`app.check_connections`).

### Déploiement continu

Le déploiement ne passe pas par SSH : il faudrait confier à GitHub une clé de la VM, et le port 22 n'acceptait que
les adresses de M1 quand ce choix a été fait (M1.13, M1.14 ; il est ouvert à tous depuis la décision 0014). Un
**exécuteur GitHub** (*self-hosted runner*) installé sur la VM va donc chercher les jobs chez GitHub, par une
connexion sortante : **aucun port à ouvrir** (décision [0013](../docs/decisions/0013-deploiement-par-executeur-github-sur-la-vm.md), M1.14).

| | |
|---|---|
| Quand | à chaque fusion sur `main`, après les étapes 1 à 3 de la CI (qualité, contrats, tests et build, modèles en production, test de charge) ; ou bouton **Run workflow** (onglet Actions → CI → branche `main`) |
| Où | job `deploy` de `.github/workflows/ci.yml`, étiquette `coach-kine-vm` : seul ce job tourne sur la VM, jamais une pull request |
| Ce qu'il fait | copie le code dans `/opt/coach-kine` (le `.env` n'est ni copié ni effacé) ; `docker compose ... up -d --build --wait` ; `app.check_connections` et `https://<API_DOMAIN>/health` ; en `AI_MODE=local`, modèles chargés dans le conteneur (`infra/ci/check_models.py`, M1.35) ; supprime l'image précédente |
| Qui | utilisateur `deploy` de la VM (sans `sudo`, groupe `docker`), propriétaire de `/opt/coach-kine` ; ni secret GitHub, ni clé de déploiement |
| VM arrêtée | le job attend dans la file (24 h au plus) et part au démarrage de la VM ; au-delà, il échoue : le relancer avec **Run workflow** |
| Règle | ne jamais viser `self-hosted` ou `coach-kine-vm` ailleurs que dans le job `deploy` : depuis une pull request, ce serait exécuter du code sur la VM |

**Installer l'exécuteur** (une fois, M1) :

1. GitHub → dépôt → **Settings → Actions → Runners → New self-hosted runner** : noter le jeton d'enregistrement
   (ligne `--token`, valable 1 h). Ne rien lancer d'autre de cette page : le script s'en charge.
2. Sur la VM :

   ```bash
   sudo GITHUB_REPO_URL=https://github.com/BADIAMOHAMEDAYMANE/Coach-Kine bash /opt/coach-kine/infra/vm/install-runner.sh
   ```

   Le script crée l'utilisateur `deploy`, lui donne `/opt/coach-kine`, télécharge l'exécuteur (version et empreinte
   SHA-256 fixées), demande le jeton sans l'afficher, l'enregistre (nom et étiquette `coach-kine-vm`) et l'installe
   comme service systemd. Relançable sans risque.
3. Vérifier : la page **Runners** affiche `coach-kine-vm` « Idle » ; `sudo infra/vm/check.sh` → « exécuteur GitHub actif ».

Le `.env` appartient alors à `deploy` (droits 600) : le modifier avec `sudo nano /opt/coach-kine/.env`, puis
relancer les services. Journal de l'exécuteur : `journalctl -u 'actions.runner.*' -n 50`.

### Surveillance (M1.32, M1.33, décision 0016)

Prometheus lit `/metrics` de l'API toutes les 15 s, et Grafana affiche le tableau de bord et évalue les alertes. Les
deux tournent sur la VM, avec le reste (`infra/docker-compose.prod.yml`). Ils n'écoutent que sur `127.0.0.1`, et
Caddy refuse `/metrics` de l'extérieur (404).

**Avant le premier déploiement** : ajouter `GRAFANA_ADMIN_PASSWORD` au `.env` de la VM. Sans cette variable, toutes
les commandes `docker compose` de la VM échouent, déploiement compris. Pour générer un mot de passe :
`python3 -c "import secrets; print(secrets.token_urlsafe(24))"`.

**Ouvrir Grafana** depuis le poste, par un tunnel SSH, puis `http://localhost:3001` (utilisateur `admin`) :

```bash
ssh -i ~/.ssh/coach-kine-vm_key.pem -N -L 3001:localhost:3001 -L 9090:localhost:9090 azureuser@coach-kine.francecentral.cloudapp.azure.com
```

| | |
|---|---|
| Tableau de bord | Dossier **Coach-Kine** → « Coach-Kine — Production » ; décrit par `monitoring/grafana/dashboards/coach-kine.json`. Une modification faite dans Grafana est perdue au redémarrage : modifier le fichier, puis redéployer |
| Alertes | **Alerting → Alert rules**, dossier Coach-Kine (`monitoring/grafana/provisioning/alerting/`) : API indisponible, latence élevée, erreurs serveur, modèle non chargé. Visibles dans Grafana, aucune notification envoyée |
| Prometheus | `http://localhost:9090` par le même tunnel : **Status → Targets**, cible `coach-kine-api` à l'état UP |
| Mot de passe oublié | `docker compose -f infra/docker-compose.prod.yml --env-file .env exec grafana grafana cli admin reset-admin-password <nouveau>` (la variable n'est lue qu'à la première création du volume `grafana_data`) |
| Vérifier | `sudo infra/vm/check.sh`, section « Surveillance » : Prometheus lit l'API, `/metrics` refusé de l'extérieur |
| En local | `docker compose --profile monitoring up -d --build --wait` : mêmes fichiers, Grafana sur `http://localhost:3001` |

### Mise en ligne (M1.16)

Une fois, après la fusion de M4.14 (commande `app.create_user`) et son déploiement par le job `deploy`. Sur la VM,
depuis `/opt/coach-kine` ; `dc` abrège la commande Compose de l'utilisateur `deploy`, propriétaire du `.env` :

```bash
alias dc='sudo -u deploy docker compose -f infra/docker-compose.prod.yml --env-file .env'
```

1. **CORS** : `ALLOWED_ORIGINS=https://coach-kine.vercel.app` dans le `.env` (`sudo nano .env`), puis
   `dc up -d --wait --force-recreate backend`. Depuis le poste, encore en `DEMO_MODE=1` (le script se connecte avec
   les comptes de démo) : `cd frontend && SMOKE_ORIGIN=https://coach-kine.vercel.app node scripts/smoke-api.mjs https://coach-kine.francecentral.cloudapp.azure.com`.
2. **Sauvegarde** : `sudo infra/vm/backup.sh`, puis `infra/vm/pull-backup.sh` depuis le poste de M1.
3. **Base et vidéos de test vidées, mode démo coupé** : `DEMO_MODE=0` dans le `.env`, puis :

   ```bash
   dc stop backend postgres && dc rm -f backend postgres
   sudo docker volume rm coach-kine_pgdata coach-kine_videos     # comptes @demo.local et vidéos de test
   dc up -d --wait                                                # tables recréées vides par l'API
   ```

   Caddy et son certificat ne sont pas touchés. PostgreSQL relit `POSTGRES_PASSWORD` à la création du volume. En cas
   de problème, `infra/vm/restore.sh` remet la sauvegarde de l'étape 2 (voir « Sauvegardes »).
4. **Comptes** (M4.14) : admin et kinés avec `dc exec backend python -m app.create_user <e-mail> --role kine --name "Prénom Nom"`
   (mot de passe demandé deux fois, sans affichage). Les e-mails ne servent que d'identifiants : aucun message n'est
   envoyé. Chaque kiné ajoute ensuite ses patients dans l'application et leur prescrit un programme ;
   `dc exec backend python -m app.create_user <e-mail du patient>` leur donne un mot de passe, transmis hors de
   l'application ([backend/README.md](../backend/README.md)). **En attendant M5.15**, l'espace kiné ne sait pas
   ajouter un patient : créer le patient avec `… app.create_user <e-mail> --role patient --name "…"`, puis le
   rattacher au kiné depuis `https://<API_DOMAIN>/docs` (`POST /auth/login` avec le compte du kiné, **Authorize**
   avec le jeton reçu, puis `POST /kine/patients` → 201).
5. **Contrôle** : `sudo infra/vm/check.sh` → aucun `ÉCHEC`, plus d'`ATTENTION` sur CORS ni `DEMO_MODE`, comptes admin
   et kiné présents, aucun compte `@demo.local`.
6. **Vercel** : `NEXT_PUBLIC_MOCK=0` en Production, Redeploy sans cache, puis les vérifications en ligne de M5.12
   ([frontend/docs/deploiement-vercel.md](../frontend/docs/deploiement-vercel.md)) avec les comptes de l'étape 4.

**Retour arrière** : Vercel → Deployments → déploiement précédent → « Promote to Production » (mode démo, instantané) ;
la VM garde ses comptes.

**Fait le 2026-12-14** (journal de M1). À savoir pour la suite :

- **Une seule adresse pour le site : `https://coach-kine.vercel.app`.** Le bouton **Visit** de Vercel ouvre souvent
  l'adresse propre au déploiement (`coach-kine-<hash>-…vercel.app`) : l'API la refuse (CORS), et le site affiche
  « Le serveur ne répond pas ». Ces adresses changent à chaque déploiement : elles ne vont pas dans `ALLOWED_ORIGINS`.
- **Arrêt automatique à 23:00 UTC** : il coupe l'API au milieu d'une opération. Commencer avant 21:00 UTC, ou repousser
  l'arrêt (VM → Arrêt automatique). Après un arrêt, tout repart au démarrage de la VM (comptes, base, `.env`).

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
| DagsHub Free | Dépôt privé : 2 personnes au plus (propriétaire compris), 100 expériences suivies, usage non commercial. Dépôt public : collaborateurs et expériences sans limite | Dépôt passé en public le 2026-12-01 pour que M2 et M3 publient tous les deux ; le registre est lisible par tous |

**Taille des vidéos :** 50 Mo par vidéo (contrat **C1**, confirmé par M1.15 ; C4 aligné). La limite ne vient plus
de Supabase Free mais du disque de 30 Go de la VM, partagé par la base, les images Docker et les vidéos, et du temps
d'envoi depuis un téléphone. Le frontend la contrôle avant l'envoi, l'API répond `VIDEO_TOO_LARGE` au-delà, et Caddy
coupe à 100 Mo.

## Calendrier

| Quand | Qui | Quoi |
|---|---|---|
| Sprints 0–2 | Tous | Développement en local (`docker compose up`, stubs) |
| Sprint 1 | M1 | Test de faisabilité de la VM (HTTPS, `/health`, upload) ; résultat présenté à J10 |
| Sprint 2 | M1 | VM prête : Docker, Caddy, `infra/docker-compose.prod.yml`, sauvegardes ; comptes Vercel et DagsHub ; job de déploiement GitHub Actions |
| Sprint 2 | M4 | Stockage des vidéos sur le volume de la VM (`STORAGE_BACKEND=local`) ; tables créées sur le PostgreSQL de la VM |
| Sprint 2 | M2, M3 | `MLFLOW_TRACKING_URI` vers DagsHub ; modèles v1 publiés |
| J17–J18 | M1, M5 | Premier déploiement (`AI_MODE=stub`), Vercel branché sur l'adresse HTTPS de la VM |
| Sprint 3 | M1, M4, M3 | `AI_MODE=local` en ligne (fait le 2026-12-20, M1.19) ; modèles chargés depuis DagsHub (alias `production`) ; temps d'analyse mesuré sur la VM |
| Sprint 4 | M1 | Démarrer la VM et vérifier le crédit avant chaque démo ; sauvegarde ; plan B local prêt ; TP intégrateur : surveillance, test de charge, modèles et SonarQube dans la CI (`docs/sprints/plan-tp-integrateur.md`) |

## Plans de secours

1. **`docker compose up` en local** : toujours prêt, c'est le plan B du jour de la démonstration.
2. **Recréer la VM** à partir du dossier `infra/` et de la dernière sauvegarde, si la VM est perdue.
3. **Ancien plan (décision 0006)** : Space Hugging Face existant et Supabase, si le crédit Azure est épuisé.
   Ne pas supprimer le Space existant tant que la VM n'a pas fait ses preuves.

## Fichiers

```
infra/
├── backend.Dockerfile        Python 3.11 + backend + contracts + bloc IA (AI_MODE=stub ou local : MediaPipe, OpenCV, MLflow, modèle de pose) + catalogues C5, port 8000 derrière Caddy (M1.8, M4.13)
├── backend-requirements.lock dépendances de l'image (backend et IA, résolues ensemble), versions et empreintes verrouillées ; à régénérer quand backend/requirements.txt ou ai/requirements.txt change (commande en tête du fichier)
├── frontend.Dockerfile       à venir : build Next.js standalone, pour la démo complète en local (Vercel construit lui-même)
├── docker-compose.prod.yml   VM Azure : caddy, backend, postgres, prometheus, grafana ; volumes pgdata, videos, caddy_data, caddy_config, prometheus_data, grafana_data (M1.8, M1.32)
├── Caddyfile                 HTTPS automatique pour API_DOMAIN, corps de requête limité à 100 Mo (50 Mo contrôlés par le backend), /metrics refusé (404), renvoi vers backend:8000 (M1.8, M1.32)
├── monitoring/               surveillance (décision 0016) : prometheus.yml ; grafana/ : source de données, tableau de bord et alertes chargés au démarrage (M1.32, M1.33)
├── ci/check_models.py        modèles @production : chargés comme dans l'API et f1_macro au-dessus du plancher ; job model de la CI et fin du job deploy (M1.35)
├── tests/                    tests des scripts de infra/ (check_models.py, check_results.py) : pytest infra/tests, lancés par le job ai de la CI, avec la couverture
├── loadtest/                 test de charge JMeter de l'API (jamais contre la VM) : plan coach-kine.jmx, seuils check_results.py, mode d'emploi (README.md) ; job performance de la CI (M1.34)
└── vm/                       préparation et exploitation de la VM (M1.11) :
    ├── setup.sh              réglages du système (sudo, sans effet si déjà faits) : Docker au démarrage, unattended-upgrades, minuteur de sauvegarde
    ├── install-runner.sh     exécuteur GitHub du déploiement continu (M1.14, décision 0013) : utilisateur deploy, version et empreinte fixées, service systemd
    ├── check.sh              liste de contrôle « VM prête » (sudo) : système, .env (sans afficher les secrets), services, HTTPS, sauvegardes
    ├── backup.sh             sauvegarde de la base (pg_dump vérifié, 7 gardées), lancée chaque jour par le minuteur
    ├── coach-kine-backup.*   service et minuteur systemd de la sauvegarde (22:45 UTC, rattrapée au démarrage)
    ├── pull-backup.sh        sur le poste de M1 : copie la base et les vidéos hors de la VM
    └── restore.sh            restauration d'une sauvegarde (base et vidéos), avec confirmation

.dockerignore (racine)        contexte des images : ni .git, ni node_modules, ni données, ni .env
```

n8n est **en réserve** (décision [0007](../docs/decisions/0007-n8n-en-reserve.md)) : il n'est pas déployé.
