# Sprint 1 (J3–J10) — Composants autonomes, sur stubs et données publiques

**Objectif :** chacun construit son composant seul, sur les stubs et les données publiques.
Toutes les dépendances entre membres visent des tâches du Sprint 0, figées à J2 : personne n'attend personne.
**Jalon :** démo interne de J10 ; `pose.py` (M2.10) et `analyze()` (M3.6) fusionnés au plus tard à J10.

Chaque tâche a un identifiant : c'est le titre de sa pull request (ex. `M4.6 Upload des vidéos`).
« Dépend de » : tâches à fusionner avant de livrer celle-ci. Plan complet : présentation `Sprint_0_1_Coach_Kine.pptx`.
Les tâches **SonarQube** (décision 0009), ajoutées le 2026-11-09, sont de petites corrections : chacun corrige
les alertes de ses propres dossiers, à fusionner sous 48 h.

## M1 — Projet & DevOps

Livrable : **CI active, Compose de base, test de la VM Azure présenté à J10**

| Fait | # | Tâche | Dépend de | Débloque |
|---|---|---|---|---|
| [x] | M1.6 | Docker Compose : PostgreSQL et MLflow démarrent ; .env.example complet | M1.1 | M1.10 |
| [x] | M1.7 | CI : un job de tests par bloc Python (backend, ai), en plus du job frontend | M1.1 | — |
| [x] | M1.8 | Test de la VM Azure (plan de infra/README.md) : Caddy en HTTPS → `/health`, PostgreSQL, envoi d'une vidéo de 50 Mo, mémoire (`docker stats`) | — | M1.9, M4 (S2) |
| [x] | M1.9 | Noter le résultat du test dans la décision 0010 (VM Azure, remplace en partie la 0006) ; animer la démo interne de J10 | M1.8 | — |
| [x] | M1.10 | README : démarrer le projet en une commande | M1.6 | — |
| [x] | M1.26 | SonarQube : trier les alertes ; accepter avec un commentaire les 6 justifiées (seed.json ×3, contracts/pyproject.toml, ci.yml ligne 28 ×2) | — | M1.30 |
| [x] | M1.27 | SonarQube : analyser les 2 bibliothèques à risque (Dependency risks) et les 2 avertissements d'analyse | — | M1.30 |
| [x] | M1.28 | SonarQube : ci.yml — Ruff en version fixée avec --only-binary (ligne 17) ; essayer npm ci --ignore-scripts (ligne 44) | — | M1.30 |
| [x] | M1.29 | SonarQube : documentation (décision 0009, modèle de PR, AGENTS.md, CONTEXT.md, sprint 1) | — | — |
| [x] | M1.30 | SonarQube : rendre l'analyse obligatoire avant fusion (protection de main) — **reportée, amélioration future** (voir [sprints/README.md](README.md#améliorations-futures)) | M1.26, M1.27, M1.28, M2.23, M4.23, M5.19 | — |

## M2 — IA squat & pose

Livrable : **pose.py fusionné à J10, comptage testé, vidéos squat**

| Fait | # | Tâche | Dépend de | Débloque |
|---|---|---|---|---|
| [x] | M2.5 | pose.extract(vidéo) : image et world en float32 (images, 33, 4), NaN si personne non détectée | M2.2 | M2.10 |
| [x] | M2.6 | Charger les squats de REHAB26 (exercice 6) avec la boîte à outils | M2.1 | M2.7 |
| [x] | M2.7 | Variables : angles du genou et de la hanche, tronc, écart genoux / chevilles, talons | M2.6 | M2.8 |
| [x] | M2.8 | Comptage : machine à états à deux seuils ; erreur mesurée sur REHAB26 (± 1 répétition) | M2.7 | — |
| [x] | M2.9 | Tourner ~15 vidéos de squat + vérité terrain ; 1 personne en calibration, les autres en test | — | — |
| [x] | M2.10 | Fusionner pose.py au plus tard à J10 | M2.5 | M3 (S3) |
| [x] | M2.23 | SonarQube : remplacer DataFrame.values par .to_numpy() dans le notebook M2.7 (lignes 491 et 494) | — | M1.30 |

## M3 — IA bras & analyse

