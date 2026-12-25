# Résumé

Ce rapport présente **Coach-Kine**, une application web d'assistance à la rééducation à domicile réalisée par une équipe de six membres dans le cadre d'un projet Capstone d'intelligence artificielle de 30 jours (2 novembre – 20 décembre 2026 pour l'historique analysé). Le patient envoie la vidéo d'un exercice ; une chaîne de vision par ordinateur (MediaPipe Pose, calcul d'angles, comptage, règles puis Random Forest) compte les répétitions, classe chacune comme correcte ou incorrecte et nomme l'erreur ; le kinésithérapeute suit ses patients, commente et prescrit un programme ; l'administrateur ne voit que des statistiques d'usage, jamais les vidéos ni les résultats.

Le périmètre est volontairement borné : deux exercices (`squat` et `arm_abduction`), des vidéos téléversées (pas de temps réel) et aucun modèle de langage. L'architecture est un **monolithe modulaire** (frontend Next.js, API FastAPI avec PostgreSQL, module d'IA, package de contrats partagés), déployé sur une machine virtuelle Azure, Vercel et DagsHub, avec une chaîne d'intégration et de déploiement continus, un contrôle de qualité (SonarQube), des tests de charge (JMeter) et une surveillance (Prometheus, Grafana).

Le rapport décrit les besoins, l'architecture, la conception, l'implémentation, la répartition des responsabilités entre les six membres, les difficultés rencontrées, les tests et les résultats. Il est honnête sur les limites : l'objectif de F1 de 0,80 par type d'erreur **n'est pas atteint** (F1 macro de 0,43 pour le squat et de 0,44 pour le bras sur des personnes jamais vues), la protection technique de la branche `main` est impossible sur le dépôt privé gratuit utilisé, et plusieurs tâches restent ouvertes.

**Mots-clés :** rééducation à domicile, vision par ordinateur, MediaPipe, FastAPI, Next.js, MLOps, intégration continue, surveillance.

# Abstract

This report presents **Coach-Kine**, a web application that supports home physiotherapy, built by a six-member team during a 30-day AI capstone project. A patient uploads a video of an exercise; a computer-vision pipeline (MediaPipe Pose, joint angles, repetition counting, rules then a Random Forest) counts the repetitions, labels each one as correct or incorrect and names the error. The physiotherapist follows their patients, comments and prescribes a programme; the administrator only sees usage statistics, never videos or results.

The scope is deliberately narrow: two exercises (`squat` and `arm_abduction`), uploaded videos (no real time) and no large language model. The system is a **modular monolith** (Next.js frontend, FastAPI and PostgreSQL backend, AI module, shared contract package) deployed on an Azure virtual machine, Vercel and DagsHub, with continuous integration and delivery, code-quality checks (SonarQube), load tests (JMeter) and monitoring (Prometheus, Grafana).

The report covers requirements, architecture, design, implementation, the split of responsibilities among the six members, difficulties, tests and results. It is candid about limits: the target of an F1 score of 0.80 per error type is **not reached** (macro F1 of 0.43 for the squat and 0.44 for the arm on people never seen in training), the `main` branch cannot be technically protected on the free private repository in use, and several tasks remain open.

**Keywords:** home rehabilitation, computer vision, MediaPipe, FastAPI, Next.js, MLOps, continuous integration, monitoring.

# Remerciements

L'équipe remercie l'encadrant du projet, qui a accepté le remplacement de Streamlit par un frontend Next.js (décision 0005), ainsi que l'établissement qui a encadré ce Capstone.

> **À compléter avant dépôt :** nom de l'encadrant, de l'établissement et de la filière, ainsi que les remerciements personnels éventuels. Le dépôt ne contient pas ces informations ; elles n'ont pas été déduites.

# 1. Introduction générale

