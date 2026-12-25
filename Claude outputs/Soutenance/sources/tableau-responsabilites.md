# 1. Répartition des responsabilités (vue d'ensemble)

| Membre | Rôle principal | Fonctionnalités dont il répond | Dossiers et fichiers propres | Contrats | Technologies | Livrable principal |
|---|---|---|---|---|---|---|
| **M1 — Aymane** | Chef de projet et plateforme de livraison | Pilotage (règles, contrats figés, journaux, décisions, revues) ; démarrage en une commande ; déploiement continu ; exploitation de la VM ; sauvegardes ; comptes Vercel et DagsHub | `docs/`, `.github/CODEOWNERS`, modèle de PR, jobs CI `deploy` et `journal`, `docker-compose.yml`, `infra/docker-compose.prod.yml`, `Caddyfile`, `backend.Dockerfile`, `infra/*.lock`, `infra/vm/`, `n8n/` | C1, C6 (en réserve) | Docker Compose, Caddy, GitHub Actions, exécuteur auto-hébergé, Azure VM Spot, Vercel, DagsHub | Plateforme en ligne et pilotage |
| **M2 — Adil-Bouhoum** | IA du squat et extraction de pose | Pose MediaPipe, variables, comptage, règles et Random Forest du squat, vidéo annotée, suivi MLflow | `ai/core/pose.py`, `ai/exercises/squat.py`, `ai/overlay.py`, `ai/training/squat/`, `data/catalogs/squat.csv`, `data/ground_truth/squat.csv` ; avec M3 : `toolkit.py`, `real_videos.py`, `gate.py` | C5 (squat), C8 | MediaPipe, NumPy, pandas, scikit-learn, MLflow, OpenCV | Modèle du squat publié |
| **M3 — AchrafAbderrazik** | IA du bras et module d'analyse | `analyze()` (contrôles, modèles, repli), stub de l'IA, module et modèle du bras | `ai/core/analyze.py`, `ai/stub.py`, `ai/exercises/arm_abduction.py`, `ai/training/arm_abduction/`, `data/catalogs/arm_abduction.csv` | C4, C5 (bras), C8 | Pydantic, scikit-learn, MLflow, MediaPipe | `analyze()` de bout en bout |
| **M4 — younesmach04v2** | Backend et base de données | Authentification et rôles, droits d'accès, envoi et stockage des vidéos, analyse en tâche de fond, commentaires, programmes, statistiques admin | `backend/` | C2, C3 | FastAPI, SQLAlchemy, PostgreSQL, PyJWT, bcrypt | API sécurisée |
| **M5 — Othmanno** | Frontend et test utilisateur | Trois espaces (patient, kiné, admin), client de l'API typé, mode démo, refonte, déploiement Vercel | `frontend/`, `contracts/coach_contracts/seed.py`, `contracts/examples/seed.json` | C7 | Next.js, React, TypeScript, Tailwind, Vitest, Vercel | Interface en ligne |
| **M6 — Ilias** | Qualité, validation et surveillance | Jobs `lint`, `sonarqube`, `model`, `performance` ; Prometheus, Grafana et alertes ; expériences de validation de la chaîne | Jobs concernés de `ci.yml`, `sonar-project.properties`, `infra/ci/`, `infra/loadtest/`, `infra/monitoring/`, `infra/tests/` | — | Ruff, pytest-cov, SonarQube, JMeter, Prometheus, Grafana | Chaîne qualité bloquante, surveillance |

> M6 reprend la responsabilité de composants construits avant son attribution : le dépôt ne contient aucune contribution de M6 au 21 décembre 2026.

# 2. Frontière M1 / M6 (aucun chevauchement)

| Sujet | M1 | M6 |
|---|---|---|
| `.github/workflows/ci.yml` | Propriétaire du fichier et relecteur ; possède `deploy` et `journal` | Modifie ses jobs (`lint`, `model`, `performance`, `sonarqube`) par PR relue par M1 |
| `infra/docker-compose.prod.yml` | Propriétaire, déploie | Écrit le contenu des services Prometheus et Grafana |
| `/metrics` | Caddy le masque ; M4 l'expose | Tableau de bord et alertes |
| Secrets et comptes | Seul administrateur | Utilise `SONAR_TOKEN` et la variable `MLFLOW_TRACKING_URI`, sans les administrer |
| Documentation | Propriétaire de `docs/` | Son journal `docs/journal/M6.md` et la documentation de son périmètre, par PR |
| Tâches `M1.xx` ouvertes | M1.9, M1.21, M1.22 | M1.20, M1.36, M1.39 |

