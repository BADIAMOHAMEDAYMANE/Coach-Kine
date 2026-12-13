# Sprint 2 (J11–J18) — Fonctionnalités complètes, chacun de son côté

**Objectif :** chacun termine ses fonctionnalités complètes, toujours sur les stubs et les données publiques.
Les dépendances entre membres visent des tâches du Sprint 1, déjà fusionnées : personne n'attend personne.
**Jalon :** tout fonctionne sur stubs ; premier déploiement (`AI_MODE=stub`) à J17–J18, Vercel branché sur l'adresse
HTTPS de la VM Azure (décision 0010).

Chaque tâche a un identifiant : c'est le titre de sa pull request (ex. `M4.9 Analyse en tâche de fond`).
« Dépend de » : tâches à fusionner avant de livrer celle-ci. Plan complet : présentation `Sprint_0_1_Coach_Kine.pptx`.

## Reste du Sprint 1

Tâches du [Sprint 1](sprint-1.md) non terminées : elles gardent leur identifiant et sont à fermer en début de sprint.

| Fait | # | Tâche | Dépend de | Débloque |
|---|---|---|---|---|
| [x] | M1.6 | Docker Compose : PostgreSQL et MLflow démarrent ; .env.example complet | M1.1 | M1.10 |
| [x] | M1.7 | CI : un job de tests par bloc Python (backend, ai), en plus du job frontend | M1.1 | — |
| [ ] | M1.9 | Noter le résultat du test de la VM dans la décision 0010 ; animer la démo interne | M1.8 | — |
| [x] | M1.10 | README : démarrer le projet en une commande | M1.6 | — |
| [x] | M1.17 | Valider les décisions 0011 et 0012 (statut « Acceptée ») et les lignes CODEOWNERS ajoutées par M2.9 et M3.9 | M2.9, M3.9 | — |

## M1 — Projet & DevOps

Livrable : **VM prête, comptes créés, premier déploiement à J18**

| Fait | # | Tâche | Dépend de | Débloque |
|---|---|---|---|---|
| [x] | M1.11 | VM prête : Docker, Caddy, `infra/docker-compose.prod.yml`, sauvegardes | M1.8, M1.13 | M1.14, M4.13 |
| [x] | M1.12 | Comptes Vercel et DagsHub ; accès pour M2 et M3 ; secrets dans GitHub | — | M2.12, M3.11, M5.12 |
| [x] | M1.13 | Ticket de quota Azure (Dasv7, 2 vCPU) ; port 22 limité aux adresses des membres | M1.8 | M1.11 |
| [x] | M1.14 | Job GitHub Actions de déploiement : mise à jour de la VM par SSH, clé de déploiement en lecture seule (fait par un exécuteur GitHub sur la VM, sans SSH : décision 0013) | M1.11 | M1.16 |
| [x] | M1.15 | PR « contrat » : mettre C1 et C4 d'accord sur la taille des vidéos (50 Mo ou pas de limite) | — | — |
| [ ] | M1.16 | Premier déploiement en `AI_MODE=stub` à J17–J18 ; Vercel branché sur l'adresse HTTPS de la VM | M1.14, M4.13, M5.12 | M4 (S3) |
| [x] | M1.18 | Serveur MLflow du Compose en 3.18, même version que le client (`log_model` refusé par le serveur 2.16.2) | M1.6 | M2.12, M3.11 |

## M2 — IA squat & pose

Livrable : **modèle du squat v1 publié sur DagsHub**

| Fait | # | Tâche | Dépend de | Débloque |
|---|---|---|---|---|
| [x] | M2.11 | Random Forest du squat : entraînement avec découpage par participant, conventions MLflow (C8), baseline par règles comme référence | M2.8 | M2.12 |
| [x] | M2.12 | MLflow sur DagsHub (`MLFLOW_TRACKING_URI`) ; publier le modèle v1 dans le registre | M2.11, M1.12 | M2.13, M3 (S3) |
| [x] | M2.13 | Brancher le modèle dans le module du squat (`model`) ; tests sur REHAB26 | M2.12 | — |