La rééducation en kinésithérapie repose sur des exercices que le patient répète seul, à domicile, entre deux séances. Sans retour, une série mal exécutée (squat trop peu profond, bras qui ne monte pas assez) est répétée à l'identique et peut retarder la guérison. Coach-Kine propose un retour automatique : le patient se filme, l'application compte les répétitions, signale celles qui sont incorrectes et affiche un message de correction ; le kinésithérapeute garde la main sur le programme et sur les commentaires.

Le projet est un exercice d'ingénierie complet, du modèle à la mise en ligne. Il a été mené en **30 jours** par six membres, selon un découpage en cinq sprints (contrats, composants autonomes, fonctionnalités complètes, intégration, évaluation et soutenance). Son originalité tient moins à l'algorithme qu'à la discipline d'équipe : des **contrats figés dès J2** (formats d'échange écrits à l'avance), un journal par membre, des fiches de décision, une chaîne de CI/CD bloquante et un usage encadré des assistants d'IA.

**Plan du rapport.** Le chapitre 2 expose le contexte et la problématique, le chapitre 3 les objectifs, le chapitre 4 les besoins. Le chapitre 5 justifie les technologies, le chapitre 6 décrit l'architecture et le chapitre 7 la conception (diagrammes UML). Les chapitres 8 et 9 détaillent les fonctionnalités et l'implémentation. Le chapitre 10 présente la répartition des responsabilités entre les six membres. Les chapitres 11 à 14 traitent les difficultés, les tests, les résultats et les limites, avant la conclusion et les références.

> **Note de méthode.** Tout ce qui figure dans ce rapport a été vérifié dans le code source, les journaux (`docs/journal/`), les fiches de décision (`docs/decisions/`), les plans de sprint ou les contrats du dépôt, à la date du **21 décembre 2026**. Quand une information est absente ou contradictoire, elle est signalée comme *non confirmée dans le dépôt* ; l'annexe A les rassemble.

# 2. Contexte et problématique

## 2.1 Contexte

Coach-Kine est un projet scolaire (Capstone IA) à périmètre fermé. Il s'appuie sur un jeu de données public de gestes de rééducation, **REHAB26**, dont le dépôt utilise le squat (exercice 6, 554 répétitions filmées par trois caméras, soit 1 662 lignes, 5 personnes) et l'abduction du bras (exercice 1, 556 répétitions, 1 668 lignes, 5 personnes). Les points du squelette y sont déjà extraits avec MediaPipe.

Le calendrier est celui du Capstone : Sprint 0 (J1–J2) pour les contrats, Sprint 1 (J3–J10) pour les composants sur simulations, Sprint 2 (J11–J18) pour les fonctionnalités et le premier déploiement, Sprint 3 (J19–J24) pour l'intégration, Sprint 4 (J25–J30) pour l'évaluation, le rapport et la démonstration.

## 2.2 Problématique

Comment fournir à un patient, à domicile et sans matériel spécialisé, un retour fiable sur l'exécution de ses exercices, tout en laissant au kinésithérapeute le suivi clinique, et en construisant une chaîne logicielle qu'une équipe de six personnes peut développer en parallèle sans se bloquer ?

La question comporte trois difficultés :

1. **Une difficulté d'IA** : estimer la qualité d'un geste à partir d'une simple vidéo, avec très peu de personnes dans les données d'entraînement (5 personnes), donc avec un risque de sur-apprentissage sur les individus.
2. **Une difficulté d'ingénierie** : faire travailler six personnes en parallèle sur cinq blocs (IA, backend, frontend, infrastructure, qualité) sans que personne n'attende les autres.
3. **Une difficulté de confiance** : ne pas afficher à un patient un résultat inventé ou trompeur, et ne pas donner à l'administrateur accès à des données de santé.

# 3. Objectifs du projet

## 3.1 Objectifs fonctionnels

