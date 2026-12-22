# Guide d'installation — démarrer le travail

Ce guide liste **toutes les technologies du projet**, ce que **chaque rôle** doit installer, puis les étapes
pour avoir un poste prêt en moins d'une heure. Les commandes sont données pour **Windows (PowerShell)** ;
les équivalents macOS / Linux sont indiqués quand ils diffèrent.

## 1. Technologies du projet

| Technologie | Version | Rôle dans le projet | Installation |
|---|---|---|---|
| **Git** | récente | Gestion du code, dépôt GitHub | Sur le poste |
| **Python** | **3.11** (3.12 possible, **pas 3.13+**) | IA, backend, contrats | Sur le poste |
| **Node.js** | LTS 22 ou 24 | Frontend Next.js | Sur le poste |
| **Docker Desktop** (Docker Compose v2) | récente | PostgreSQL, MLflow, démo complète | Sur le poste |
| **VS Code** | récente | Éditeur recommandé | Sur le poste |
| Pydantic | 2.x | Contrats (formats partagés) | `pip` |
| pytest ; Ruff | récente ; **0.17.5** (même version que la CI) | Tests, qualité du code Python | `pip` |
| MediaPipe, OpenCV | 1.2.x (API Tasks), 4.x ou plus | Estimation de pose, lecture vidéo | `pip` (M2, M3, M4) |
| NumPy, pandas, scikit-learn | récentes | Variables, Random Forest, évaluation | `pip` (M2, M3, M4) |
| MLflow (client) | 3.18 (`infra/ai-requirements.lock`) | Suivi et registre des modèles | `pip` (M2, M3, M4) |
| FastAPI, Uvicorn, SQLAlchemy, psycopg, PyJWT, bcrypt | récentes | API, base de données, authentification | `pip` (M4) |
| Next.js, React, TypeScript, Tailwind CSS | 16, 19, 5, 4 | Interface | `npm install` (M5) |
| json-schema-to-typescript | 15 | Types TypeScript générés depuis les contrats | `npm install` (M5) |
| PostgreSQL | 16 | Base de données | **Docker** (rien à installer) |
| MLflow (serveur) | 3.18 (même version que le client) | Interface web des modèles | **Docker** |
| n8n | 1.x | Automatisations (**en réserve**, decisions/0007) | — |
| GitHub Actions | — | CI en étapes (`.github/workflows/ci.yml`) : 1. Ruff (et journal sur les PR) → 2. contrats → 3. backend, IA et frontend en parallèle ; une étape échouée arrête les suivantes | Rien à installer |

Déploiement en ligne (à partir du Sprint 2, `infra/README.md`, décision 0010) : **VM Azure** (API, base, vidéos),
**Vercel, DagsHub, GitHub Actions**.
Rien à installer : M1 crée les comptes et configure les secrets. M2 et M3 reçoivent seulement un accès DagsHub
(MLflow) au Sprint 2, à mettre dans leur `.env`.

## 2. Ce que chaque rôle installe

| | Git | Python 3.11 | Paquets Python | Node.js | Docker | Jeux de données |
|---|---|---|---|---|---|---|
| **M1** Projet & DevOps | ✅ | ✅ | contrats + Ruff | ✅ | ✅ | — |
| **M2** IA squat & pose | ✅ | ✅ | contrats + `ai/` | — | ✅ (MLflow) | ✅ REHAB26 |
| **M3** IA bras & analyse | ✅ | ✅ | contrats + `ai/` | — | ✅ (MLflow) | ✅ REHAB26 |
| **M4** Backend | ✅ | ✅ | contrats + `ai/` + `backend/` | — | ✅ (PostgreSQL) | — |
| **M5** Frontend Next.js | ✅ | ✅ (tests de contrat) | contrats | ✅ | ✅ (démo complète) | — |

## 3. Installer les outils (une fois par poste)

```powershell
winget install Git.Git
winget install Python.Python.3.11
winget install OpenJS.NodeJS.LTS
winget install Docker.DockerDesktop      # puis redémarrer ; Docker Desktop utilise WSL 2
winget install Microsoft.VisualStudioCode
```

macOS : `brew install git python@3.11 node` et Docker Desktop depuis docker.com.
Linux : paquets de la distribution (Python 3.11 via `deadsnakes` sur Ubuntu si besoin) et Docker Engine.

Configurer Git :

```powershell
git config --global user.name "Prénom Nom"
git config --global user.email "adresse@exemple.com"
git config --global core.autocrlf true     # Windows uniquement : fins de ligne
```

Extensions VS Code recommandées : **Python**, **Pylance**, **Ruff**, **Jupyter** (M2, M3),
**Tailwind CSS IntelliSense** (M5), **Docker**.

## 4. Récupérer le projet

```powershell
git clone https://github.com/Adil-Bouhoum/Coach-Kine.git coach-kine
cd coach-kine
```

## 5. Environnement Python (tous)

