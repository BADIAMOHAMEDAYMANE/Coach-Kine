# Contexte du projet — à fournir à tout assistant IA

> Copier ce fichier en début de conversation avec un chatbot, avec le contrat concerné
> (`docs/contrats/Cx-*.md`) et les dernières entrées de son journal (`docs/journal/Mx.md`).

## Le projet en bref

**Coach de kinésithérapie à domicile** — projet scolaire (Capstone IA), 30 jours, 5 rôles.
Application web : le patient uploade la vidéo d'un exercice ; une IA de vision par ordinateur
compte les répétitions, classe chacune en correcte / incorrecte avec le type d'erreur, et affiche
un message de correction. Le kinésithérapeute suit ses patients, commente, définit un programme.
L'administrateur ne voit que des statistiques d'usage, **jamais les vidéos ni les résultats**.

Périmètre : 2 exercices (`squat`, `arm_abduction`), vidéos uploadées (pas de temps réel), pas de LLM.

## Architecture

**Monolithe modulaire** (Docker Compose en local ; déploiement en ligne : voir plus bas) :

- `frontend/` — **Next.js (TypeScript, Tailwind)**, 3 espaces (patient, kiné, admin), client de l'API
  (remplace Streamlit, accord du professeur ; types générés depuis les contrats) ;
- `backend/` — FastAPI + PostgreSQL ; lance l'analyse IA **en tâche de fond, dans le même processus** ;
- `ai/` — MediaPipe Pose → angles → comptage → règles puis Random Forest → codes d'erreur ;
- `contracts/` — package Python partagé : **tous les formats échangés** (Pydantic) ;
- MLflow (modèles versionnés). n8n est **en réserve** (decisions/0007) : pas utilisé tant que le professeur ne le demande pas.

## Rôles et propriété des dossiers

| Rôle | Périmètre | Dossiers |
|---|---|---|
| M1 | Chef de projet, DevOps, déploiement | `.github/`, `docker-compose.yml`, `infra/`, `n8n/`, `docs/` |
| M2 | IA squat + extraction de pose | `ai/core/pose.py`, `ai/exercises/squat.py`, `ai/overlay.py`, `ai/training/squat/` |
| M3 | IA bras + module d'analyse | `ai/core/analyze.py`, `ai/stub.py`, `ai/exercises/arm_abduction.py`, `ai/training/arm_abduction/` |
| M4 | Backend | `backend/` |
| M5 | Frontend Next.js, test utilisateur | `frontend/` |

`ai/core/toolkit.py` (boîte à outils commune) appartient à M2 et M3 ensemble.

## Contrats (C6 en réserve, les autres figés à J2, détail dans `docs/contrats/`)

| # | Contrat | Fichier | Propriétaire |
|---|---|---|---|
| C1 | Conventions générales | `contracts/coach_contracts/conventions.py` | M1 |
| C2 | API REST | `contracts/coach_contracts/api.py` | M4 |
| C3 | Base de données | `backend/app/models.py` | M4 |
| C4 | Entrée / sortie de l'IA | `contracts/coach_contracts/analysis.py` | M3 |
| C5 | Codes d'erreur et messages | `contracts/coach_contracts/catalog.py`, `data/catalogs/*.csv` | M2, M3 |
| C6 | Webhook n8n (**en réserve**) | `contracts/coach_contracts/webhook.py` | M1 |
| C7 | Données de démo | `contracts/coach_contracts/seed.py`, `contracts/examples/seed.json` | M5 |
| C8 | Boîte à outils IA | `contracts/coach_contracts/keypoints.py`, `mlflow_conventions.py`, `ai/core/toolkit.py` | M2, M3 |

## Conventions essentielles

- Identifiants UUID ; dates ISO 8601 en UTC ; angles en degrés, durées en secondes.
- Codes d'erreur en MAJUSCULES anglais (`SHALLOW_SQUAT`) ; le texte affiché vient du catalogue C5.
- Points clés : float32 `(images, 33, 4)` ; image sans personne = **NaN, jamais 0**.
- Code en anglais, commentaires et documentation en français. Python 3.11 (MediaPipe ≤ 3.12) ; frontend en TypeScript.
- Qualité : `ruff check .`, `ruff format --check .` (M1.36), `npm run typecheck` et **SonarQube Cloud** (analyse automatique de `main` et des PR, décision 0009).
- **Toute adresse et tout secret viennent de variables d'environnement** (`.env`), jamais du code.
- `AI_MODE=stub|local` choisit le stub ou le vrai modèle ; le stockage des vidéos passe par une interface (`local` ; `supabase` reste possible, ancien plan 0006). Vidéos ≤ 60 s et ≤ 50 Mo.
- Le navigateur envoie les vidéos **directement à l'API**, jamais via une route Next.js.

## Déploiement (décision 0010, qui remplace en partie la 0006 ; détail dans `infra/README.md`)

| Élément | Plateforme | Responsable du contenu |
|---|---|---|
| Next.js | Vercel | M5 |
| FastAPI + IA | VM Azure (Docker Compose, Caddy en HTTPS) | M4, M2, M3 |
| PostgreSQL + vidéos | VM Azure : conteneur PostgreSQL et volume `videos` | M4 |
| MLflow | DagsHub | M2, M3 |
| Déploiement continu | GitHub Actions (mise à jour de la VM par SSH) | M1 |

M1 crée les comptes et les secrets et administre la VM (`https://coach-kine.francecentral.cloudapp.azure.com`).
VM en Spot : Azure peut l'arrêter, la démarrer depuis le portail avant de s'en servir. Tout se développe **en local**
jusqu'à J18 (premier déploiement) ; `docker compose up -d --build --wait` reste le plan B de la démo. Sur la VM,
seuls les volumes Docker (`pgdata`, `videos`) survivent à une mise à jour.

## Planning

Sprint 0 (J1–J2) contrats · Sprint 1 (J3–J10) composants sur stubs · Sprint 2 (J11–J18) fonctionnalités
complètes · Sprint 3 (J19–J24) intégration · Sprint 4 (J25–J30) évaluation, rapport, démo.
**Jusqu'à J18, chacun travaille sur des stubs : personne n'attend personne.**

## Installation

Technologies et guide d'installation par rôle : `docs/INSTALLATION.md` (Python 3.11, Node.js LTS, Docker Desktop, Git).