- Permettre au patient d'envoyer une vidéo d'exercice (≤ 60 s, ≤ 50 Mo, `.mp4` ou `.mov`) et d'en consulter le résultat : nombre de répétitions, correctes ou non, type d'erreur et message de correction tiré d'un catalogue.
- Permettre au kinésithérapeute de rattacher des patients, de consulter leurs vidéos et résultats, de les commenter et de prescrire un programme (séries, répétitions, fréquence).
- Fournir à l'administrateur des statistiques d'usage agrégées, **sans accès aux vidéos ni aux résultats**.

## 3.2 Objectifs techniques

- Un **monolithe modulaire** livrable en une commande en local (`docker compose up -d --build --wait`) et en ligne.
- Des **contrats figés** partagés entre les blocs (C1 à C8), vérifiés par des tests.
- Une chaîne **CI/CD** qui bloque la mise en ligne d'une version défaillante (tests, qualité, modèles, performance).
- Un suivi des modèles (MLflow sur DagsHub) avec une **porte champion / challenger** avant toute promotion.
- Une **surveillance** de l'API en production (Prometheus, Grafana, alertes).

## 3.3 Objectifs de qualité de l'IA

La fiche de rôle de l'IA visait un **F1 supérieur à 0,80 par type d'erreur**. Cet objectif n'est pas atteint (chapitre 13) ; le rapport l'assume et l'explique.

## 3.4 Hors périmètre

Pas de temps réel, pas de modèle de langage, deux exercices seulement, n8n « en réserve » (décision 0007) : il n'est pas utilisé tant que l'encadrant ne le demande pas.

# 4. Analyse des besoins

## 4.1 Acteurs

| Acteur | Besoin principal |
|---|---|
| Patient | Envoyer une vidéo, comprendre le résultat, suivre son programme |
| Kinésithérapeute | Suivre ses patients, commenter, prescrire |
| Administrateur | Connaître l'usage de la plateforme sans accéder aux données de santé |
| Équipe de développement | Travailler en parallèle, déployer sans risque, comprendre un incident |

## 4.2 Besoins fonctionnels

| # | Besoin | Réalisation (état au 21/12/2026) |
|---|---|---|
| BF1 | Authentification avec trois rôles (patient, kiné, admin) | Réalisé : JWT, bcrypt, rôles relus en base à chaque requête |
| BF2 | Envoi d'une vidéo avec contrôles (extension, taille, durée) | Réalisé |
| BF3 | Analyse automatique, en tâche de fond | Réalisé : statuts `pending → processing → done/failed` |
| BF4 | Résultat par répétition, avec message de correction | Réalisé : codes d'erreur traduits par le catalogue C5 |
| BF5 | Un kiné ne voit que ses patients ; un patient que ses vidéos | Réalisé, vérifié par des tests (404 plutôt que 403) |
| BF6 | Commentaires du kiné sur une vidéo | Réalisé |
| BF7 | Programme prescrit par le kiné | Réalisé |
| BF8 | Statistiques d'usage pour l'admin | Réalisé (table `usage_events`) |
| BF9 | Ajout d'un patient depuis l'interface du kiné | **Non réalisé** côté interface (M5.15) ; la route d'API existe |
| BF10 | Lecture de la vidéo annotée dans l'interface | **Non réalisé** : l'API renvoie `annotated_video_url = null` (M4.16, M5.14) ; rendu coupé sur la VM (`AI_ANNOTATED_VIDEO=0`) |
| BF11 | Gestion des comptes par l'admin | **Non réalisé** (M4.17, M5.13) |

## 4.3 Besoins non fonctionnels

