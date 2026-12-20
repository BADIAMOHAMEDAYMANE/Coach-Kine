# Sprint 3 (J19–J24) — Intégration : remplacer les stubs par les vrais composants

**Objectif :** l'application en ligne utilise le vrai modèle (`AI_MODE=local`) et montre la vidéo annotée ; l'espace
admin gère les comptes.
**Jalon :** application intégrée en ligne ; démo interne de J24.

> **Proposition de M1 (2026-12-13)**, construite à partir des journaux, des décisions et de la revue du Sprint 2.
> Tâches et identifiants provisoires : à valider, compléter ou corriger ensemble à la réunion de lancement de J19.

Chaque tâche a un identifiant : c'est le titre de sa pull request (ex. `M4.15 Modèles chargés au démarrage`).
« Dépend de » : tâches à fusionner avant de livrer celle-ci. Cocher la case dans la PR qui livre la tâche.

## Reste du Sprint 2

Tâches du [Sprint 2](sprint-2.md) non terminées : elles gardent leur identifiant et sont à fermer en début de sprint.

| Fait | # | Tâche | Dépend de | Débloque |
|---|---|---|---|---|
| [x] | M4.14 | Commande de création de comptes (`python -m app.create_user`) | M4.13 | M1.16 |
| [x] | M1.16 | Premier déploiement en `AI_MODE=stub` ; Vercel branché sur l'adresse HTTPS de la VM | M1.14, M4.13, M4.14, M5.12 | M1.19 |
| [x] | M5.12 | Déploiement sur Vercel, branché sur l'adresse HTTPS de la VM (vérifications en ligne) | M5.11, M1.12 | M1.16 |
| [ ] | M1.9 | Animer la démo interne de J18 | M1.8 | — |

## M1 — Projet & DevOps

Livrable : **vrai modèle en ligne, mesuré sur la VM**

| Fait | # | Tâche | Dépend de | Débloque |
|---|---|---|---|---|
| [x] | M1.19 | VM en `AI_MODE=local` : modèle MediaPipe sur la VM (`AI_POSE_MODEL`), registre DagsHub (`MLFLOW_TRACKING_URI`) dans le `.env` (fait le 2026-12-20 sans attendre M4.15 : modèles chargés à la première analyse) | M1.16, M4.15 | M1.20 |
| [ ] | M1.20 | Mesurer sur la VM, avec M2 et M3, le temps d'analyse d'une vidéo de 60 s et la mémoire (`docker stats`) ; noter le résultat dans la décision 0010 | M1.19 | — |
| [ ] | M1.21 | Faire accepter la décision 0013 en équipe ; lever les réserves de la revue du Sprint 2 (#88 fusionnée sans approbation) | — | — |
| [ ] | M1.22 | Revue de fin de sprint, `sprint-4.md` et démo interne de J24 | — | — |

## M2 — IA squat & pose

Livrable : **module du squat réglé sur la calibration**

| Fait | # | Tâche | Dépend de | Débloque |
|---|---|---|---|---|
| [x] | M2.15 | Seuil de confiance du squat (`CONFIDENCE_THRESHOLD`) réglé sur la calibration p1 | M3.14 | — |
| [ ] | M2.16 | Reprendre `LIFTED_HEELS` et le seuil « debout » sur la calibration p1 (décision 0012) | — | — |

## M3 — IA bras & analyse

Livrable : **`analyze()` complet : vidéo annotée dans le résultat**

| Fait | # | Tâche | Dépend de | Débloque |
|---|---|---|---|---|
| [x] | M3.13 | `analyze()` appelle `overlay.render()` après le comptage et remplit `annotated_video` (C4) | M2.14 | M4.16 |
| [x] | M3.14 | Décider avec M2 la règle de `classify`, commune aux deux exercices (seuil sur la classe la plus probable ou sur `CORRECT`) | — | M2.15 |
| [x] | M3.15 | Candidats du bras dans MLflow et porte champion / challenger, comme pour le squat (#90) ; seuil rangé avec le modèle (fiche 0015) | M3.13, M3.14 | — |

## M4 — Backend

Livrable : **API sur le vrai modèle, vidéo annotée servie, comptes gérés par l'admin**

| Fait | # | Tâche | Dépend de | Débloque |
|---|---|---|---|---|
| [ ] | M4.15 | `AI_MODE=local` en ligne : modèles chargés au démarrage plutôt qu'à la première analyse | M4.14 | M1.19 |
| [ ] | M4.16 | Vidéo annotée rangée par `VideoStorage` et servie par l'API (`annotated_video_url`) ; `imageio-ffmpeg` dans l'image | M3.13 | M5.14 |
| [ ] | M4.17 | PR « contrat » C2 : `GET` et `PATCH /admin/users` ; paramètres `start` et `end` de `GET /admin/usage` | — | M5.13 |

## M5 — Frontend Next.js

Livrable : **interface complète en ligne**

| Fait | # | Tâche | Dépend de | Débloque |
|---|---|---|---|---|
| [ ] | M5.13 | Espace admin : gestion des comptes (`/admin/users`) | M4.17 | — |
| [ ] | M5.14 | Vidéo annotée lue depuis l'API (lecteur `AnnotatedVideo`) | M4.16 | — |
| [ ] | M5.15 | Espace kiné : ajouter un patient par son e-mail (`POST /kine/patients`, déjà dans C2 et dans l'API) ; manque constaté à M1.16 | — | — |

## Dépendances entre membres

| À terminer d'abord | → | Tâche qui en dépend |
|---|---|---|
| M4.14 Création de comptes (M4) | → | M1.16 Premier déploiement (M1) |
| M4.15 Modèles chargés au démarrage (M4) | → | M1.19 VM en `AI_MODE=local` (M1) |
| M3.14 Règle de `classify` (M3, avec M2) | → | M2.15 Seuil du squat (M2) |
| M2.14 Vidéo annotée (M2, Sprint 2) | → | M3.13 `render()` dans `analyze()` (M3) |
| M3.13 `render()` dans `analyze()` (M3) | → | M4.16 Vidéo annotée servie (M4) |
| M4.16 Vidéo annotée servie (M4) | → | M5.14 Lecture de la vidéo annotée (M5) |
| M4.17 PR « contrat » `/admin/users` (M4) | → | M5.13 Espace admin (M5) |

## À décider au lancement (J19)

- Vidéos de l'équipe : les tourner (avec consentement) ou garder les vidéos libres de droits (décisions 0011 et 0012).
- Décision 0013 (déploiement par l'exécuteur GitHub) : à accepter.
- Mot de passe des patients en ligne : donné par M1 avec `app.create_user` (M4.14) ; une invitation par l'application
  (changement de C2, avec M4 et M5) ou rester ainsi jusqu'à la soutenance.

## Critère de fin

- En ligne, une vidéo envoyée depuis `https://coach-kine.vercel.app` est analysée par le vrai modèle (`model_version`
  rempli) et sa vidéo annotée s'affiche.
- Chaque livrable est fusionné sur `main`, CI au vert, et montré à la démo interne de J24.
- Temps d'analyse et mémoire mesurés sur la VM, notés dans la décision 0010.
- SonarQube Cloud : aucune alerte ouverte non traitée sur `main` (corrigée, ou acceptée avec un commentaire).

## Revue de fin de sprint

_À compléter à J24._
