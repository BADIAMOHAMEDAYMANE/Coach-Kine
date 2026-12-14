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
| [x] | M1.16 | Premier déploiement en `AI_MODE=stub` à J17–J18 ; Vercel branché sur l'adresse HTTPS de la VM | M1.14, M4.13, M4.14, M5.12 | M4 (S3) |
| [x] | M1.18 | Serveur MLflow du Compose en 3.18, même version que le client (`log_model` refusé par le serveur 2.16.2) | M1.6 | M2.12, M3.11 |

## M2 — IA squat & pose

Livrable : **modèle du squat v1 publié sur DagsHub**

| Fait | # | Tâche | Dépend de | Débloque |
|---|---|---|---|---|
| [x] | M2.11 | Random Forest du squat : entraînement avec découpage par participant, conventions MLflow (C8), baseline par règles comme référence | M2.8 | M2.12 |
| [x] | M2.12 | MLflow sur DagsHub (`MLFLOW_TRACKING_URI`) ; publier le modèle v1 dans le registre | M2.11, M1.12 | M2.13, M3 (S3) |
| [x] | M2.13 | Brancher le modèle dans le module du squat (`model`) ; tests sur REHAB26 | M2.12 | — |
| [x] | M2.14 | Vidéo annotée : `overlay.render()` dessine le squelette et l'erreur de chaque répétition (PR #57 ; ajoutée au plan à la clôture) | M2.13 | M3, M4 (S3) |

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
| [x] | M4.14 | Commande de création de comptes (`python -m app.create_user`) : compte avec mot de passe saisi sans affichage, ou mot de passe d'un compte existant ; nécessaire pour `DEMO_MODE=0` en ligne (ajoutée le 2026-12-13) | M4.13 | M1.16 |

## M5 — Frontend Next.js

Livrable : **espaces patient et kiné branchés sur l'API réelle, déployés sur Vercel**

| Fait | # | Tâche | Dépend de | Débloque |
|---|---|---|---|---|
| [x] | M5.9 | Espace kiné : liste des patients, leurs vidéos et leurs résultats | M5.8, M4.5, M4.10 | M5.10 |
| [x] | M5.10 | Espace kiné : commentaires et programme du patient | M5.9, M4.11 | — |
| [x] | M5.11 | Bascule du mode mock vers l'API réelle (le mock reste pour les tests) ; `npm run typecheck` au vert | M5.8, M4.9, M4.10 | M5.12 |
| [x] | M5.12 | Déploiement sur Vercel, branché sur l'adresse HTTPS de la VM | M5.11, M1.12 | M1.16 |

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
| M4.13, M4.14, M5.12 (M4, M5) | → | M1.16 Premier déploiement (M1) |

## Critère de fin

- Chaque livrable est fusionné sur `main`, CI au vert, et montré à la démo interne de J18.
- Modèles v1 du squat et du bras publiés dans le registre DagsHub.
- Premier déploiement en ligne fonctionnel en `AI_MODE=stub`.
- SonarQube Cloud : aucune alerte ouverte non traitée sur `main` (corrigée, ou acceptée avec un commentaire).

## Revue de fin de sprint

_Préparée par M1 le 2026-12-13, à partir des PR fusionnées, du code et des journaux. À terminer après la démo de J18
(M1.16 faite le 2026-12-14) : les lignes ⏳ sont à mettre à jour._

**Objectif atteint pour l'essentiel :** chaque bloc a terminé ses fonctionnalités sur les stubs ; les deux modèles v1
sont dans le registre DagsHub ; l'API de M4.13 tourne sur la VM, mise à jour automatiquement à chaque fusion sur
`main`. Mise en ligne complète le 2026-12-14 (M1.16) : `https://coach-kine.vercel.app` sur l'API de la VM, sans
comptes de démo ; la commande de création des comptes en ligne (M4.14) a été faite par M1, M4 n'étant pas disponible.