| Catégorie | Exigence | Mise en œuvre |
|---|---|---|
| Sécurité | Droits d'accès stricts ; secrets hors du code | Droits dans les requêtes du repository ; secrets dans `/opt/coach-kine/.env` (droits 600, hors dépôt) ; démarrage refusé si `JWT_SECRET` < 32 caractères |
| Confidentialité | L'admin ne voit jamais de donnée de santé | L'espace admin ne lit que `usage_events` |
| Fiabilité | Une vidéo n'est jamais bloquée ; l'API reste en ligne si l'IA tombe | Analyse en échec explicite ; au démarrage, les analyses restées « en cours » sont déclarées en échec ; repli sur les règles si le modèle est indisponible |
| Performance | Lecture rapide, envoi robuste | Seuils de la CI : erreurs ≤ 1 %, P95 ≤ 500 ms sur les routes de lecture |
| Maintenabilité | Un format = un contrat ; code vérifié | Package `contracts/`, types TypeScript générés, Ruff, tests, SonarQube |
| Portabilité | Même code en local et en ligne | Variables d'environnement uniquement ; Docker Compose |
| Traçabilité | Chaque décision et séance est écrite | 16 fiches de décision, un journal par membre, vérifié par la CI |
| Observabilité | Voir l'état de l'API en production | Prometheus, Grafana, 4 alertes |

> **Limite à ne pas masquer.** Aucun document du dépôt ne traite le RGPD ni l'hébergement de données de santé. Les données actuelles sont des données de démonstration (décision 0006) ; la conformité réglementaire est **non confirmée**.

# 5. Technologies utilisées et justification des choix