Livrable : **analyze() fusionné à J10, vidéos bras**

| Fait | # | Tâche | Dépend de | Débloque |
|---|---|---|---|---|
| [x] | M3.3 | analyze() : contrôle de la vidéo (format, ≤ 60 s, ≤ 50 Mo) et codes d'échec du contrat | M3.1 | M3.4 |
| [x] | M3.4 | Registre d'exercices, construction de l'AnalysisResult, NO_PERSON_DETECTED et LOW_VISIBILITY ; tests | M3.3 | M3.6 |
| [x] | M3.5 | Extraction de pose factice au format C8, en attendant pose.py | M2.2 | M3.6 |
| [x] | M3.6 | Fusionner analyze() au plus tard à J10 | M3.4, M3.5 | M4 (S3), M2 (S3) |
| [x] | M3.7 | Variables du bras : angle bras / tronc, coude, épaule, tête, déviation vers l'avant | M2.1 | M3.8 |
| [x] | M3.8 | Comptage : pic de l'angle bras / tronc ; erreur mesurée sur REHAB26 | M3.7 | — |
| [x] | M3.9 | Tourner ~15 vidéos du bras + vérité terrain ; 1 personne en calibration, les autres en test | — | — |

## M4 — Backend

Livrable : **API comptes + upload**

| Fait | # | Tâche | Dépend de | Débloque |
|---|---|---|---|---|
| [x] | M4.3 | Application FastAPI : /health, configuration lue dans l'environnement, base (SQLite en tests, PostgreSQL du Compose) | M4.1 | M4.4, M4.7 |
| [x] | M4.4 | Authentification : POST /auth/login, JWT, mots de passe hachés, contrôle du rôle, GET /me | M4.3 | M4.5, M4.6 |
| [x] | M4.5 | Comptes et liens kiné–patient : POST et GET /kine/patients | M4.4 | — |
| [x] | M4.6 | Upload : POST /videos (format, ≤ 60 s, ≤ 50 Mo), GET /videos filtré par rôle ; stockage local derrière une interface | M4.4 | M4.8, M5 (S3) |
| [x] | M4.7 | CORS (ALLOWED_ORIGINS) ; chargement de seed.json en mode démo | M4.3, M5.2 | — |
| [x] | M4.8 | Accès à la base regroupé dans une couche unique ; tests : un patient ne voit que ses vidéos | M4.6 | — |
| [x] | M4.23 | SonarQube : remplacer l'assert de backend/app/check_connections.py (ligne 45) par un if qui lève une erreur | — | M1.30 |

## M5 — Frontend Next.js

Livrable : **Espace patient sur mock**

| Fait | # | Tâche | Dépend de | Débloque |
|---|---|---|---|---|
| [x] | M5.4 | Client src/lib/api.ts : mode mock sur les exemples des contrats, types générés | M4.2, M3.1 | M5.5, M5.7 |
| [x] | M5.5 | Connexion, session et redirection selon le rôle | M5.4, M5.2 | M5.6 |
| [x] | M5.6 | Espace patient : upload direct vers l'API, consentement, consignes de cadrage | M5.5, M5.1 | M5.8 |
| [x] | M5.7 | Espace patient : liste des vidéos avec statut, détail du résultat par répétition | M5.4, M3.1 | M5.8 |
| [x] | M5.8 | Interface adaptée au mobile ; npm run typecheck au vert | M5.6, M5.7 | — |
| [x] | M5.19 | SonarQube : gérer l'échec des appels à l'API (.catch + message affiché) dans les pages admin, kiné et patient | — | M1.30 |

## Dépendances entre membres

| À terminer d'abord | → | Tâche qui en dépend |
|---|---|---|
| M2.2 Format points clés (avec M3) (M2) | → | M3.5 Pose factice (M3) |
| M2.1 Boîte à outils (avec M3) (M2) | → | M3.7 Variables du bras (M3) |
| M5.2 seed.json (M5) | → | M4.7 CORS + seed (M4) |
| M4.2 API C2 (avec M5) (M4) | → | M5.4 Client API mock (M5) |
| M3.1 C4 + stub (M3) | → | M5.4 Client API mock (M5) |
| M3.1 C4 + stub (M3) | → | M5.7 Liste + résultat (M5) |
| M2.23 Notebook M2.7 (M2) | → | M1.30 Sonar obligatoire (M1) |
| M4.23 assert de check_connections (M4) | → | M1.30 Sonar obligatoire (M1) |
| M5.19 Gestion des échecs d'API (M5) | → | M1.30 Sonar obligatoire (M1) |

