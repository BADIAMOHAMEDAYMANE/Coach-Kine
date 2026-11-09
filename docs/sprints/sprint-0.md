# Sprint 0 (J1–J2) — Écrire et figer les contrats (travail collectif)

**Objectif :** à la fin de J2, chaque membre peut travailler seul jusqu'à J18.
**Point de départ :** les versions de travail présentes dans `contracts/` et `docs/contrats/`.
**Pour tous :** relire les 7 contrats actifs (C6 en réserve), installer son poste selon `docs/INSTALLATION.md`, écrire sa première entrée dans `docs/journal/Mx.md`.

Chaque tâche a un identifiant : c'est le titre de sa pull request (ex. `M4.6 Upload des vidéos`).
« Dépend de » : tâches à fusionner avant de livrer celle-ci. Plan complet : présentation `Sprint_0_1_Coach_Kine.pptx`.

## M1 — Projet & DevOps

Livrable : **Dépôt prêt, CI de base, C1 figé**

| Fait | # | Tâche | Dépend de | Débloque |
|---|---|---|---|---|
| [x] | M1.1 | Créer le dépôt GitHub : pousser le squelette, protéger main, remplir CODEOWNERS | — | M1.4, M1.6, M1.7, M2.1, M5.3 |
| [x] | M1.2 | Tableau GitHub Projects : un ticket par tâche de ce plan | — | — |
| [x] | M1.3 | Animer la réunion des contrats (J1) ; figer C1 : conventions, vidéos ≤ 60 s et ≤ 50 Mo | — | — |
| [x] | M1.4 | Vérifier les postes : Python 3.11, Node 22, pytest et typecheck au vert | M1.1 | — |
| [x] | M1.5 | Présenter l'organisation du déploiement (infra/README.md) | — | — |

## M2 — IA squat & pose

Livrable : **Catalogue squat (codes), toolkit.py figé**

| Fait | # | Tâche | Dépend de | Débloque |
|---|---|---|---|---|
| [x] | M2.1 | Avec M3 : ai/core/toolkit.py (load_rehab26, clean, normalize, joint_angle, participant_split) et ses tests | M1.1 | M2.6, M3.7 |
| [x] | M2.2 | Avec M3 : figer le format des points clés et les conventions MLflow (C8) | — | M2.5, M3.5 |
| [x] | M2.3 | Codes d'erreur du squat dans data/catalogs/squat.csv (C5) | — | — |
| [x] | M2.4 | Valider avec M3 le format du résultat AnalysisResult (C4) | M3.1 | — |

## M3 — IA bras & analyse

Livrable : **ai/stub.py, catalogue bras (codes), toolkit.py figé**

| Fait | # | Tâche | Dépend de | Débloque |
|---|---|---|---|---|
| [x] | M2.1 | Avec M2 : ai/core/toolkit.py (load_rehab26, clean, normalize, joint_angle, participant_split) et ses tests (tâche commune) | M1.1 | M2.6, M3.7 |
| [x] | M2.2 | Avec M2 : figer le format des points clés et les conventions MLflow (C8) (tâche commune) | — | M2.5, M3.5 |
| [x] | M3.1 | Figer AnalysisResult (C4) avec M2, M4 et M5 ; ai/stub.py renvoie l'exemple officiel | — | M2.4, M3.3, M5.4, M5.7 |
| [x] | M3.2 | Codes d'erreur du bras dans data/catalogs/arm_abduction.csv (C5) | — | — |

## M4 — Backend

Livrable : **Modèles SQLAlchemy, routes documentées**

| Fait | # | Tâche | Dépend de | Débloque |
|---|---|---|---|---|
| [ ] | M4.1 | Schéma de la base (C3) : users, patient_links, programs, videos, analyses, comments, usage_events | — | M4.3 |
| [x] | M4.2 | Avec M5 : figer les routes et les schémas de l'API (C2) | — | M5.4 |

## M5 — Frontend Next.js

Livrable : **seed.json, maquettes, projet Next.js**

| Fait | # | Tâche | Dépend de | Débloque |
|---|---|---|---|---|
| [ ] | M4.2 | Avec M4 : figer les routes et les schémas de l'API (C2) (tâche commune) | — | M5.4 |
| [ ] | M5.1 | Maquettes des 3 espaces, version mobile comprise | — | M5.6 |
| [x] | M5.2 | Données de démo seed.json (C7) : 1 admin, 1 kiné, 2 patients, programmes | — | M4.7, M5.5 |
| [ ] | M5.3 | Lancer le squelette Next.js en mode mock (NEXT_PUBLIC_MOCK=1) | M1.1 | — |

## Dépendances entre membres

| À terminer d'abord | → | Tâche qui en dépend |
|---|---|---|
| M1.1 Dépôt + CODEOWNERS (M1) | → | M2.1 Boîte à outils (avec M3) (M2) |
| M3.1 C4 + stub (M3) | → | M2.4 Valider C4 (M2) |
| M1.1 Dépôt + CODEOWNERS (M1) | → | M5.3 Next.js en mock (M5) |

## Critère de fin

- Contrats en **version 1.0** (C6 en réserve), tests de contrat au vert dans la CI.
- Chaque membre a écrit sa première entrée dans `docs/journal/Mx.md`.

## Revue de fin de sprint

_À compléter à J2._
