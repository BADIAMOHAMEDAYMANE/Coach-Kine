# Plan — Appliquer le TP intégrateur MLOps à Coach-Kine

> **Proposition de M1 (2026-12-20)**, à valider en équipe. Tâches et identifiants provisoires : ils seront repris dans
> `sprint-4.md` à la revue du Sprint 3 (M1.22).

Le TP intégrateur du module « Déploiement des systèmes intelligents » (document du cours, rangé hors du dépôt) demande
une chaîne complète :
- **CI** : Ruff, Black, Pytest, SonarQube ;
- **CT** : entraînement et validation du modèle avec MLflow ;
- **validation des performances** avec JMeter ;
- **CD** vers Azure ;
- **CM** : surveillance avec Prometheus et Grafana ;
- **expériences** qui montrent que la chaîne bloque une mauvaise version.

Bilan du 2026-12-20 :
- **Appliquées**, parfois adaptées : parties 1, 3, 6 et 8.
- **Partielles** : parties 2, 4, 5 et 7.
- **Absentes** : la surveillance (parties 9 et 10) et les expériences (partie 11).

## Correspondance entre le TP et Coach-Kine

| Partie du TP | Chez nous aujourd'hui | Écart | Tâche |
|---|---|---|---|
| 1. Préparation | Un dossier par bloc ; `requirements.txt` séparés ; dépendances verrouillées avec empreintes (`infra/*.lock`) | — | — |
| 2. Entraînement, MLflow | `ai/training/*/train.py`, registre sur DagsHub, porte champion / challenger (`ai/training/gate.py`) | Entraînement lancé à la main, jamais par la CI | M1.35 |
| 3. API FastAPI | `backend/` : `/health`, `/docs`, analyse des vidéos en tâche de fond | Pas de `/metrics` | M4.24 |
| 4. Qualité, tests | Ruff et Pytest dans la CI ; SonarQube Cloud en analyse automatique (décision 0009) | Pas de Black, pas de couverture, Quality Gate non bloquante | M1.36 à M1.38, M5.20 |
| 5. Performance | Plan JMeter `infra/loadtest/coach-kine.jmx` (patients et kinés) | Lancé à la main, sans seuils automatiques | M1.34 |
| 6. Azure | VM et Docker Compose (décision 0010) ; exécuteur GitHub sur la VM (décision 0013) | — (adaptation) | — |
| 7. Pipeline GitHub Actions | `.github/workflows/ci.yml` : lint → contrats → frontend, backend, IA → déploiement | Pas de jobs `sonarqube`, `performance` ni `model` | M1.34, M1.35, M1.38 |
| 8. Exécution, smoke tests | Push sur `main` → déploiement → `check_connections` et `curl /health` | Le chargement des modèles n'est pas vérifié | M1.35 |
| 9. Prometheus | Rien | Toute la partie | M4.24, M1.31, M1.32 |
| 10. Grafana | Rien | Toute la partie | M1.33 |
| 11. Expériences | Jamais faites de façon méthodique | Toute la partie | M1.39 |

## Adaptations à défendre au rapport (ce ne sont pas des écarts)

- **VM au lieu d'App Service (décision 0010).** L'analyse vidéo a besoin de MediaPipe, de mémoire, d'un volume pour
  les vidéos et de PostgreSQL : une VM avec Docker Compose les réunit.
- **Exécuteur GitHub sur la VM au lieu d'OIDC (décision 0013).** C'est la VM qui va chercher les jobs chez GitHub :
  aucun port à ouvrir, aucun secret Azure dans GitHub.
- **Registre MLflow au lieu d'un fichier `model.joblib`.** Le modèle en ligne est la version `@production` du
  registre DagsHub. Une nouvelle version ne la remplace qu'après la porte champion / challenger : gain de F1 macro,
  fausses alertes, recul par personne. Cette porte est plus stricte que le seuil fixe de 90 % du TP.
- **Pas d'entraînement relancé à chaque push.** Les vidéos REHAB26 sont hors du dépôt (personnes filmées),
  l'extraction MediaPipe est longue, et une promotion se décide avec la porte et l'équipe. Le job `model` (M1.35)
  remplace la validation du modèle par la CI.
- **`ruff format` au lieu de Black (M1.36).** Ruff est déjà dans la CI, et son formateur suit les règles de Black.

## Tâches proposées

« Dépend de » : tâches à fusionner avant de livrer celle-ci. Chaque nouveau job devient un prérequis (`needs`) de
`deploy` : une version qui échoue n'est pas mise en ligne.

### Surveillance (parties 9 et 10)