## Critère de fin

- Chaque livrable est fusionné sur `main`, CI au vert, et montré à la démo interne de J10.
- M1 note le résultat du test du Space dans `docs/decisions/0006`.
- SonarQube Cloud : aucune alerte ouverte non traitée sur `main` (corrigée, ou acceptée avec un commentaire).

## Revue de fin de sprint

_Rédigée par M1 le 2026-11-18, à partir des PR fusionnées, du code et des journaux._

**Objectif atteint pour l'essentiel :** chaque bloc a livré son composant sur les stubs et les données publiques,
sans attendre les autres. `pose.py` (M2.10, PR #19) et `analyze()` (M3.6, PR #36, fusionnée le 2026-11-15) sont
sur `main`.

| Bloc | Livré |
|---|---|
| M1 | CI : Ruff, contrats, frontend, **tests du backend et du bloc IA** (M1.7, dépendances verrouillées) ; Compose local qui lance PostgreSQL, MLflow et l'API **en une commande** (M1.6, M1.10) ; VM Azure testée (M1.8, décision 0010) ; SonarQube branché (décision 0009), 0 alerte ouverte sur `main` au 2026-11-14 |
| M2 | `pose.extract()` (MediaPipe) ; variables et comptage du squat : **± 1 répétition sur tous les blocs** d'une personne non vue de REHAB26 (165 blocs, erreur moyenne 0,05) ; baseline par règles : F1 macro 0,38 (référence pour le Sprint 2) |
| M3 | `analyze()` de bout en bout (contrôle de la vidéo, registre d'exercices, codes d'échec) ; variables et comptage du bras (pics de l'angle bras / tronc) ; baseline par règles |
| M4 | API : `/health`, connexion JWT, `/me`, liens kiné–patient, envoi des vidéos (≤ 60 s, ≤ 50 Mo), CORS, comptes de démo ; un patient ne voit que ses vidéos (testé) |
| M5 | Client API typé avec mode mock ; connexion et redirection selon le rôle ; espace patient (envoi avec consentement et consignes de cadrage, liste et résultats) ; version mobile, `typecheck` au vert |

Tests sur `main` : 120 pour le backend, 155 pour le bloc IA (15 de plus ignorés sans REHAB26 ni modèle
MediaPipe), plus les tests de contrat ; tous au vert dans la CI.

| Critère de fin | Résultat |
|---|---|
| Livrables fusionnés sur `main`, CI au vert | ✅ |
| Montrés à la démo interne | ⏳ démo pas encore faite (M1.9) |
| Résultat du test de mise en ligne noté | ✅ dans la **décision 0010** (VM Azure) : le Space prévu dans la 0006 a été abandonné |
| SonarQube : aucune alerte ouverte non traitée | ✅ au 2026-11-14 ; PR M1.7 bloquée puis corrigée (4 alertes) le 2026-11-18 |

**Cochées sous réserve** (à confirmer, puis retirer de ce tableau) :

| Tâche | Pourquoi | Pour lever la réserve |
|---|---|---|
| M1.9 | Démo interne pas encore faite | Animer la démo |
| M1.30 | Reportée : GitHub n'applique pas la protection de `main` sur un dépôt privé gratuit | Voir « Améliorations futures » ([README.md](README.md#améliorations-futures)) |
| M2.9, M3.9 | Vidéos libres de droits (Pexels) à la place des vidéos de l'équipe | Décisions 0011 et 0012 à accepter (M1.17, Sprint 2) |

**À améliorer :** 16 tâches fusionnées n'étaient pas cochées au 2026-11-18 : cocher la case dans la PR qui livre la
tâche ; vidéos de l'équipe toujours à tourner ; VM en Spot (quota Azure à 0 en standard) : ticket de quota (M1.13).