Un seul environnement virtuel, à la racine du dépôt, en **Python 3.11** :

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1                 # macOS / Linux : source .venv/bin/activate
python --version                           # doit afficher 3.11.x
pip install -e "./contracts[dev]" ruff==0.17.5
pytest                                     # tests de contrat : tout doit passer
ruff check .
ruff format --check .                      # mise en forme (M1.36) ; « ruff format . » corrige
```

Selon le rôle, ajouter (toujours **depuis le dossier du bloc**, à cause du chemin `-e ../contracts`) :

```powershell
cd ai;      pip install -r requirements.txt; cd ..     # M2, M3, M4
cd backend; pip install -r requirements.txt; cd ..     # M4
```

## 6. Frontend Next.js (M5, et M1 pour la CI)

```powershell
cd frontend
npm install
copy .env.example .env.local               # macOS / Linux : cp .env.example .env.local
npm run dev                                # http://localhost:3000 en mode mock (NEXT_PUBLIC_MOCK=1)
npm run typecheck                          # doit passer sans erreur
```

En mode mock, se connecter avec un compte de `contracts/examples/seed.json`
(ex. `patient1@demo.local` / `demo-patient-2026`).

## 7. Services partagés avec Docker (tous)

```powershell
copy .env.example .env                     # première fois, à la racine du dépôt ; ne jamais versionner .env
# puis remplir JWT_SECRET dans .env (commande indiquée dans le fichier) : sans elle, l'API ne démarre pas
docker compose up -d --build --wait        # rend la main quand la base et l'API sont prêtes
docker compose ps                          # postgres, mlflow et backend en cours d'exécution
```

| Service | Adresse |
|---|---|
| API (même image que la VM, `AI_MODE=stub`) | http://localhost:8000/docs |
| MLflow | http://localhost:5000 |
| PostgreSQL | `localhost:5432` (identifiants dans `.env`) |

Après une modification de `backend/` : relancer la même commande (`--build` reconstruit l'image). M4 peut aussi
lancer l'API sans Docker (`backend/README.md`) en gardant PostgreSQL et MLflow dans le Compose :
`docker compose up -d postgres mlflow`.

Arrêter : `docker compose down` (les données restent dans les volumes Docker).

## 8. Jeux de données (M2, M3)

Les jeux publics restent **hors du dépôt**, dans un dossier `datasets/` à côté de `coach-kine/`
(variable `KINE_DATASETS` du `.env`). Si l'équipe ne les partage pas déjà, les télécharger (Git Bash) :

```bash
mkdir -p ../datasets/rehab26 && cd ../datasets/rehab26
for f in Segmentation.csv Segmentation.txt Error_types.csv joint_names.txt; do
  curl -L -o "$f" "https://zenodo.org/records/23018128/files/$f?download=1"; done
curl -L -o mediapipe.zip "https://zenodo.org/records/23018128/files/jointSequences-mediapipe.zip?download=1"
python -m zipfile -e mediapipe.zip .       # crée mediapipe/ex1, ex6, ex7 (≈ 690 Mo)
```

Modèle de détection du squelette (MediaPipe Pose, variante full, ≈ 9 Mo), utilisé par `ai/core/pose.py` : rangé
dans `../datasets/models/`, ou à l'endroit indiqué par la variable `AI_POSE_MODEL` du `.env` (en ligne : sur la VM).

```bash
mkdir -p ../datasets/models
curl -L -o ../datasets/models/pose_landmarker_full.task \
  "https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_full/float16/latest/pose_landmarker_full.task"
python -m ai.core.pose "chemin/vers/une_video.mp4"   # vérification : nombre d'images, personne détectée
```

UI-PRMD (complément facultatif, politique des données du cahier des charges) :
`https://zenodo.org/records/23104965` (archives « Segmented Movements » et « Incorrect Segmented Movements »).

## 9. Vérification finale

| Vérification | Commande | Résultat attendu |
|---|---|---|
| Python | `python --version` (environnement activé) | 3.11.x |
| Contrats | `pytest` | tous les tests passent |
| Qualité Python | `ruff check .` puis `ruff format --check .` | « All checks passed! », puis « … files already formatted » |
| Node.js (M5) | `node -v` | v22 ou v24 |
| Frontend (M5) | `npm run typecheck` dans `frontend/` | aucune erreur |
| Docker | `docker compose ps` | 3 services en cours d'exécution (postgres, mlflow, backend) |

Quand tout est vert : cocher « Installer l'environnement » dans `docs/sprints/sprint-0.md` et écrire
sa première entrée dans `docs/journal/Mx.md`.

## 10. Problèmes fréquents

| Problème | Solution |
|---|---|
| `pip install mediapipe` échoue | Mauvaise version de Python : recréer `.venv` avec `py -3.11` |
| « l'exécution de scripts est désactivée » à l'activation de `.venv` | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` puis rouvrir PowerShell |
| Docker ne démarre pas | Activer la virtualisation dans le BIOS et WSL 2 (`wsl --install`), redémarrer |
| Port 5432 déjà utilisé | Un PostgreSQL local tourne déjà : l'arrêter (macOS, installeur EDB : `sudo launchctl unload /Library/LaunchDaemons/postgresql-17.plist` ; `load` pour le relancer) |
| Port 5000 déjà utilisé (macOS) | Le récepteur AirPlay l'occupe : Réglages Système → Général → AirDrop et Handoff → désactiver « Récepteur AirPlay » |
| Un essai MLflow finit en « Failed » à l'enregistrement du modèle, ou MLflow ne démarre plus | Le serveur MLflow local est encore en 2.16 (avant M1.18) : `docker compose up -d mlflow` télécharge la 3.18. S'il ne démarre pas, son volume vient de l'ancien serveur : `docker compose down`, `docker volume rm coach-kine_mlflow` (nom donné par `docker volume ls`), puis `docker compose up -d mlflow`. Seuls les essais locaux sont perdus ; jamais `docker compose down -v`, qui efface aussi la base et les vidéos |
| `docker compose` : « JWT_SECRET vide dans .env » | Remplir `JWT_SECRET` dans `.env` (32 caractères au moins, commande indiquée dans `.env.example`) |
| `npm run dev` ne trouve pas les types | Lancer `npm run sync` (recopie les exemples et régénère les types) |
| Un test de contrat échoue après une modification | Un format partagé a changé : voir `docs/contrats/README.md` (pull request « contrat ») |
