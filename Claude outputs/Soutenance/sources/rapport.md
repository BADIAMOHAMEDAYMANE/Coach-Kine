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
# 7. Conception technique et diagrammes UML

## 7.1 Cas d'utilisation

![Cas d'utilisation](images/cas-utilisation.png)
*Figure 3 — Diagramme de cas d'utilisation. L'administrateur n'a accès qu'aux statistiques.*

Trois rôles, trois espaces. Le rôle n'est pas dans le jeton : il est relu en base à chaque requête, donc un compte désactivé ou un rôle modifié prend effet immédiatement.

| Rôle | Peut | Ne peut pas |
|---|---|---|
| Patient | Voir ses vidéos, résultats, programme et les commentaires ; envoyer une vidéo d'un exercice de son programme | Voir la vidéo d'un autre ; appeler `/kine/*` ou `/admin/*` |
| Kiné | Voir ses patients, leurs vidéos et résultats ; prescrire ; commenter | Voir les patients d'un autre kiné ; envoyer une vidéo |
| Admin | `GET /admin/usage` (chiffres agrégés) | Toute vidéo, tout résultat, tout commentaire |

Deux niveaux de contrôle, tous deux testés : un **mauvais rôle** obtient 403 `FORBIDDEN` ; une **ressource d'un autre** obtient 404 `NOT_FOUND`, la même réponse qu'une ressource inexistante, pour ne pas révéler son existence. La règle vit dans les requêtes du repository, pas seulement dans les routes.

## 7.2 Séquence : envoi d'une vidéo et résultat

![Séquence d'envoi](images/sequence-upload.png)
*Figure 4 — Diagramme de séquence : de l'envoi de la vidéo à l'affichage du résultat.*

Points de conception à retenir :

- la vidéo est envoyée **directement à l'API** par le navigateur, jamais via une route Next.js (limite de 4,5 Mo par requête chez Vercel) ;
- la réponse est immédiate (`201`, statut `pending`) ; l'analyse se fait **en tâche de fond** ;
- le passage `pending → processing` est un **seul `UPDATE` conditionnel** : deux analyses de la même vidéo sont impossibles ;
- l'écriture locale passe par un fichier temporaire puis `os.replace` : une VM Spot arrêtée pendant l'écriture ne laisse pas de vidéo tronquée ;
- si la base refuse l'écriture, le fichier est supprimé : pas de fichier orphelin.

## 7.3 Classes : le contrat de sortie de l'IA (C4)

![Classes du contrat C4](images/classes-c4.png)
*Figure 5 — Diagramme de classes du contrat C4. Le contrat se vérifie lui-même.*

Le modèle `AnalysisResult` impose ses propres invariants : un résultat `done` n'a pas de `failure`, `repetitions == len(reps)` et `correct` égale le nombre de répétitions correctes ; un résultat `failed` a un `failure` et aucune répétition. Si un module d'exercice produisait une sortie incohérente, la construction du résultat lèverait une erreur, transformée en `INTERNAL_ERROR` (test `test_module_output_outside_contract_c4_is_internal_error`).

## 7.4 Modèle de données (contrat C3)

![Modèle de données](images/modele-donnees.png)
*Figure 6 — Sept tables ; un seul kiné par patient ; la vidéo n'est pas en base, seulement sa clé.*

Choix de conception : énumérations en `VARCHAR` avec contrainte `CHECK` ; colonnes JSON validées par les modèles de `coach_contracts` à l'écriture comme à la lecture ; dates `timestamptz` en UTC ; suppression en cascade d'un patient (liens, programme, vidéos, analyses, commentaires), ses événements d'usage restant **sans identifiant** (`ON DELETE SET NULL`). Il n'y a **pas de migration** : `create_all` crée les tables absentes mais ne modifie jamais une table existante.

## 7.5 Pipeline d'analyse

![Pipeline d'analyse](images/pipeline-ia.png)
*Figure 7 — Pipeline d'analyse, de la vidéo aux répétitions classées.*

![analyze()](images/analyze.png)
*Figure 8 — `analyze()` : contrôles, issues possibles et repli sur les règles.*

## 7.6 Chaîne CI/CD et surveillance

![CI/CD](images/cicd.png)
*Figure 9 — Chaîne CI/CD : six jobs conditionnent `deploy`.*

![Surveillance](images/surveillance.png)
*Figure 10 — Surveillance : l'API expose `/metrics`, jamais public.*

# 8. Présentation détaillée des fonctionnalités

## 8.1 Espace patient

Le patient se connecte (la redirection dépend du rôle), consulte son programme (exercices, séries, fréquence, consignes), envoie une vidéo et suit son analyse. L'interface contrôle la durée de la vidéo comme le fait l'IA et interroge l'API toutes les 5 secondes tant que le statut vaut `pending` ou `processing`.

![Connexion](images/captures/refonte-connexion-ordinateur.png)
*Figure 11 — Page de connexion (refonte v0.2, mode démo).*

![Envoi de vidéo](images/captures/refonte-patient-envoi-ordinateur-haut.png)
*Figure 12 — « Nouvelle vidéo » : exercice, consignes, zone de dépôt ; le bouton reste désactivé tant qu'il manque une condition.*

![Séances du patient](images/captures/refonte-patient-seances-ordinateur-haut.png)
*Figure 13 — « Mes séances » : résultat par répétition, « Revoir le geste », mot du kiné.*

> Les captures de la refonte sont prises en **mode démo** (données fictives) ; la capture ci-dessous provient de l'**API réelle** (design antérieur à la refonte). Aucune capture de la version en ligne sur Vercel n'existe dans le dépôt.

![Résultat réel](images/captures/reel-patient-resultat.png)
*Figure 14 — Résultat d'une vidéo analysée par l'API réelle (3 répétitions) ; la vidéo annotée n'est pas encore disponible.*

## 8.2 Espace kinésithérapeute

Le kiné voit la liste de ses patients, leurs vidéos et résultats, une matrice des erreurs au fil des séances, un formulaire de commentaire et l'éditeur de programme (bornes du contrat : séries 1–10, répétitions 1–50, fréquence 1–14 par semaine ; commentaire de 1 à 2 000 caractères).

![Fiche patient côté kiné](images/captures/refonte-kine-ordinateur-haut.png)
*Figure 15 — Fiche d'un patient côté kiné (mode démo).*

![Résultat vu par le kiné](images/captures/refonte-kine-resultat-ordinateur-haut.png)
*Figure 16 — Résultat complet vu par le kiné : message du catalogue C5, angle clé, commentaires.*

## 8.3 Espace administrateur

![Statistiques admin](images/captures/refonte-admin-ordinateur.png)
*Figure 17 — Statistiques d'usage uniquement : utilisateurs actifs, vidéos, durée, histogramme sur quatre semaines.*

Un utilisateur est « actif » s'il s'est connecté ou a envoyé une vidéo pendant la période ; l'admin n'est pas compté ; la source unique est la table `usage_events`.

## 8.4 Analyse par l'IA

Pour chaque vidéo, l'IA renvoie un résultat au format C4 : nombre de répétitions, étiquette `correct` ou `incorrect`, **codes d'erreur** (jamais de texte) et angle clé. Le texte affiché au patient vient du catalogue C5 (`data/catalogs/<exercice>.csv`) ; un code absent reçoit un message générique.

| Exercice | Codes d'erreur (catalogue C5) |
|---|---|
| Squat | `SHALLOW_SQUAT`, `KNEES_FORWARD`, `LIFTED_HEELS`, `KNEES_INSIDE`, `TORSO_TO_SIDE` |
| Abduction du bras | `LOW_ABDUCTION`, `ARM_FORWARD`, `BENT_ARM`, `ELEVATED_SHOULDER`, `HEAD_TO_SIDE` |

Cinq codes d'échec couvrent les vidéos inexploitables : `NO_PERSON_DETECTED`, `LOW_VISIBILITY`, `VIDEO_TOO_LONG`, `UNSUPPORTED_FORMAT`, `INTERNAL_ERROR`.

> **Honnêteté sur le contenu :** les cinq messages du catalogue du squat portent tous `validated_by_kine = false` : ils n'ont pas été relus par un kinésithérapeute.

## 8.5 Exploitation

Sauvegarde quotidienne de la base (22:45 UTC, 7 conservées, relue avant d'être gardée) ; restauration essayée sur une copie (4 comptes, 2 programmes, 3 vidéos, somme de contrôle identique) ; liste de contrôle `check.sh` ; alertes Grafana (API indisponible, latence, erreurs 5xx, modèle non chargé).

# 9. Implémentation et composants principaux

## 9.1 Extraction de pose et module du squat (`ai/core/pose.py`, `ai/exercises/squat.py`)

`pose.extract()` lit la vidéo image par image (OpenCV) et appelle MediaPipe `PoseLandmarker` en mode vidéo, une personne. Il renvoie deux tableaux `float32` de forme `(images, 33, 4)` : `image` (pour dessiner) et `world` (mètres, centré sur les hanches, pour les angles). **Une image sans personne est remplie de `NaN`, jamais de zéros** : le contrat C8 refuse une image « détectée » faite de zéros.

Le module du squat :

1. nettoie les points (visibilité < 0,5 → `NaN`, trous de 5 images au plus comblés, lissage sur 5 images) ;
2. normalise dans un repère du corps (en longueurs de tronc) : la taille de la personne et la distance à la caméra disparaissent ;
3. calcule **11 variables par image** (angles du genou et de la hanche, avancée du genou, hauteur du talon, etc.) ;
4. **compte** les répétitions par une machine à états à deux seuils (0,30 et 0,15 de profondeur relative) sur la descente des hanches ;
5. résume **55 variables par répétition** (5 statistiques par variable) ;
6. classe : **règles** (une par code d'erreur) ou **Random Forest** ;
7. estime l'angle de vue : au-delà de 60° (profil), les erreurs latérales ne sont jamais annoncées.

## 9.2 `analyze()` : le chef d'orchestre (`ai/core/analyze.py`)

`analyze()` enchaîne : contrôle de la vidéo (format, durée) → pose → vérification de la personne (> 50 % d'images vides : `NO_PERSON_DETECTED` ; < 50 % d'images à points utiles visibles : `LOW_VISIBILITY`) → chargement du modèle `@production` → module de l'exercice → vidéo annotée (optionnelle) → résultat C4. **`analyze()` ne lève jamais d'exception** : toute erreur imprévue devient `INTERNAL_ERROR`. Les seuils de contrôle sont fixés a priori et jamais réglés sur les vidéos de test (décision 0008).

Le modèle est lu une seule fois par processus (`functools.cache`). S'il est indisponible (DagsHub injoignable, version non publiée), `analyze()` retombe sur les règles : le résultat reste « done » et `model_version` est vide. Un nouvel essai n'a lieu qu'après 300 s.

`AI_MODE` n'est pas lu par `analyze()` mais par le backend : `stub` (exemple officiel du contrat, sans lire la vidéo) ou `local` (vrai modèle). La VM tourne en `AI_MODE=local` depuis le 20 décembre 2026.

## 9.3 Module du bras (`ai/exercises/arm_abduction.py`)

Même principe : 7 variables par image, 35 par répétition (36 avec l'angle de vue signé), comptage par pics de l'angle bras–tronc. L'épaule qui remonte se mesure **dans l'image** et non en 3D (en 3D sa hauteur ne sépare presque rien : AUC 0,65 au mieux), d'où une consigne de cadrage : légèrement de biais, du côté du bras droit. Les variables qui comparent une répétition aux autres de la vidéo (F1 0,61) ont été **écartées** : dans REHAB26 chaque bloc contient toutes les erreurs, alors qu'une vidéo de patient peut n'en montrer qu'une.

## 9.4 Entraînement, suivi et porte champion / challenger

Un modèle par exercice (décision 0004), entraîné avec validation par participant (une personne laissée de côté, réglage imbriqué, jamais de fuite entre personnes). Chaque essai est suivi dans MLflow (DagsHub). Une nouvelle version n'est promue en `production` qu'à l'issue d'une **porte** (`ai/training/gate.py`, décision 0015) : gain de F1 macro d'au moins 0,02, au plus 0,02 de fausses alertes en plus, au plus une personne en recul de plus de 0,05, fichier ≤ 100 Mo. Le retour à une version précédente se fait en déplaçant l'alias `production`.

## 9.5 Backend (`backend/app/`)

Couches : routes → dépendances (jeton, rôle) → services → **repository** (seul endroit où l'on écrit du SQL) → base. Un test (`test_no_sql_outside_the_repository`) parcourt tous les fichiers et échoue si l'un d'eux importe SQLAlchemy hors des fichiers de préparation. Authentification : `POST /auth/login`, jeton JWT HS256 de 120 minutes, mots de passe **hachés** par bcrypt (coût 12), temps de réponse égalisé si le compte n'existe pas (anti-énumération). Une commande, `python -m app.create_user`, crée les comptes réels sans afficher le mot de passe.

Routes principales : `/health`, `/auth/login`, `/me`, `/kine/patients` (GET, POST), `/kine/patients/{id}/program` (GET, PUT), `/me/program`, `/videos` (GET, POST), `/videos/{id}`, `/videos/{id}/comments`, `/admin/usage`, `/metrics` (interne).

## 9.6 Frontend (`frontend/`)

Next.js (App Router), TypeScript strict, Tailwind. Trois choses structurent le code : (1) les **types TypeScript sont générés** depuis les contrats (`src/types/contracts.ts`, jamais modifié à la main ; la CI exécute `git diff --exit-code` dessus) ; (2) le **mode démo** (`NEXT_PUBLIC_MOCK=1`) lit les exemples officiels des contrats et n'est chargé qu'à la demande, pour que les mots de passe de démonstration n'entrent jamais dans le site en ligne ; (3) le **client de l'API** est typé et borne les saisies d'après les contrats.

![Frontend](images/frontend.png)
*Figure 18 — Frontend : pages par rôle, client typé, API réelle ou mode démo.*

## 9.7 Infrastructure et CI (`infra/`, `.github/`, `docker-compose.yml`)

Dix jobs dans `ci.yml` : `lint`, `contracts`, `frontend`, `backend`, `ai`, `model`, `performance`, `sonarqube`, `journal`, `deploy`. Les dépendances sont **verrouillées avec empreintes** (`infra/*.lock`, installation en `--require-hashes`) : la CI teste ce qui est déployé. Le job `model` charge les modèles `@production` depuis DagsHub et vérifie un plancher de `f1_macro` de 0,40 ; le job `performance` lance JMeter (5 patients, 1 kiné, 60 s) et vérifie erreurs ≤ 1 % et P95 ≤ 500 ms ; le job `sonarqube` attend la Quality Gate (≥ 80 % de couverture et ≤ 3 % de duplication sur le nouveau code, aucune nouvelle alerte).

## 9.8 Surveillance (`infra/monitoring/`)

L'API expose `/metrics` (requêtes par route, durée, mémoire, `coach_analyses_total{exercise,status,source}`, `coach_analysis_duration_seconds`). Prometheus lit toutes les 15 secondes et conserve 15 jours ; Grafana charge un tableau de bord de 14 panneaux et 4 règles d'alerte, provisionnés par fichiers. L'alerte « modèle non chargé » (`source="rules"` alors que `AI_MODE=local`) rend visible un retour silencieux aux règles, constaté le 20 décembre 2026. **Aucune notification n'est envoyée** : les alertes se lisent dans Grafana.
# 10. Répartition des responsabilités entre les six membres

## 10.1 Principe et méthode

Le dépôt a été conçu autour de **cinq rôles** (M1 à M5, fichier `.github/CODEOWNERS`, `docs/CONTEXT.md`). L'arrivée d'un **sixième membre, Ilias (M6)**, a conduit à lui confier une partie des responsabilités de M1. Les règles suivies :

- **M2 à M5 ne changent pas** : leurs dossiers, contrats et propriétés restent ceux de `CODEOWNERS` ;
- la coupe entre M1 et M6 suit **les couches du système** : M1 pilote et livre le code jusqu'en ligne ; M6 contrôle qu'il est bon (qualité, modèles, performance) et qu'il reste sain (surveillance) ;
- aucun chevauchement : un fichier a un seul propriétaire ; pour les fichiers partagés (`ci.yml`, `docker-compose.prod.yml`), la règle est précisée ci-dessous ;
- la charge est rééquilibrée : M1 garde le pilotage et la plateforme de livraison, M6 reçoit le bloc « qualité et validation » (environ 2 200 lignes de configuration et de scripts), un bloc autonome et défendable.

> **Précision d'honnêteté.** Au 21 décembre 2026, le dépôt ne contient **aucune contribution de M6** : aucun commit, aucune ligne de journal. Les composants de M6 ont été construits par M1 avant cette attribution. M6 **reprend la responsabilité** de ces composants ; il doit savoir les expliquer, les exploiter et les faire évoluer. Le rapport ne lui attribue donc aucun travail passé. De même, `CODEOWNERS` et `CONTEXT.md` ne mentionnent pas encore M6 (proposition de mise à jour en annexe A).

Les identifiants GitHub de M2 à M5 viennent de `CODEOWNERS` ; les noms complets sont à compléter.

## 10.2 Tableau récapitulatif

| Membre | Rôle principal | Dossiers et fichiers propres | Contrats | Livrable principal |
|---|---|---|---|---|
| **M1 — Aymane** | Chef de projet et plateforme de livraison | `docs/`, `.github/CODEOWNERS`, modèle de PR, `docker-compose.yml`, `infra/docker-compose.prod.yml`, `Caddyfile`, `backend.Dockerfile`, `infra/*.lock`, `infra/vm/`, jobs CI `deploy` et `journal`, `n8n/` | C1, C6 (réserve) | Plateforme en ligne (VM, Vercel, DagsHub), pilotage |
| **M2 — Adil-Bouhoum** | IA du squat et extraction de pose | `ai/core/pose.py`, `ai/exercises/squat.py`, `ai/overlay.py`, `ai/training/squat/`, `data/catalogs/squat.csv`, `data/ground_truth/squat.csv` ; avec M3 : `toolkit.py`, `real_videos.py`, `gate.py` | C5 (squat), C8 | Modèle du squat publié, vidéo annotée |
| **M3 — AchrafAbderrazik** | IA du bras et module d'analyse | `ai/core/analyze.py`, `ai/stub.py`, `ai/exercises/arm_abduction.py`, `ai/training/arm_abduction/`, `data/catalogs/arm_abduction.csv` | C4, C5 (bras), C8 | `analyze()` de bout en bout, modèle du bras |
| **M4 — younesmach04v2** | Backend et base de données | `backend/` | C2, C3 | API sécurisée, analyse en tâche de fond |
| **M5 — Othmanno** | Frontend et test utilisateur | `frontend/` | C7 | Trois espaces, client typé, déploiement Vercel |
| **M6 — Ilias** | Qualité, validation et surveillance | Jobs CI `lint`, `model`, `performance`, `sonarqube`, `sonar-project.properties`, `infra/ci/`, `infra/loadtest/`, `infra/monitoring/`, `infra/tests/` | — | Chaîne qualité bloquante, surveillance |

**Règles de frontière M1 / M6**

| Sujet | M1 | M6 |
|---|---|---|
| `.github/workflows/ci.yml` | Propriétaire du fichier, relit toute modification ; possède `deploy` et `journal` | Modifie ses jobs (`lint`, `model`, `performance`, `sonarqube`) par PR relue par M1 |
| `infra/docker-compose.prod.yml` | Propriétaire et déploie | Écrit le contenu des services Prometheus et Grafana |
| `/metrics` | Caddy le masque (`Caddyfile`) | Alertes et tableau de bord ; l'exposition côté API reste à M4 (M4.24) |
| Secrets, comptes | Seul administrateur | Utilise `SONAR_TOKEN` et la variable `MLFLOW_TRACKING_URI`, sans les administrer |
| `docs/` | Propriétaire | Écrit son journal (`docs/journal/M6.md`, à créer) et la partie qualité de la documentation, par PR |

## 10.3 M1 — Aymane : chef de projet et plateforme de livraison

| Point | Contenu |
|---|---|
| **Rôle** | Pilote l'équipe et livre le code jusqu'en ligne. Possède C1 (conventions) et C6 (webhook n8n, en réserve). |
| **Fonctionnalités** | Dépôt, règles d'équipe (contrats figés, journaux, décisions, assistants IA encadrés) ; démarrage en une commande ; déploiement continu ; exploitation de la VM ; comptes Vercel et DagsHub ; sauvegardes. |
| **Tâches réalisées** | M1.1 à M1.5 (dépôt, CODEOWNERS, conventions, postes) ; M1.6, M1.10 (Compose local) ; M1.7 (CI par bloc) ; M1.8, M1.9 (test de la VM) ; M1.11 à M1.14 (VM prête, comptes, quota, déploiement par exécuteur) ; M1.15, M1.17 (PR « contrat », décisions 0011 et 0012) ; M1.16 (mise en ligne) ; M1.18 (MLflow 3.18) ; M1.19 (`AI_MODE=local` en ligne) ; reprise de M4.14 (`create_user`) ; revues et fusions de PR. |
| **Technologies** | Docker Compose, Caddy, GitHub Actions, exécuteur auto-hébergé, Azure VM Spot, Vercel, DagsHub, PostgreSQL (volumes), scripts shell, fichiers `*.lock`. |
| **Fichiers** | `docs/` ; `.github/` (CODEOWNERS, modèle de PR, jobs `deploy` et `journal`) ; `docker-compose.yml` ; `infra/` (Compose de production, Caddyfile, Dockerfile, `*.lock`, `vm/` : installation, sauvegarde, restauration, `check.sh`, exécuteur) ; `n8n/`. |
| **Livrables** | Application en ligne (`https://coach-kine.vercel.app` sur l'API de la VM) ; déploiement continu ; sauvegardes ; journal M1 (37 entrées) ; plans de sprint ; 16 fiches de décision. |
| **Dépendances** | Reçoit l'image du backend de M4, les modèles de M2 et M3, le frontend de M5 ; fournit à tous la plateforme ; dépend de M6 pour les jobs qui conditionnent `deploy`. |
| **À savoir expliquer** | Du `git push` à la mise en ligne ; pourquoi une VM et un exécuteur auto-hébergé ; sécurité (secrets, ports, SSH, HTTPS) ; sauvegarde et restauration ; pourquoi `main` n'est pas protégée ; le défaut Caddy du 21 décembre ; la gouvernance par contrats figés. |

## 10.4 M2 — Adil-Bouhoum : IA du squat et extraction de pose

| Point | Contenu |
|---|---|
| **Rôle** | Transformer une vidéo en squelette, compter les squats et dire, pour chacun, s'il est correct ou quelle erreur il contient parmi cinq codes. |
| **Fonctionnalités** | Extraction MediaPipe ; variables du squat ; comptage ; règles et Random Forest ; vidéo annotée ; suivi MLflow et porte champion / challenger. |
| **Tâches** | M2.1 (boîte à outils, avec M3), M2.2 (format C8), M2.3 (codes d'erreur), M2.5 (pose), M2.6 à M2.8 (données, variables, comptage), M2.9 (vidéos réelles), M2.11 (Random Forest), M2.12 (publication DagsHub), M2.13, M2.14 (modèle branché, vidéo annotée), M2.15 (seuil par probabilité de « correct »). M2.16 (`LIFTED_HEELS`) reste ouverte. |
| **Technologies** | MediaPipe, NumPy, pandas, scikit-learn, MLflow, OpenCV, H.264. |
| **Fichiers** | `ai/core/pose.py`, `ai/exercises/squat.py`, `ai/overlay.py`, `ai/training/squat/` ; `data/catalogs/squat.csv`, `data/ground_truth/squat.csv` ; avec M3 `ai/core/toolkit.py`, `real_videos.py`, `ai/training/gate.py`. |
| **Livrables** | Modèle `squat-classifier` publié ; module du squat ; vidéo annotée ; catalogue C5 du squat. |
| **Dépendances** | Fournit `pose.extract()` à `analyze()` (M3) ; utilise C4 (M3) ; ses codes sont traduits par le backend (M4) ; accès DagsHub fourni par M1. |
| **À savoir expliquer** | Le pipeline complet ; NaN plutôt que 0 ; pourquoi compter sur la descente des hanches ; AUC par variable ; validation par participant ; F1 macro 0,43 puis 0,379 avec le seuil ; angle de vue ; la porte champion / challenger ; l'objectif de 0,80 non atteint. |

## 10.5 M3 — AchrafAbderrazik : IA du bras et module d'analyse

| Point | Contenu |
|---|---|
| **Rôle** | Construire le module qui relie tout : `analyze()` reçoit une vidéo et rend un résultat C4, quel que soit l'exercice ; livrer l'IA du bras. |
| **Fonctionnalités** | Contrôles de la vidéo ; chargement des modèles et repli sur les règles ; simulation `ai/stub.py` ; squelette factice ; module et modèle du bras ; candidats dans MLflow. |
| **Tâches** | M3.1 (C4 et stub), M3.2 (erreurs du bras), M3.3 à M3.6 (`analyze()`), M3.7 (variables), M3.8 (comptage), M3.9 (vidéos réelles), M3.10 (Random Forest), M3.11, M3.12 (publication, branchement), M3.13, M3.14 (vidéo annotée, règle de décision par exercice), M3.15 (candidats, porte). |
| **Technologies** | Pydantic (C4), scikit-learn (validation croisée imbriquée par participant), MLflow, MediaPipe. |
| **Fichiers** | `ai/core/analyze.py`, `ai/stub.py`, `ai/exercises/arm_abduction.py`, `ai/training/arm_abduction/` ; `contracts/coach_contracts/analysis.py` ; `data/catalogs/arm_abduction.csv`. |
| **Livrables** | `analyze()` ; modèle `arm-abduction-classifier@1` ; évaluation finale du bras ; décision 0015. |
| **Dépendances** | Appelle `pose.extract()` et `overlay.render()` (M2) ; appelé par le backend (M4) ; sa sortie est lue par M4 et M5. |
| **À savoir expliquer** | Les étapes de `analyze()` et les codes d'échec ; pourquoi un contrat qui se vérifie lui-même ; `AI_MODE` (lu par le backend, pas par `analyze()`) ; repli sur les règles ; variables relatives écartées ; seuils fixés avant de voir les vidéos de test ; temps d'analyse. |

## 10.6 M4 — younesmach04v2 : backend et base de données

| Point | Contenu |
|---|---|
| **Rôle** | Une API qui reste en ligne quoi qu'il arrive à l'IA, et dont chaque règle d'accès est vérifiée par un test. |
| **Fonctionnalités** | Authentification et rôles ; liens kiné–patient ; programmes ; envoi et stockage des vidéos ; analyse en tâche de fond ; résultats et messages C5 ; commentaires ; statistiques admin ; `/metrics`. |
| **Tâches** | M4.1 (schéma C3), M4.3 à M4.8 (serveur, connexion, liens, envoi, CORS, démo), M4.9 (analyse en fond), M4.10, M4.11, M4.12 (détail, programmes, statistiques), M4.13 (stockage et base sur la VM), M4.23 (alerte SonarQube). **Reprises par M1 :** M4.14 (`create_user`) et la préparation de M4.24 (`/metrics`). **Ouvertes :** M4.15, M4.16, M4.17. |
| **Technologies** | FastAPI, Pydantic, SQLAlchemy, PostgreSQL, PyJWT, bcrypt. |
| **Fichiers** | `backend/app/` (routes, `auth.py`, `repository.py`, `models.py`, services d'analyse, de stockage et de statistiques), `backend/tests/`. |
| **Livrables** | API conforme à C2 et C3 ; 229 tests au vert d'après le journal M4. |
| **Dépendances** | Reçoit C2 de M5 (avec qui il l'a figé), C4 et C5 de M2 et M3 ; image Docker et VM fournies par M1 ; alimente M5. |
| **À savoir expliquer** | Les couches et le repository unique ; JWT et rôles ; 403 contre 404 ; le flux d'envoi jusqu'au résultat ; analyses interrompues au redémarrage ; pourquoi pas de file de tâches ; ce qui n'est pas fait (limitation des connexions, RGPD, comptes admin). |

## 10.7 M5 — Othmanno : frontend et test utilisateur

| Point | Contenu |
|---|---|
| **Rôle** | Construire le site sur un mode démo dès le premier jour, puis le basculer sur l'API réelle sans réécrire les écrans ; aucune donnée ni règle recopiée à la main. |
| **Fonctionnalités** | Connexion et redirection par rôle ; espace patient (programme, envoi, résultats) ; espace kiné (patients, commentaires, programme) ; espace admin (statistiques) ; version téléphone ; refonte de l'interface (design v0.2). |
| **Tâches** | M5.3 à M5.12 (squelette, client typé, connexion, envoi, liste, version téléphone, espaces kiné, bascule sur l'API réelle, déploiement Vercel), refonte du 15 décembre, M5.19 (échec des appels API), M5.20 (couverture, relue après préparation par M1). **Ouvertes :** M5.13 (comptes admin), M5.14 (vidéo annotée), M5.15 (ajout de patient). |
| **Technologies** | Next.js, React, TypeScript, Tailwind, Vitest, Vercel. |
| **Fichiers** | `frontend/` (dont `src/types/contracts.ts`, généré) ; `contracts/coach_contracts/seed.py` et `contracts/examples/seed.json` (C7). |
| **Livrables** | Trois espaces en ligne ; 12 fichiers de tests (165 tests) ; 33 captures. |
| **Dépendances** | Consomme C2 (M4) ; lit C7 et les exemples de contrats ; déploiement et comptes Vercel par M1. |
| **À savoir expliquer** | Pourquoi Next.js plutôt que Streamlit ; types générés ; mode démo isolé ; envoi direct à l'API ; polling à 5 s ; stockage du jeton dans `sessionStorage` et ses risques ; vérification d'e-mail sans regex ; **le test utilisateur, non documenté** : à dire franchement. |

## 10.8 M6 — Ilias : qualité, validation et surveillance

| Point | Contenu |
|---|---|
| **Rôle** | Garantir qu'une version défaillante n'est pas mise en ligne (qualité, modèles, performance) et qu'une version en ligne reste visible (surveillance). Reprise de responsabilité : les composants existent déjà. |
| **Fonctionnalités** | Jobs `lint` (Ruff), `sonarqube` (Quality Gate, couverture), `model` (modèles `@production` chargés et au-dessus d'un plancher de F1), `performance` (JMeter) ; Prometheus, Grafana et alertes. |
| **Tâches à reprendre** | Ouvertes : **M1.20** (mesurer sur la VM, avec M2 et M3, le temps d'analyse d'une vidéo de 60 s et la mémoire), **M1.36** (`ruff format` : la branche locale `m1/M1.36-ruff-format` touche 64 fichiers et demande l'accord de M2, M3, M4), **M1.39** (expériences de la partie 11 : la procédure existe, le tableau de résultats est vide). Déjà livrées par M1 et à maîtriser : M1.31 à M1.35, M1.37, M1.38. |
| **Technologies** | Ruff, pytest-cov, Vitest (couverture), SonarQube Cloud, Apache JMeter, MLflow (lecture du registre), Prometheus, Grafana. |
| **Fichiers** | Jobs de `.github/workflows/ci.yml` ; `sonar-project.properties` ; `infra/ci/check_models.py` ; `infra/loadtest/` (`coach-kine.jmx`, `check_results.py`) ; `infra/monitoring/` (Prometheus, dashboards, alertes Grafana) ; `infra/tests/` ; décisions 0009 et 0016. |
| **Livrables** | Chaîne qualité bloquante pour le déploiement ; tableau de bord « Coach-Kine — Production » ; expériences de validation de la chaîne ; mesure du temps d'analyse sur la VM. |
| **Dépendances** | M4 expose `/metrics` ; M2 et M3 fixent le plancher de F1 ; M5 fournit la couverture du frontend ; M1 déploie et administre la VM. |
| **À savoir expliquer** | L'ordre des jobs et ce qui bloque `deploy` ; les seuils (Quality Gate, F1 ≥ 0,40, P95 ≤ 500 ms, erreurs ≤ 1 %) ; la chaîne `/metrics` → Prometheus → Grafana ; pourquoi pas de ré-entraînement à chaque push ; ce que la chaîne ne garantit pas ; **ne pas s'attribuer le travail antérieur**. |

# 11. Difficultés rencontrées et solutions apportées

| Domaine, date | Difficulté | Solution et résultat |
|---|---|---|
| IA, jeu de données | Seulement 5 personnes dans REHAB26 : risque de sur-apprentissage sur les individus | Validation par participant (une personne de côté, réglage imbriqué), jamais de fuite ; résultat honnête : F1 macro 0,43 sur une personne inconnue contre 0,75 sur une déjà vue |
| IA, squat | Angle du genou peu fiable de face | Comptage sur la descente des hanches : 94,6 % de creux nets contre 100 % ; ± 1 répétition sur les 165 blocs d'une personne non vue |
| IA, bras | L'épaule qui remonte ne se mesure pas en 3D (AUC 0,65 au mieux) | Mesure dans l'image, consigne de cadrage ; variables relatives à la vidéo écartées malgré un F1 de 0,61 (non transférables à une vidéo de patient) |
| IA, squat réel | Sensibilité à la résolution (5/5 en 720p, 3/5 en 4K) | Constat documenté, limite assumée ; vidéos réelles jamais utilisées pour régler les seuils |
| IA, production | Retour silencieux aux règles constaté le 20 décembre 2026 (VM encore en `stub`, puis modèle non chargé) | `AI_MODE=local` ; alerte « modèle non chargé » ; contrôle des modèles après chaque déploiement |
| Backend | Une analyse interrompue par un redémarrage restait « en cours » | Au démarrage, les analyses en cours sont déclarées en échec ; un seul `UPDATE` conditionnel empêche les doublons |
| Frontend | Alerte de sécurité SonarQube sur une expression régulière d'e-mail (temps non borné) | Vérification sans expression régulière ; mêmes réponses sur 349 525 chaînes ; 1,3 s contre 0,01 ms sur 40 000 caractères |
| Qualité, 9–14 nov. | 15 alertes SonarQube (sécurité C) | `ci.yml` corrigé, 6 alertes acceptées avec commentaire : 0 alerte ouverte le 14 novembre |
| Qualité, 20 déc. | Première analyse de `main` refusée : couverture 65,1 % (frontend à 0 %) | Ni seuil baissé ni Quality Gate contournée : fusion de M5.20 (couverture du frontend), puis reprise ; `deploy` retardé d'une fusion |
| Infra, nov. | Quota Azure standard à 0 vCPU ; demande refusée | VM **Spot** (quota de 3 vCPU) ; démarrage depuis le portail, arrêt à 23:00 UTC, plan B local |
| Infra, nov.–déc. | SSH limité à l'adresse de M1, qui change | Exécuteur GitHub sur la VM (décision 0013) ; puis port 22 ouvert avec clé seule, `fail2ban` et contrôle par `check.sh` |
| Infra, 27 nov. | JMeter : toutes les analyses « failed » (l'image du backend n'avait pas `ai/`) | Copie de `ai/stub.py` dans l'image ; sans cela, le premier déploiement aurait échoué |
| Infra, 14 déc. | Comptes de démonstration aux mots de passe publics | Commande `create_user` ; base et volumes de test vidés après sauvegarde ; `DEMO_MODE=0` |
| Gouvernance | La #88 (PR « contrat ») fusionnée sans l'approbation des consommateurs ; `main` non protégeable (dépôt privé gratuit) | Règle d'équipe : l'auteur ajoute les relecteurs et attend leur accord ; accord donné après coup ; tâche M1.30 reportée |
| Intégration, 20 déc. | Deux PR sans conflit Git mais cassées ensemble (`ImportError`) | Repéré avant fusion, corrigé, ordre de fusion fixé |
| Production, 21 déc. | `/metrics` répondait 200 depuis Internet (404 attendu) : Caddy gardait l'ancienne configuration | Le job `deploy` compare l'empreinte du Caddyfile et recrée `caddy` si elle change |

# 12. Tests et validation

## 12.1 Vue d'ensemble

| Bloc | Tests | Source et date |
|---|---|---|
| Contrats | 20 tests de contrat | Collecte du 21 décembre 2026 |
| Backend | 229 au vert (SQLite) ; 199 puis 218 rejoués sur PostgreSQL 16.16 | Journal M4, 20 décembre 2026 ; recomptage non fait |
| IA | environ 290 tests collectés ; 279 réussis d'après le journal M3.15 | Collecte du 21 décembre 2026 (selon les fichiers sans OpenCV, de 251 à 289) |
| Frontend | 165 réussis, 12 fichiers | `npx vitest run`, 21 décembre 2026 |
| Infrastructure | 17 réussis | `pytest infra/tests`, 21 décembre 2026 |

Plusieurs journaux citent des **sabotages volontaires** (on casse le code pour vérifier que le test échoue) : 7, 7, 9 et 8 pour M2 ; 18, 16, 47 et 17 pour M3, tous détectés. Les tests de principe : « chaque personne est prédite par un modèle qui ne l'a jamais vue » et « le réglage ne voit jamais la personne de test ».

## 12.2 Couverture et analyse statique

- Couverture annoncée : backend 97 %, IA 97 % ; frontend **39,4 %** des lignes (1 510 lignes, pages comprises).
- **Quality Gate SonarQube** (« Sonar way », nouveau code) : au moins 80 % de couverture et au plus 3 % de duplication, aucune nouvelle alerte. Première analyse de `main` : 65,1 % (frontend à 0 %, `ai` 89,4 %, `backend` 97,8 %, `infra` 95,5 %).
- `ruff check .` réussi (Ruff 0.17.7 en local). `ruff format --check .` signale **63 fichiers à reformater** : ce contrôle n'est pas encore dans la CI de `main` (M1.36 non fusionnée).

## 12.3 Performance

Test JMeter en CI : 5 patients, 1 kiné, montée 10 s, 60 s, `AI_MODE=stub`. Seuils : erreurs ≤ 1 % et P95 ≤ 500 ms par requête de lecture. Essai local du 20 décembre 2026 (3 patients, 1 kiné, 30 s) : 90 requêtes, 0 erreur, P95 de 8 à 16 ms, attente de l'analyse 1,1 s. **Ce test ne mesure pas l'IA** (mode `stub`, machine GitHub, pas la VM Azure). Aucun résultat à 20 ou 50 patients n'est documenté.

## 12.4 Vérifications de la chaîne et de l'exploitation

- Déploiement : deux déploiements réussis le 13 décembre (2 min 20 s puis 22 s) ; Vercel « Ready » en 36 s le 14 décembre ; après déploiement, `check_connections`, `/health` et le chargement des modèles.
- Test de faisabilité de la VM (M1.8) : image Docker en 30 s, vidéo de 45 Mo envoyée en 3,6 s, environ 110 Mo de mémoire, disque à 13,7 % de 28 Go.
- Restauration de la base essayée : 4 comptes, 2 programmes, 3 vidéos, somme de contrôle identique.
- Alerte « API indisponible » vérifiée en arrêtant l'API en local : *Pending* 1 min, *Firing* 2 min, normale 1 min après relance.
- Parcours du frontend : `smoke-api.mjs` 20/20 avec l'origine Vercel ; parcours réels 36/36 puis 12/12 après la refonte.

## 12.5 Ce qui n'est pas validé

- **Test utilisateur** : le rôle est attribué à M5, mais aucun protocole, participant ni résultat n'est documenté.
- **Expériences de la partie 11** (une faute volontaire par push pour vérifier que la chaîne bloque) : procédure écrite, tableau de résultats vide (M1.39).
- **Temps d'analyse sur la VM** : non mesuré (M1.20). Sur un PC à 2 cœurs : 46,6 à 51,8 s pour 30 s de vidéo (squelette 36,8 s, modèle 6,4 s) ; chargement des modèles depuis DagsHub : 18 à 36 s à la première analyse.
- **Évaluation finale du squat** sur les vidéos de test : absente du dépôt (celle du bras existe).

# 13. Résultats obtenus

## 13.1 IA

| Mesure (personne jamais vue) | Squat | Bras |
|---|---|---|
| Règles, F1 macro | 0,38 | 0,31 |
| Random Forest v1, F1 macro | 0,43 | 0,44 (0,442) |
| Random Forest avec cadrage conseillé | — | 0,55 |
| Écart selon la personne jugée | 0,26 à 0,60 | 0,26 à 0,61 |
| Fausses alertes (corrects signalés à tort) | 14 % (règles) ; 37 % (RF v1) ; 13,4 % avec le seuil 0,10 | 31 % (RF, seuil 0) ; 15 % (règles) |
| Erreurs repérées | 86 % (RF v1) ; 61,9 % avec le seuil | 71 % (RF) ; 43 % (règles) |
| Erreur de comptage | tous les blocs à ± 1 (165 blocs), moyenne 0,05 | 0,014 par bloc ; 140 blocs analysables sur 165, tous à ± 1 |

- Squat, F1 par erreur : `SHALLOW_SQUAT` 0,67, `TORSO_TO_SIDE` 0,34, `KNEES_FORWARD` 0,33, `KNEES_INSIDE` 0,25. D'autres familles de modèles (gradient boosting 0,449, régression logistique 0,446, XGBoost 0,433) ne font pas mieux : la limite vient des 5 personnes, pas du modèle.
- Bras, calibration sur la vidéo p1 : 12 répétitions comptées sur 12, 12 sur 12 signalées `LOW_ABDUCTION` ; évaluation finale (une seule fois, sur p2) : 3/3 comptées, 3/3 incorrectes, type attendu 2/3.
- Vidéo annotée du squat : 495 images sur 495, 1,9 Mo contre 8,6 Mo pour l'original.

> **L'objectif de F1 supérieur à 0,80 par type d'erreur n'est pas atteint** (meilleur F1 par erreur : 0,67). L'équipe a choisi un seuil qui privilégie moins de fausses alertes pour le patient, au prix d'environ un quart d'erreurs repérées en moins pour le squat (choix produit, journal M2.15).

## 13.2 Plateforme

- Application **en ligne** depuis le 14 décembre 2026 (Vercel sur l'API de la VM), **vrais modèles** en production depuis le 20 décembre 2026 (`AI_MODE=local`).
- Registre DagsHub : `squat-classifier@1` (publié le 28 novembre) et `arm-abduction-classifier@1` en production ; version 2 du bras en `challenger` (F1 moyen 0,487, jamais promue au 20 décembre).
- Chaîne CI de dix jobs, dont six conditionnent le déploiement ; surveillance Prometheus et Grafana (14 panneaux, 4 alertes).

## 13.3 Équipe et processus

| Indicateur | Valeur | Source |
|---|---|---|
| Période | du 2 novembre au 20 décembre 2026 (32 jours avec commits) | `git log` |
| Commits sur `main` | 256 | `git rev-list --count main` |
| Commits de fusion | 109, dont 101 « Merge pull request » | `git log --merges` |
| Commits hors fusion par auteur | M1 70, Adil-Bouhoum 26, Achraf Abderrazik 23, Othmanno 18, Younes Mach 10 | `git shortlog -sn --no-merges main` |
| Fiches de décision | 16 (7 acceptées, 1 remplacée en partie, 8 proposées) | `docs/decisions/` |
| Contrats | 8, dont 7 actifs | `docs/contrats/` |
| Journal de M1 | 37 entrées, 529 lignes | `docs/journal/M1.md` |

> **Lecture prudente.** 105 des 109 fusions sont faites au nom de M1 (Vercel Hobby refuse les commits d'un autre auteur) : le nombre de commits ne mesure pas la charge de chacun. Aucun commit d'Ilias (M6) n'existe à cette date.

# 14. Limites actuelles et perspectives d'amélioration

## 14.1 Limites

**IA.** F1 de 0,43 et 0,44 pour un objectif de 0,80 ; 5 personnes seulement ; vidéos réelles minimales (squat : 17 répétitions correctes de 4 personnes ; bras : 3 vidéos de 2 personnes, toutes incorrectes) ; erreurs latérales non jugées de profil ; cadrage imposé ; bras droit seulement ; messages non validés par un kinésithérapeute ; version publiée du squat antérieure au réglage de seuil (republication annoncée, non confirmée).

**Backend et sécurité.** Analyse dans le processus de l'API (pas de file ni de reprise, un seul processus) ; **pas de limitation des tentatives de connexion**, pas de déconnexion ni de révocation de jeton ; `POST /kine/patients` rattache sans consentement un patient existant non rattaché et renvoie son nom ; aucun traitement du RGPD ni de l'hébergement de données de santé ; mots de passe des patients remis par l'administrateur, sans invitation ni réinitialisation ; `GET /videos` non paginé ; pas de migration de base.

**Frontend.** Vidéo annotée non lisible (M4.16 et M5.14) ; gestion des comptes admin et ajout de patient absents de l'interface ; jeton dans `sessionStorage` (lisible en cas de XSS) ; pas de Content-Security-Policy ; couverture de 39,4 % ; test utilisateur non documenté.

**Plateforme.** `main` non protégée techniquement (M1.30 reportée) : la chaîne bloque la **mise en ligne**, pas la **fusion** ; une seule VM Spot (arrêt nocturne, pas de haute disponibilité) ; un seul administrateur ; sauvegardes sur la même VM, copie hors VM manuelle ; l'exécuteur GitHub exécute du code de workflow et le groupe `docker` vaut root (risque accepté, décision 0013) ; 8 fiches de décision encore « Proposée », dont 0013, 0014 et 0016 ; alertes sans notification.

## 14.2 Perspectives

1. **Fermer les tâches ouvertes :** M4.15 (modèles chargés au démarrage), M4.16 et M5.14 (vidéo annotée servie par URL signée), M4.17 et M5.13 (comptes admin), M5.15 (ajout de patient), M2.16 (`LIFTED_HEELS`), M1.20, M1.21, M1.22, M1.36, M1.39.
2. **Améliorer l'IA :** plus de personnes et de vidéos réelles ; évaluation finale du squat ; relecture des messages par un kinésithérapeute ; promotion éventuelle de la version 2 du bras via la porte.
3. **Durcir la sécurité :** limitation des tentatives de connexion, révocation de jetons, consentement au rattachement, étude RGPD, Content-Security-Policy.
4. **Industrialiser :** protéger `main` (GitHub Pro via le Student Developer Pack, ou dépôt public) ; notification des alertes ; copie de sauvegarde hors VM automatisée et chiffrée ; IA dans un service séparé si la charge l'exige.
5. **Valider avec des utilisateurs :** un vrai test utilisateur avec protocole, et un essai sur téléphone et lecteur d'écran.

# 15. Conclusion générale

Coach-Kine atteint son objectif d'ingénierie : une application complète, en ligne, avec trois rôles, une analyse de vidéo par IA, une chaîne de livraison qui bloque une version défaillante et une surveillance de la production. La méthode a tenu : des contrats figés dès J2 ont permis à six personnes de travailler en parallèle sur des simulations, sans attendre, jusqu'à l'intégration.

Le résultat scientifique est plus modeste, et le rapport le dit sans l'adoucir : avec cinq personnes dans le jeu d'entraînement, le F1 macro plafonne autour de 0,43–0,44 sur une personne inconnue, loin des 0,80 visés. Ce plafond ne vient pas du choix du modèle, qui n'est pas le facteur limitant, mais des données. L'équipe a préféré des garde-fous honnêtes (repli sur les règles, refus des vidéos inexploitables, seuil qui limite les fausses alertes, porte champion / challenger) à des chiffres flatteurs.

La répartition à six membres consolide cette approche : M1 garde le pilotage et la plateforme de livraison, M6 reprend la qualité, la validation et la surveillance, M2 à M5 conservent leurs blocs. Il reste des tâches ouvertes, dont la plus visible pour l'utilisateur est la lecture de la vidéo annotée, et un travail de validation à mener avec de vrais utilisateurs.

# 16. Références bibliographiques et webographiques

## 16.1 Sources internes (dépôt Coach-Kine, état au 21 décembre 2026)

- `docs/CONTEXT.md`, `AGENTS.md`, `.github/CODEOWNERS` : projet, rôles, règles.
- `docs/contrats/C1` à `C8` et `contracts/coach_contracts/` : contrats.
- `docs/decisions/0001` à `0016` : fiches de décision (architecture, contrats, Next.js, VM Azure, exécuteur GitHub, SonarQube, surveillance, règle de décision par exercice).
- `docs/journal/M1.md` à `M5.md` : journaux des membres.
- `docs/sprints/` : plans de sprint, `plan-tp-integrateur.md`, `experiences-tp-partie-11.md`.
- `infra/README.md`, `ai/README.md`, `backend/README.md`, `frontend/docs/` : documentation par bloc.

## 16.2 Webographie (documentations officielles)

> Adresses des documentations officielles des outils cités. Elles n'ont pas été rouvertes à la rédaction : à vérifier avant le dépôt.

- MediaPipe Pose Landmarker : https://ai.google.dev/edge/mediapipe/solutions/vision/pose_landmarker
- FastAPI : https://fastapi.tiangolo.com
- Pydantic : https://docs.pydantic.dev
- Next.js : https://nextjs.org/docs
- scikit-learn : https://scikit-learn.org/stable/
- MLflow : https://mlflow.org/docs/latest/
- DagsHub : https://dagshub.com/docs
- Docker Compose : https://docs.docker.com/compose/
- Caddy : https://caddyserver.com/docs/
- GitHub Actions : https://docs.github.com/actions
- SonarQube Cloud : https://docs.sonarsource.com/sonarqube-cloud/
- Apache JMeter : https://jmeter.apache.org/usermanual/
- Prometheus : https://prometheus.io/docs/
- Grafana : https://grafana.com/docs/
- Machines virtuelles Azure Spot : https://learn.microsoft.com/azure/virtual-machines/spot-vms
- Vercel : https://vercel.com/docs

## 16.3 Données

- Jeu **REHAB26** (exercices de rééducation filmés, points du squelette MediaPipe) : référence bibliographique complète **à compléter par M2 et M3** ; elle n'a pas été vérifiée dans le dépôt, et la licence du jeu est signalée comme « à vérifier » dans `infra/README.md` (dépôt DagsHub public).
- Vidéos libres de droits (Pexels) pour les essais réels (décisions 0011 et 0012).

# Annexe A. Points manquants ou contradictoires relevés dans le dépôt

| # | Constat | Conséquence pour le rapport |
|---|---|---|
| 1 | Le dépôt parle de **5 rôles** (`CONTEXT.md`, `README.md`, `CODEOWNERS`) ; l'équipe compte 6 membres | Le rapport ajoute M6 ; proposition : ajouter M6 dans `CONTEXT.md`, créer `docs/journal/M6.md` et une ligne `CODEOWNERS` (identifiant GitHub d'Ilias à fournir) |
| 2 | **Aucune trace de M6/Ilias** (aucun commit, aucun journal) | Sa part est présentée comme reprise de responsabilité |
| 3 | Un rapport antérieur (15 décembre 2026) annonçait « M1a, M1b, M2 à M5 » et 87 PR fusionnées | Remplacé par M1/M6 ; chiffres mis à jour (101 PR de type « Merge pull request ») ; ce rapport écrivait aussi que les mots de passe sont « chiffrés » : ils sont **hachés** (bcrypt) |
| 4 | **Test utilisateur** attribué à M5 mais non documenté | Signalé en 12.5 |
| 5 | **Expériences de la partie 11** : tableau vide (M1.39) ; `ruff format --check` absent du `lint` de `main` (M1.36 sur une branche locale non fusionnée) | Signalé en 12.2 et 12.5 |
| 6 | 8 décisions sur 16 encore « Proposée », dont 0013, 0014, 0016 (M1.21 non faite) | Signalé en 14.1 |
| 7 | `plan-tp-integrateur.md` : M4.24 et M5.20 non cochées alors que les PR n° 101 et n° 105 sont fusionnées ; cite `P2, P3, K2 à K5` alors que le code vérifie aussi `P5` et `K6` | Le code fait foi |
| 8 | Contrats en retard : C2 liste des routes non réalisées et ignore `GET .../program` ; C3 évoque encore Supabase | Les routes citées viennent du code |
| 9 | Nombre de tests IA : 251 ou 289 selon la collecte (OpenCV absent ou non) ; 279 réussis d'après le journal | Présenté comme « environ 290 » avec la réserve |
| 10 | `sprint-4.md` n'existe pas (M1.22) ; M5.13 du sprint 3 (comptes admin) ne correspond pas au commit « M5.13: refonte » | Non résolu |
| 11 | Captures de la version en ligne (`vercel-*.png`) citées par la documentation mais absentes ; toutes les captures de la refonte sont en mode démo | Signalé en 8.1 |
| 12 | Noms complets des membres M2 à M5, établissement, encadrant, format de la soutenance : absents du dépôt | Marqués « à compléter » |