| Fait | # | Tâche | Dépend de | Débloque |
|---|---|---|---|---|
| [x] | M4.24 | `GET /metrics` dans l'API avec `prometheus-fastapi-instrumentator` (requêtes, temps de réponse par route, mémoire du processus), plus deux métriques de l'analyse : `coach_analyses_total` (exercice, statut, modèle ou règles) et `coach_analysis_duration_seconds` (exercice) ; tests. M1 régénère `infra/backend-requirements.lock` dans la même PR | — | M1.32 |
| [x] | M1.31 | Décision 0016 « Surveillance » : Prometheus et Grafana sur la VM, ports liés à `127.0.0.1` (accès par tunnel SSH), `/metrics` refusé par Caddy (jamais public) ; durée de conservation et limites de mémoire fixées d'après M1.20 | M1.20 | M1.32 |
| [x] | M1.32 | Prometheus et Grafana dans `infra/docker-compose.prod.yml` : `infra/monitoring/prometheus.yml` (lecture de `backend:8000/metrics` toutes les 15 s), volumes `prometheus_data` et `grafana_data`, mot de passe admin de Grafana dans le `.env` de la VM, `infra/vm/check.sh` complété | M4.24, M1.31 | M1.33 |
| [x] | M1.33 | Tableau de bord et alertes Grafana provisionnés par fichiers (`infra/monitoring/grafana/`, voir ci-dessous) ; alerte « API indisponible » vérifiée en arrêtant le backend, hors démonstration | M1.32 | M1.39 |

Tableau de bord « Coach-Kine — Production » :
- disponibilité de l'API ;
- requêtes par seconde ;
- temps de réponse moyen et P95 par route ;
- taux d'erreurs 5xx ;
- analyses par exercice et par résultat ;
- durée d'analyse (P95) ;
- part des analyses faites par les règles ;
- mémoire du processus.

Alertes :

| Alerte | Condition | Durée |
|---|---|---|
| API indisponible | `up == 0` | 1 min |
| Latence élevée | P95 des routes de lecture au-dessus de 500 ms | 2 min |
| Erreurs serveur | Plus de 5 % de réponses 5xx | 2 min |
| Modèle non chargé (en plus du TP) | Une analyse faite par les règles alors que `AI_MODE=local` | dès la première |

La dernière alerte rend visible le retour silencieux aux règles constaté le 2026-12-20 (M1.19).

### Performance (partie 5)

| Fait | # | Tâche | Dépend de | Débloque |
|---|---|---|---|---|
| [x] | M1.34 | Script `infra/loadtest/check_results.py` et job `performance` (détail ci-dessous) ; `deploy` dépend du job | — | M1.39 |

- **Script.** `check_results.py` lit `results.jtl` et vérifie, pour chaque requête de lecture (`P2`, `P3`, `K2` à
  `K5`), un taux d'erreur ≤ 1 % et un P95 ≤ 500 ms. L'envoi (`P4`) et l'attente de l'analyse (`T1`) ont leurs propres
  seuils, fixés après un premier passage.
- **Job `performance`.**
  - L'API est lancée par `docker compose` en `AI_MODE=stub` avec `DEMO_MODE=1`.
  - La vidéo d'essai est générée par ffmpeg.
  - JMeter 5.6 tourne en ligne de commande : 5 patients, 1 kiné, 60 s.
  - Le rapport HTML est gardé en artefact.

### Modèle (parties 2, 7 et 8)

| Fait | # | Tâche | Dépend de | Débloque |
|---|---|---|---|---|
| [x] | M1.35 | Job `model` et même contrôle après le déploiement (détail ci-dessous) ; `deploy` dépend du job | — | M1.39 |

- **Job `model`.** Pour chaque exercice, la version `@production` se charge depuis DagsHub : la version doit être
  renseignée, sinon le modèle n'a pas été chargé. Son `f1_macro` doit atteindre un plancher fixé avec M2 et M3 (le squat
  `@1` est à 0,43). L'adresse du registre est une variable GitHub (`MLFLOW_TRACKING_URI`), lisible sans jeton.
- **Après le déploiement.** Le job `deploy` refait le même contrôle dans le conteneur quand `AI_MODE=local`. Un retour
  silencieux aux règles fait alors échouer le déploiement.

### Qualité (partie 4)

| Fait | # | Tâche | Dépend de | Débloque |
|---|---|---|---|---|
| [x] | M1.36 | Formatage : une PR « formatage seul » (`ruff format`, avec la longueur de ligne 120 déjà fixée), relue par chaque propriétaire ; puis `ruff format --check .` dans le job `lint` | — | M1.39 |
| [x] | M1.37 | Couverture des tests Python : `pytest-cov` dans les jobs `backend` et `ai`, rapports `coverage.xml` en artefacts | — | M1.38 |
| [x] | M5.20 | Couverture du frontend : `vitest run --coverage` (`@vitest/coverage-v8`), rapport `lcov` | — | M1.38 |
| [x] | M1.38 | SonarQube par la CI, en révisant la décision 0009 (détail ci-dessous) ; `deploy` dépend du job | M1.37 | M1.39 |