# 3. Contrats : propriétaires et consommateurs

| Contrat | Propriétaire | Consommateurs |
|---|---|---|
| C1 Conventions générales | M1 | tous |
| C2 API REST | M4 (avec M5) | M5, M1 |
| C3 Base de données | M4 | M1 |
| C4 Entrée et sortie de l'IA | M3 (avec M2) | M2, M4, M5 |
| C5 Codes d'erreur et messages | M2 (squat), M3 (bras) | M4 |
| C6 Webhook n8n (en réserve) | M1 (avec M4) | M4 |
| C7 Données de démonstration | M5 | M4, M1 |
| C8 Boîte à outils de l'IA | M2 et M3 | M2, M3 |

# 4. Qui livre quoi à qui

| Fournisseur | Livre | À qui |
|---|---|---|
| M2 | `pose.extract()` ; `overlay.render()` ; module du squat ; modèle du squat | M3 (`analyze()`) ; M4 (via `analyze()`) |
| M3 | `analyze()` ; format C4 ; stub ; module et modèle du bras | M4, M5 |
| M4 | API conforme à C2 et C3 ; `/metrics` ; image Docker du backend | M5, M1, M6 |
| M5 | Interface ; exemples de contrats en mode démo ; couverture du frontend | Utilisateurs ; M6 (couverture) |
| M1 | VM, Compose, déploiement, comptes DagsHub et Vercel, secrets | Tous |
| M6 | Verdict qualité (CI), verdict modèles, performance, surveillance | M1 (`deploy`), M2, M3, M4, M5 |

# 5. Tâches ouvertes au 21 décembre 2026

| Membre | Tâches ouvertes | Remarque |
|---|---|---|
| M1 | M1.9 (démo interne), M1.21 (faire accepter la décision 0013, lever les réserves), M1.22 (revue du Sprint 3, `sprint-4.md`) | |
| M2 | M2.16 (`LIFTED_HEELS`, seuil « debout ») | Republication du modèle avec seuil : annoncée, non confirmée |
| M3 | Aucune tâche numérotée ouverte relevée | Version 2 du bras en `challenger` ; porte du bras encore branchée sur les imports du squat |
| M4 | M4.15 (modèles chargés au démarrage), M4.16 (vidéo annotée servie), M4.17 (gestion des comptes) | |
| M5 | M5.13 (comptes admin), M5.14 (vidéo annotée), M5.15 (ajout de patient) | Test utilisateur non documenté |
| M6 | M1.20 (mesure sur la VM), M1.36 (`ruff format`), M1.39 (expériences de la partie 11) | M1.36 : branche locale non fusionnée ; M1.39 : 5 expériences de la CI sur 6 déjà jouées par M1 le 21 décembre, restent la mise en forme et Grafana |

# 6. Proposition de mise à jour de `CODEOWNERS` pour M6 (non appliquée)

> Modification du dépôt **non faite** : elle demande l'identifiant GitHub d'Ilias et une PR relue. `CODEOWNERS` désigne le propriétaire d'un fichier, pas d'un job : `ci.yml` reste sous M1.

```
# Qualité, validation et surveillance : M6 (identifiant GitHub à renseigner)
/sonar-project.properties           @<ilias>
/infra/ci/                          @<ilias>
/infra/loadtest/                    @<ilias>
/infra/monitoring/                  @<ilias>
/infra/tests/                       @<ilias>
/docs/journal/M6.md                 @<ilias>
```

Mises à jour de documentation associées : `docs/CONTEXT.md` (tableau des rôles : ajouter M6, et corriger « 5 rôles »), `README.md` (structure), `docs/journal/README.md` (« M1.md … M6.md »), création de `docs/journal/M6.md`.