| Bloc | Livré |
|---|---|
| M1 | VM prête (M1.11) : sauvegarde quotidienne de la base relue avant d'être gardée, copie sur le poste de M1, restauration essayée, liste de contrôle `check.sh` ; **déploiement continu** (M1.14) par un exécuteur GitHub sur la VM, sans port à ouvrir (décision 0013) : deux déploiements réussis le 2026-12-13 (#87, #88) ; comptes Vercel et DagsHub (M1.12) ; quota Azure et port 22 limité (M1.13) ; serveur MLflow 3.18 (M1.18) ; taille des vidéos : 50 Mo confirmés dans C1 et C4 (M1.15) ; décisions 0011 et 0012 acceptées (M1.17) ; **mise en ligne complète** le 2026-12-14 (M1.16) : Vercel sur l'API de la VM, `DEMO_MODE=0`, comptes réels |
| M2 | Random Forest du squat avec découpage par participant (M2.11) ; **`squat-classifier@1`** publié sur DagsHub (M2.12 : F1 macro 0,43, rappel des incorrects 0,86, 37 % de fausses alertes) ; modèle branché dans le module (M2.13) ; vidéo annotée `overlay.render()` (M2.14) |
| M3 | Random Forest du bras (M3.10) ; **`arm-abduction-classifier@1`** publié sur DagsHub (M3.11 : F1 moyen 0,442) ; `analyze()` charge les deux modèles `@production` et remplit `model_version` (M3.12) ; en avance : seuils réglés sur la calibration, temps d'analyse mesuré, évaluation finale du bras sur p2 |
| M4 | Analyse en tâche de fond et ses statuts (M4.9) ; `GET /videos/{id}` avec les messages du catalogue C5 (M4.10) ; programmes et commentaires (M4.11) ; statistiques admin (M4.12) ; vidéos sur le volume de la VM, tables sur son PostgreSQL, `ai/` dans l'image (M4.13) ; commande de création des comptes en ligne (M4.14, faite par M1) |
| M5 | Espace kiné : patients, vidéos et résultats (M5.9), commentaires et programme (M5.10) ; bascule du mock vers l'API réelle (M5.11) ; Vercel sur l'API de la VM depuis le 2026-12-14 (M5.12, vérifications en ligne faites par M1) |

Tests sur `main` (CI du 2026-12-13) : 199 pour le backend, 224 pour le bloc IA (19 de plus ignorés sans REHAB26 ni
modèle MediaPipe), 20 pour les contrats ; frontend (types, lint, tests, build) au vert.

| Critère de fin | Résultat |
|---|---|
| Livrables fusionnés sur `main`, CI au vert | ✅ (M5.12 sous réserve, voir ci-dessous) |
| Montrés à la démo interne de J18 | ⏳ démo à faire (M1.9) |
| Modèles v1 du squat et du bras dans le registre DagsHub | ✅ `squat-classifier@1`, `arm-abduction-classifier@1` (alias `production`) |
| Premier déploiement en ligne en `AI_MODE=stub` | ✅ le 2026-12-14 : `https://coach-kine.vercel.app` branché sur l'API de la VM (`AI_MODE=stub`, `DEMO_MODE=0`) ; parcours kiné, patient et admin vérifiés en ligne |
| SonarQube : aucune alerte ouverte non traitée sur `main` | ⏳ 1 alerte ouverte depuis le 2026-12-04, à identifier et traiter ; les 31 de M1.11 ont été corrigées par la #87 |

**Cochées sous réserve** (à confirmer, puis retirer de ce tableau) :

| Tâche | Pourquoi | Pour lever la réserve |
|---|---|---|
| M1.15, M1.17 | La #88 (PR « contrat ») a été fusionnée sans l'approbation des consommateurs : GitHub n'impose pas `CODEOWNERS` sur ce dépôt | Accord de M2, M3, M4 et M5 sur C1, C4 et les décisions 0011 et 0012, donné après coup |
| M1.14 | Faite autrement que prévu : exécuteur GitHub sur la VM au lieu de SSH | Décision 0013 à accepter en équipe (Sprint 3) |
| M5.12 | Vérifications en ligne faites par M1 à M1.16 (`smoke-api.mjs` 20/20 avec l'origine Vercel, parcours complet), pas encore par M5 | M5 refait les vérifications de `frontend/docs/deploiement-vercel.md` et confirme |

**À améliorer :**
- Six tâches fusionnées (M4.9 à M4.11, M5.9 à M5.11) n'étaient pas cochées au 2026-12-13, et M2.14 manquait au
  plan : cocher la case et ajouter la tâche dans la PR qui la livre (même remarque qu'au Sprint 1).
- La création des comptes en ligne n'avait pas été prévue : l'API ne crée un compte avec mot de passe qu'en mode
  démo. Le blocage est apparu en préparant M1.16 ; M4.14 a été ajoutée le 2026-12-13.
- `CODEOWNERS` n'est pas appliqué sur ce dépôt : pour une PR « contrat », l'auteur ajoute lui-même les relecteurs et
  attend leur accord avant de fusionner (`docs/contrats/README.md`).
- L'adresse IP de M1 change souvent et bloque le port 22 : rien de bloquant pour le déploiement, qui passe par
  l'exécuteur, mais le contrôle et les sauvegardes passent par SSH (deux changements d'adresse pendant M1.16).
- L'espace kiné ne permet pas d'ajouter un patient (`POST /kine/patients` laissé hors périmètre de M5.9) : constaté à
  la mise en ligne, contourné par la page `/docs` de l'API ; M5.15 proposée au Sprint 3.
- L'arrêt automatique de 23:00 UTC a coupé les vérifications en ligne de M1.16 : commencer une opération sur la VM
  avant 21:00 UTC, ou repousser l'arrêt automatique.