- **Job `sonarqube`.** L'analyse automatique est désactivée. Le job (`SonarSource/sonarqube-scan-action`, secret
  `SONAR_TOKEN`) lit les rapports de couverture et attend la Quality Gate (`sonar.qualitygate.wait=true`).
- **Effet.** Comme `deploy` en dépend, la Quality Gate bloque la mise en ligne, même sans protection de `main` (M1.30).
- **Seuils.** La Quality Gate par défaut, « Sonar way », demande au moins 80 % de couverture et au plus 3 % de
  duplication sur le nouveau code : ce sont les seuils du TP. À vérifier dans SonarQube Cloud.

### Validation de la chaîne (partie 11)

| Fait | # | Tâche | Dépend de | Débloque |
|---|---|---|---|---|
| [ ] | M1.39 | Expériences de la partie 11 sur une PR brouillon, jamais fusionnée (`exp/tp-partie-11`) : une modification par push, avec le lien du run noté dans le tableau ci-dessous ; captures pour le rapport | M1.33 à M1.36, M1.38 | — |

| Modification | Chez nous | Résultat attendu |
|---|---|---|
| Import inutilisé | Dans `backend/app/` | Échec de `lint` (Ruff) |
| Formatage seul modifié | Un fichier Python mal indenté | Échec de `lint` (`ruff format --check`) |
| Assertion fausse | Un test du backend | Échec de `backend` |
| Quality Gate non respectée | Code dupliqué ou non testé | Échec de `sonarqube` |
| Seuil F1 impossible | Plancher `f1_macro` à 0,99 | Échec de `model` |
| Seuil JMeter trop strict | P95 ≤ 1 ms | Échec de `performance` |
| Tout corrigé | Fusion sur `main` | `deploy`, puis vérifications en ligne |
| Nouveaux hyperparamètres | Challenger publié par M2 ou M3 | Porte champion / challenger, seulement si l'équipe décide une nouvelle promotion |
| Arrêt de l'application | `docker compose stop backend` sur la VM, hors démonstration | Alerte « API indisponible » |
| Requêtes de prédiction | Quelques vidéos envoyées depuis Vercel | Graphiques de Grafana qui bougent |

Le job `deploy` ne tourne jamais sur une pull request. Sur la PR d'essai, le blocage se lit donc dans les jobs en
échec ; la fusion finale sur `main` montre la chaîne complète jusqu'à la mise en ligne.

**Procédure pas à pas, fichiers de faute et tableau des résultats :**
[experiences-tp-partie-11.md](experiences-tp-partie-11.md). Une faute par push, et non une par commit : la première
faute arrêterait les jobs suivants.

## Ordre conseillé (Sprint 4, J25–J30)

1. **J25** : M4.24 (`/metrics`) et M1.35 (job `model`), courts et indépendants ; M1.31 dès que M1.20 est mesurée.
2. **J26–J27** : M1.32 et M1.33 (surveillance), puis M1.34 (performance).
3. **J28** : M1.36 à M1.38 et M5.20 (qualité).
4. **J29** : M1.39 (expériences et captures), avant la répétition de la soutenance.

**Si le temps manque**, garder M4.24, M1.31 à M1.34 et M1.39. Ce lot couvre les parties qui manquent entièrement
(5, 9, 10 et 11). Les tâches de qualité (M1.36 à M1.38) se défendent comme « en partie en place » : Ruff, Pytest et
SonarQube tournent déjà.

## À décider en équipe

- **Où tournent Prometheus et Grafana.** Proposé : sur la VM (M1.31). L'autre option, sur un portable comme dans le
  TP, oblige à rendre `/metrics` public.
- **Formatage de tout le dépôt en une PR (M1.36).** Elle touche les dossiers de chacun : il faut l'accord de tous les
  propriétaires.
- **SonarQube par la CI (M1.38).** On gagne la couverture et une Quality Gate qui bloque le déploiement, mais on perd
  l'analyse automatique. Avec 80 % de couverture exigée sur le nouveau code, chaque changement doit venir avec ses tests.
- **Plancher de `f1_macro` (M1.35).** À fixer avec M2 et M3, sans toucher aux modèles en production.

## Critère de fin

- Un push sur `main` enchaîne :
  1. `lint` (Ruff et formatage) ;
  2. contrats ;
  3. frontend, backend et IA, avec la couverture ;
  4. `sonarqube`, `performance` et `model` ;
  5. `deploy`, puis les vérifications en ligne (santé, modèles chargés).
- Grafana, sur la VM, montre le tableau de bord ; l'alerte « API indisponible » a été vue se déclencher.
- Le tableau des expériences de la partie 11 est rempli, avec le lien de chaque run.