| Domaine | Technologie | Rôle dans le projet | Pourquoi ce choix (source) |
|---|---|---|---|
| Vision | **MediaPipe Pose** (PoseLandmarker, API Tasks) | Extraction de 33 points du squelette par image | Déjà utilisé pour les points de REHAB26, un seul modèle léger (~9 Mo) ; **aucune comparaison écrite avec une autre bibliothèque** dans le dépôt |
| Apprentissage | **scikit-learn** (Random Forest, gradient boosting, régression logistique) | Classer chaque répétition | Peu de données (5 personnes) : les modèles classiques suffisent ; d'autres familles plafonnent au même niveau (F1 ≈ 0,45) |
| Suivi des modèles | **MLflow** sur **DagsHub** | Expériences et registre (alias `production`, `challenger`, `previous`) | Compatible avec le client 3.18 (vérifié le 28/11/2026) ; DagsHub public (le plan privé ne tolère que 2 personnes) |
| Backend | **FastAPI**, Pydantic, SQLAlchemy | API REST, validation, accès aux données | Contrats Pydantic partagés avec le frontend ; documentation interactive `/docs` |
| Base de données | **PostgreSQL 16** (SQLite en tests) | 7 tables (contrat C3) | Conteneur sur la VM, volume `pgdata` |
| Authentification | **JWT (HS256)**, **bcrypt** (coût 12) | Sessions sans état, mots de passe hachés | Rôle relu en base à chaque requête : un compte désactivé est bloqué aussitôt |
| Frontend | **Next.js** (React, TypeScript, Tailwind) | Trois espaces (patient, kiné, admin) | Remplace Streamlit avec l'accord de l'encadrant (décision 0005) |
| Contrats | Package **`coach_contracts`** (Pydantic) | Tous les formats échangés | Évite de redéfinir un schéma localement (décision 0002) |
| Conteneurs | **Docker Compose** | Mêmes services en local, en CI et sur la VM | Démarrage en une commande ; plan B de la démonstration |
| Proxy | **Caddy** | HTTPS automatique (Let's Encrypt), refus de `/metrics` depuis Internet | Un navigateur refuse qu'une page HTTPS appelle une API en HTTP |
| Hébergement | **VM Azure Spot** (`Standard_D2as_v7`, 2 vCPU, 8 Go) | API, IA, base, vidéos | Quota « standard » à 0 sur Azure for Students ; 0,0198 $/h contre 0,1070 $/h (décision 0010) |
| Frontend en ligne | **Vercel** (Hobby) | Héberge Next.js | Gratuit, reconstruit à chaque fusion |
| CI/CD | **GitHub Actions** + exécuteur auto-hébergé | Tests, qualité, déploiement | L'exécuteur interroge GitHub : aucun port à ouvrir (décision 0013) |
| Qualité | **Ruff**, **pytest-cov**, **SonarQube Cloud**, **Vitest** | Lint, couverture, Quality Gate | La Quality Gate bloque la mise en ligne |
| Performance | **Apache JMeter** | Test de charge (5 patients, 1 kiné, 60 s) | Seuils vérifiés par `check_results.py` |
| Surveillance | **Prometheus**, **Grafana** | Métriques, tableau de bord, alertes | Décision 0016 ; accès par tunnel SSH |

**Alternatives écartées documentées dans le dépôt :** microservices (décision 0001) ; Hugging Face Spaces et Supabase (plan 0006, remplacé en partie par 0010) ; Streamlit (0005) ; SSH depuis GitHub Actions, Tailscale et Azure Bastion (0013).
**Comparaisons non documentées :** FastAPI contre Flask ou Django, JWT contre sessions serveur, bcrypt contre argon2, tâches de fond FastAPI contre Celery, Caddy contre nginx. Le rapport ne les invente pas.

# 6. Architecture globale du système

![Architecture globale](images/architecture.png)
*Figure 1 — Architecture globale : le frontend sur Vercel, l'API et l'IA sur une VM Azure, les modèles sur DagsHub.*

## 6.1 Un monolithe modulaire

Le choix d'un **monolithe modulaire** (décision 0001) évite les microservices : un seul processus d'API lance l'analyse en tâche de fond. L'IA est un module Python (`ai/`) appelé par le backend ; le contrat C4 permettrait de la déplacer vers un service séparé.

| Bloc | Dossier | Rôle |
|---|---|---|
| Frontend | `frontend/` | Trois espaces, client de l'API typé, mode démo |
| Backend | `backend/` | API FastAPI, authentification, droits, stockage, analyse en tâche de fond |
| IA | `ai/` | Pose, `analyze()`, modules d'exercice, entraînement |
| Contrats | `contracts/` | Formats partagés C1 à C8, exemples, tests |
| Données | `data/` | Catalogues de messages (C5), vérité terrain |
| Infrastructure | `infra/`, `docker-compose.yml`, `.github/` | Déploiement, CI, surveillance, tests de charge |
| Documentation | `docs/` | Contexte, contrats, décisions, journaux, sprints |

## 6.2 Les contrats

Un contrat est un format partagé entre deux blocs ou plus, écrit au Sprint 0, figé à J2 (version 1.0). Toute modification passe par une pull request « contrat » approuvée par les consommateurs.

| # | Contrat | Propriétaire | Consommateurs |
|---|---|---|---|
| C1 | Conventions générales (UUID, dates UTC, limites vidéo) | M1 | tous |
| C2 | API REST | M4 (avec M5) | M5, M1 |
| C3 | Base de données | M4 | M1 |
| C4 | Entrée et sortie de l'IA | M3 (avec M2) | M2, M4, M5 |
| C5 | Codes d'erreur et messages | M2 (squat), M3 (bras) | M4 |
| C6 | Webhook n8n (en réserve) | M1 (avec M4) | M4 |
| C7 | Données de démonstration | M5 | M4, M1 |
| C8 | Boîte à outils de l'IA | M2 et M3 | M2, M3 |

Conséquence pratique : **jusqu'à J18, chacun travaille sur des simulations** (`ai/stub.py` renvoie l'exemple officiel du contrat C4 ; le frontend lit les exemples des contrats en mode démo) et personne n'attend personne.

## 6.3 Déploiement

![Déploiement continu](images/deploiement.png)
*Figure 2 — Déploiement continu sans port ouvert : l'exécuteur de la VM va chercher les jobs chez GitHub.*

Le job `deploy` ne tourne que sur `main`. Il copie le code dans `/opt/coach-kine` (`rsync`, en épargnant le `.env`), reconstruit l'image, relance les services (`docker compose up -d --build --wait`), puis vérifie la base, le stockage, l'adresse HTTPS et les modèles. Seuls les volumes Docker (`pgdata`, `videos`) survivent à une mise à jour. Les ports 22, 80 et 443 sont ouverts ; PostgreSQL et FastAPI ne le sont jamais.