## M3 — IA bras & analyse

Livrable : **modèle du bras v1 publié sur DagsHub, branché dans analyze()**

| Fait | # | Tâche | Dépend de | Débloque |
|---|---|---|---|---|
| [x] | M3.10 | Random Forest du bras : entraînement avec découpage par participant, conventions MLflow (C8), objectif F1 > 0,80 | M3.8 | M3.11 |
| [x] | M3.11 | MLflow sur DagsHub ; publier le modèle v1 dans le registre | M3.10, M1.12 | M3.12 |
| [x] | M3.12 | Brancher le modèle dans le module du bras via `analyze()` (registre d'exercices, décision 0008) ; tests | M3.11 | — |

## M4 — Backend

Livrable : **API complète sur stubs, stockage et base sur la VM**

| Fait | # | Tâche | Dépend de | Débloque |
|---|---|---|---|---|
| [x] | M4.9 | Analyse en tâche de fond (`AI_MODE=stub`) : statuts `pending`, `processing`, `done`, `failed` | M4.6 | M4.10, M5.11 |
| [x] | M4.10 | `GET /videos/{id}` avec les messages du catalogue C5 | M4.9 | M5.9, M5.11 |
| [x] | M4.11 | Programmes du patient et commentaires du kiné (tables `programs` et `comments`) | M4.5 | M5.10 |
| [x] | M4.12 | Statistiques admin (table `usage_events`) | M4.8 | — |
| [x] | M4.13 | Stockage des vidéos sur le volume de la VM (`STORAGE_BACKEND=local`) ; tables créées sur le PostgreSQL de la VM ; `ai/` ajouté à l'image du backend | M4.8, M1.11 | M1.16 |

## M5 — Frontend Next.js

Livrable : **espaces patient et kiné branchés sur l'API réelle, déployés sur Vercel**

| Fait | # | Tâche | Dépend de | Débloque |
|---|---|---|---|---|
| [x] | M5.9 | Espace kiné : liste des patients, leurs vidéos et leurs résultats | M5.8, M4.5, M4.10 | M5.10 |
| [x] | M5.10 | Espace kiné : commentaires et programme du patient | M5.9, M4.11 | — |
| [x] | M5.11 | Bascule du mode mock vers l'API réelle (le mock reste pour les tests) ; `npm run typecheck` au vert | M5.8, M4.9, M4.10 | M5.12 |
| [ ] | M5.12 | Déploiement sur Vercel, branché sur l'adresse HTTPS de la VM | M5.11, M1.12 | M1.16 |

## Dépendances entre membres

| À terminer d'abord | → | Tâche qui en dépend |
|---|---|---|
| M1.12 Comptes Vercel et DagsHub (M1) | → | M2.12 Modèle squat v1 (M2) |
| M1.12 Comptes Vercel et DagsHub (M1) | → | M3.11 Modèle bras v1 (M3) |
| M1.12 Comptes Vercel et DagsHub (M1) | → | M5.12 Déploiement Vercel (M5) |
| M1.11 VM prête (M1) | → | M4.13 Stockage et base sur la VM (M4) |
| M4.10 `GET /videos/{id}` (M4) | → | M5.9 Espace kiné (M5) |
| M4.11 Programmes et commentaires (M4) | → | M5.10 Commentaires et programme (M5) |
| M4.9, M4.10 Analyse et détail (M4) | → | M5.11 Bascule sur l'API réelle (M5) |
| M4.13, M5.12 (M4, M5) | → | M1.16 Premier déploiement (M1) |

## Critère de fin

- Chaque livrable est fusionné sur `main`, CI au vert, et montré à la démo interne de J18.
- Modèles v1 du squat et du bras publiés dans le registre DagsHub.
- Premier déploiement en ligne fonctionnel en `AI_MODE=stub`.
- SonarQube Cloud : aucune alerte ouverte non traitée sur `main` (corrigée, ou acceptée avec un commentaire).

## Revue de fin de sprint

_À compléter à J18._
