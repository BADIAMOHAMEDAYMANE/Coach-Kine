# Le projet en une page (à connaître par cœur)

**Coach-Kine** est une application web de rééducation à domicile. Le **patient** envoie la vidéo d'un exercice ; une **IA de vision par ordinateur** compte les répétitions, classe chacune en correcte ou incorrecte avec le type d'erreur, et affiche un message de correction. Le **kinésithérapeute** suit ses patients, commente et prescrit un programme. L'**administrateur** ne voit que des statistiques d'usage, **jamais** les vidéos ni les résultats.

**Périmètre :** deux exercices (`squat`, `arm_abduction`), vidéos téléversées (pas de temps réel), pas de modèle de langage. Projet Capstone IA de 30 jours, équipe de six.

![Architecture globale](../images/architecture.png)
*Architecture globale : frontend sur Vercel, API et IA sur une VM Azure, modèles sur DagsHub.*

## Chiffres clés (vérifiés au 21 décembre 2026)

| Élément | Valeur |
|---|---|
| Période de développement | 2 novembre – 20 décembre 2026 (historique analysé) |
| Blocs | frontend, backend, IA, contrats, infrastructure/qualité |
| Contrats | 8 (C1 à C8), figés à J2, 7 actifs (C6 en réserve) |
| Fiches de décision | 16 |
| Jobs de la CI | 10, dont 6 conditionnent le déploiement |
| Tests | backend 229 (journal), IA environ 290, frontend 165, infra 17 |
| IA, F1 macro sur personne jamais vue | squat 0,43 ; bras 0,44 ; objectif de 0,80 **non atteint** |
| En ligne depuis | 14 décembre 2026 ; vrais modèles depuis le 20 décembre |

## Les six rôles

| Membre | Rôle | Votre phrase d'accroche |
|---|---|---|
| M1 — Aymane | Chef de projet et plateforme de livraison | « Je pilote l'équipe et je livre le code jusqu'en ligne. » |
| M2 — Adil-Bouhoum | IA du squat et extraction de pose | « Je transforme une vidéo en squelette et je juge chaque squat. » |
| M3 — AchrafAbderrazik | IA du bras et module d'analyse | « Mon `analyze()` relie tout et ne plante jamais. » |
| M4 — younesmach04v2 | Backend et base de données | « Mon API reste en ligne quoi qu'il arrive à l'IA. » |
| M5 — Othmanno | Frontend et test utilisateur | « Le site marche sur un mode démo puis sur l'API réelle, sans réécriture. » |
| M6 — Ilias | Qualité, validation et surveillance | « Une version défaillante ne part pas en ligne, et la production reste visible. » |

## Le chemin d'une vidéo (à pouvoir raconter en 30 secondes)

1. Le patient envoie la vidéo **directement à l'API** (jamais via Next.js). 2. L'API contrôle (rôle, extension, 50 Mo, 60 s), range le fichier, répond tout de suite « en attente ». 3. En tâche de fond, `analyze()` extrait le squelette (MediaPipe), vérifie qu'une personne est visible, compte les répétitions et classe chacune. 4. Le résultat (format C4, **codes d'erreur** seulement) est enregistré. 5. Le navigateur interroge l'API toutes les 5 s, puis affiche le résultat ; le texte vient du catalogue C5.

## Vocabulaire minimal

| Terme | Sens |
|---|---|
| **Contrat (C1–C8)** | Format d'échange entre blocs, écrit et figé à J2 ; modifié seulement par une PR « contrat » |
| **Stub** | Simulation d'un composant (`ai/stub.py` renvoie l'exemple officiel de C4) : personne n'attend personne |
| **C4** | Format de sortie de l'IA (`AnalysisResult`, `Repetition`) |
| **C5** | Catalogue des codes d'erreur et des messages |
| **`AI_MODE`** | `stub` ou `local`, lu par le backend ; la VM est en `local` depuis le 20/12 |
| **REHAB26** | Jeu de données public de gestes de rééducation (5 personnes) |
| **F1 macro** | Moyenne des F1 par type d'erreur |
| **Champion / challenger** | Un nouveau modèle ne devient `production` que s'il passe la porte (`gate.py`) |
| **Quality Gate** | Seuils de SonarQube (≥ 80 % de couverture et ≤ 3 % de duplication sur le nouveau code) |
| **P95** | Temps de réponse sous lequel se trouvent 95 % des requêtes |
| **NaN** | « Pas de valeur » : une image sans personne est en NaN, **jamais** en 0 |

> **Règle d'or devant le jury :** dire ce qui est fait, ce qui n'est pas fait, et ne jamais inventer. « C'est une limite connue, voici pourquoi et ce que nous ferions » est toujours meilleur qu'une réponse improvisée.


# Votre partie en détail

Les sections suivantes sont numérotées de 1 à 13. Elles sont tirées du code et des journaux du dépôt ; ce qui n'y est pas confirmé est signalé comme tel.

# Fiche M6 — Qualité, validation et surveillance (MLOps)

Fiche de préparation à la soutenance, rédigée à partir de l'état du dépôt au 2026-12-21 (branche `m5/email-sans-regex`, `origin/main` à la PR n° 106). Chaque affirmation renvoie à un fichier ou à un journal ; ce qui n'y figure pas est signalé « non confirmé dans le dépôt ».

Point de méthode : le dépôt ne contient aucun commit du membre M6. Les composants décrits ci-dessous ont été construits par M1 avant l'arrivée de M6 (journaux `docs/journal/M1.md`). Cette fiche est donc écrite à la voix neutre : M6 en reprend la responsabilité et doit savoir les expliquer et les exploiter. Le rôle « M6 » n'apparaît ni dans `docs/CONTEXT.md` (5 rôles) ni dans `.github/CODEOWNERS` : sa création est non confirmée dans le dépôt.

# 1. Rôle et périmètre

**Intitulé** : qualité, validation et surveillance (MLOps). Trois temps :

1. **Qualité, avant la fusion et la mise en ligne** : job `lint` (Ruff), tests avec couverture (pytest-cov pour le Python, Vitest pour le frontend), analyse SonarQube Cloud et sa Quality Gate.
2. **Validation, avant la mise en ligne** : job `model` (les modèles `@production` du registre MLflow se chargent-ils, sont-ils assez bons ?) et job `performance` (test de charge JMeter avec seuils d'erreurs et de latence).
3. **Surveillance, après la mise en ligne** : l'API expose `/metrics`, Prometheus collecte, Grafana affiche et évalue quatre alertes.

S'y ajoute la **validation de la chaîne elle-même** : le plan du TP intégrateur (`docs/sprints/plan-tp-integrateur.md`) et la procédure des expériences de la partie 11 (`docs/sprints/experiences-tp-partie-11.md`, dossier `docs/sprints/experiences-tp/`), qui introduisent une faute à la fois pour montrer que la chaîne la bloque.

**Responsabilités reprises par M6** : justifier chaque seuil, lire un échec de CI et en trouver la cause, ouvrir Grafana (tunnel SSH) et interpréter tableau de bord et alertes, mener les expériences restantes de la partie 11, tenir la liste des écarts (section 8).

**Hors périmètre** (reste à M1) : déploiement, VM Azure, Docker Compose, Caddy, sauvegardes. Le job `deploy` n'est cité que pour ce qui le bloque.

**Frontières** :
- `/metrics` est une route de l'API : propriété de M4 (`backend/app/metrics.py`, tâche M4.24).
- La porte champion / challenger (`ai/training/gate.py`, décision 0015) appartient à M2 et M3 (`CODEOWNERS`).
- Les tests du frontend (M5.20) appartiennent à M5 ; le seuil de couverture qui les juge relève de la chaîne.
- Le plancher de `f1_macro` du job `model` est « à fixer avec M2 et M3 » (plan, « À décider en équipe ») : il est provisoire.

# 2. Fichiers et composants

| Chemin | Rôle | Points clés |
|---|---|---|
| `.github/workflows/ci.yml` | Pipeline GitHub Actions, 10 jobs | `lint`, `contracts`, `frontend`, `backend`, `ai`, `model`, `performance`, `sonarqube`, `journal`, `deploy` ; `needs` en étapes ; `concurrency` : une PR annule son run précédent, `main` va au bout |
| Job `lint` | Style Python | `ruff==0.17.5` (binaire seul) puis `ruff check .` ; règles `E, F, I, B, UP`, ligne 120 (`pyproject.toml`). `ruff format --check` **absent de `main`** (M1.36) |
| Jobs `backend` et `ai` | Tests Python et couverture | `pytest-cov==7.1.0`, `pytest==9.2.0` ; rapports `coverage-backend.xml` et `coverage-ai.xml` ; `ai` lance `ai/tests` et `infra/tests` ; dépendances avec `--require-hashes` |
| Job `frontend` | Types, Vitest, couverture, build | `npm test -- --coverage` si `@vitest/coverage-v8` est installé (c'est le cas depuis M5.20, PR n° 105) ; `lcov.info` en artefact |
| Job `sonarqube` + `sonar-project.properties` | Analyse et Quality Gate | `needs: [frontend, backend, ai]` ; action `sonarqube-scan-action` v9.0.0 fixée par commit ; secret `SONAR_TOKEN` ; `sonar.qualitygate.wait=true`, délai 300 s ; `sonar.coverage.exclusions` (carnets, `contracts.ts` généré, configs) |
| `docs/decisions/0009-analyse-qualite-sonarqube.md` | Décision SonarQube + « Révision » du 2026-12-20 | Analyse automatique remplacée par l'analyse par la CI (couverture) ; première analyse refusée à 65,1 % |
| Job `model` + `infra/ci/check_models.py` | Validation des modèles de production | `needs: contracts` ; modèle `@production` chargé comme dans l'API et `f1_macro` ≥ `MIN_F1_MACRO` (0,40) ; adresse du registre = variable du dépôt, pas un secret |
| `infra/tests/test_check_models.py` | Tests du script | 7 fonctions, 8 cas (paramétrage) |
| Job `performance` | Test de charge | `needs: [backend, ai]` ; `main` toujours, PR seulement avec l'étiquette `performance` ; JMeter 5.6.3 (SHA-512 vérifié), 5 patients, 1 kiné, 60 s |
| `infra/loadtest/coach-kine.jmx`, `README.md` | Plan JMeter et mode d'emploi | Parcours patient (`P1` à `P6`, `T1`) et kiné (`K1` à `K6`) ; connexion une fois par utilisateur virtuel (bcrypt) ; refuse toute cible autre que `localhost` sans `allow_remote=1` |
| `infra/loadtest/check_results.py` + `infra/tests/test_check_results.py` | Seuils lus dans `results.jtl` | Erreurs ≤ 1 % par requête ; P95 ≤ 500 ms pour `P2, P3, P5, K2 à K6` ; 9 tests |
| `backend/app/metrics.py`, `backend/tests/test_metrics.py` (M4) | `GET /metrics` | `prometheus-fastapi-instrumentator` ; registre par application ; `coach_analyses_total{exercise,status,source}`, `coach_analysis_duration_seconds{exercise}` ; hors OpenAPI (C2 inchangé) ; 9 fonctions de test |
| `infra/monitoring/prometheus.yml` | Collecte | 15 s ; cibles `backend:8000/metrics` et `localhost:9090` |
| `infra/monitoring/grafana/provisioning/{datasources,dashboards,alerting}/` | Provisionnement | Source `uid: prometheus` ; `allowUiUpdates: false` (modification dans l'interface perdue au redémarrage) ; 4 alertes, évaluation chaque minute, aucune notification |
| `infra/monitoring/grafana/dashboards/coach-kine.json` | Tableau « Coach-Kine — Production » | 14 panneaux ; actualisation 30 s, fenêtre 6 h |
| `infra/docker-compose.prod.yml`, `infra/Caddyfile` (M1) | Services Prometheus v3.17.0 et Grafana 13.3.3 ; refus de `/metrics` | Ports `127.0.0.1:9090` et `:3001` ; 512 Mo chacun ; 15 jours et 2 Go ; Caddy répond 404 à `/metrics` |
| `docs/decisions/0016-surveillance-prometheus-grafana.md` | Décision de surveillance | Statut « Proposée » ; alternatives écartées ; limites assumées |
| `docs/sprints/plan-tp-integrateur.md`, `experiences-tp-partie-11.md`, `experiences-tp/*.txt` | Plan du TP et expériences | 6 expériences en CI, 3 en ligne ou en local ; tableau « Résultats » **vide** |
| `ai/training/gate.py` (M2 et M3) | Porte champion / challenger | +0,02 de F1 macro minimum, +0,02 de fausses alertes maximum, recul > 0,05 pour au plus 1 personne ; modèle ≤ 100 Mo |

# 3. Architecture et fonctionnement

## 3.1 La chaîne d'intégration continue

Déclencheurs : push sur `main`, pull request (ouverte, mise à jour, rouverte, étiquetée) ou bouton « Run workflow ». L'ordre vient des `needs` :

```
Étape 1  lint (Ruff)            journal (PR seulement, en parallèle, ne bloque rien)
            |
Étape 2  contracts                                         needs: lint
            |
Étape 3  +-- frontend (types, Vitest + couverture, build)  needs: contracts
         +-- backend  (pytest + couverture)                needs: contracts
         +-- ai       (pytest ai + infra, couverture)      needs: contracts
         +-- model    (modèles @production)                needs: contracts
         +-- performance (JMeter)                          needs: backend, ai
         +-- sonarqube (analyse + Quality Gate)            needs: frontend, backend, ai
            |
Étape 4  deploy (exécuteur sur la VM)
         needs: frontend, backend, ai, model, performance, sonarqube
         seulement si main ET (push OU workflow_dispatch)
```

**Ce qui bloque `deploy`** : l'échec ou l'absence d'un des six jobs de son `needs`. `lint` et `contracts` étant des prérequis transitifs, un échec de Ruff arrête tout (« échouer tôt », décision du 2026-11-28 pour économiser les 2 000 minutes mensuelles du dépôt privé). `journal` n'est pas un prérequis : il est ignoré sur un push.

- **`deploy` ne tourne jamais sur une PR** : le blocage s'y lit dans les jobs en échec.
- **La chaîne bloque la mise en ligne, pas la fusion.** `main` n'est pas protégée : GitHub n'applique pas les règles sur un dépôt privé de compte gratuit (journal M1 du 2026-11-14, tâche M1.30 reportée, en-tête de `CODEOWNERS`). Le job `sonarqube` compense : refusé, le déploiement n'a pas lieu (commentaire de `ci.yml`).
- Dans `deploy`, si `AI_MODE=local`, `check_models.py` est rejoué dans le conteneur de l'API ; un retour silencieux aux règles fait alors échouer le déploiement.

## 3.2 Seuils exacts

| Contrôle | Seuil | Source |
|---|---|---|
| Ruff | aucune alerte ; Ruff 0.17.5 ; `E, F, I, B, UP` ; ligne 120 | `pyproject.toml`, `ci.yml` |
| Quality Gate « Sonar way », nouveau code | couverture ≥ 80 %, duplication ≤ 3 %, aucune nouvelle alerte, points sensibles revus ; couverture et duplication ignorées sous 20 lignes | décision 0009 « Révision » (à vérifier dans l'interface, dit le plan) |
| Attente de la Quality Gate | 300 s | `sonar-project.properties` |
| Job `model` | se charge ; `f1_macro` ≥ 0,40 (squat et bras) ; métrique présente | `check_models.py` |
| Test de charge | erreurs ≤ 1 % par requête ; P95 ≤ 500 ms (`P2, P3, P5, K2 à K6`) ; 5 patients, 1 kiné, montée 10 s, 60 s, `AI_MODE=stub` | `ci.yml`, `check_results.py` |
| Alerte « API indisponible » | `up{job="coach-kine-api"} < 1` pendant 1 min ; absence de donnée = alerte | `coach-kine.yml` |
| Alerte « Latence élevée » | P95 des `GET` > 0,5 s (fenêtre 5 min) pendant 2 min | idem |
| Alerte « Erreurs serveur » | > 5 % de réponses 5xx (fenêtre 5 min) pendant 2 min | idem |
| Alerte « Modèle non chargé » | `increase(coach_analyses_total{source="rules"}[15m]) > 0`, dès la première | idem |

Précision : le plan du TP cite `P2, P3, K2 à K5` ; le code de `check_results.py` ajoute `P5` et `K6`. Le code fait foi.

## 3.3 La chaîne de surveillance

```
Client (Vercel) --HTTPS--> Caddy --> backend:8000 (FastAPI)
                             |            |
                 /metrics -> 404          +-- /metrics (hors OpenAPI)
                 (jamais public)          |     http_requests_total, http_request_duration_seconds (par route)
                                          |     process_resident_memory_bytes
                                          |     coach_analyses_total{exercise,status,source}
                                          |     coach_analysis_duration_seconds{exercise}
                                          v
                         Prometheus (réseau interne Docker, lit toutes les 15 s, 127.0.0.1:9090)
                                          v
                         Grafana (127.0.0.1:3001, tunnel SSH)
                               |  tableau de bord (14 panneaux)
                               +-- 4 règles d'alerte (chaque minute, dans Alerting)
```

1. **API** : `prometheus-fastapi-instrumentator` mesure chaque requête par route (codes regroupés `2xx/4xx/5xx`, adresses inconnues ignorées). `AnalysisRunner.run` compte chaque analyse avec la **source** : `model` si le résultat porte un `model_version`, `rules` sinon, `none` si l'analyse échoue.
2. **Caddy** répond 404 à `/metrics` de l'extérieur ; Prometheus joint `backend:8000` par le réseau interne.
3. **Prometheus** lit toutes les 15 s, conserve 15 jours (2 Go).
4. **Grafana**, provisionné par fichiers, charge source, tableau de bord et alertes ; accès par tunnel SSH (`infra/README.md`, « Surveillance »).
5. **Alertes** : lisibles dans Alerting → Alert rules, dossier Coach-Kine. **Aucune notification n'est envoyée** (décision 0016 : pas de serveur de messagerie).

`infra/vm/check.sh` (M1) vérifie que Prometheus lit l'API et que `/metrics` répond 404 depuis l'extérieur.

## 3.4 Lien avec la porte champion / challenger

La porte (décision 0015, `gate.py`) agit à la **promotion** : un challenger ne remplace le champion que s'il gagne au moins 0,02 de F1 macro, sans plus de 0,02 de fausses alertes en plus et sans recul net pour plus d'une personne. Le job `model` agit **après** : il vérifie que le modèle déjà en production se charge et dépasse un plancher absolu. La porte empêche une régression relative ; le job détecte une panne ou une dérive absolue (alias déplacé, registre injoignable, métrique manquante).


![Chaîne CI/CD : ce qui bloque la mise en ligne](../images/cicd.png)
*Chaîne CI/CD : ce qui bloque la mise en ligne*

![Chaîne de surveillance sur la VM](../images/surveillance.png)
*Chaîne de surveillance sur la VM*

# 4. Technologies et justification des choix

Les justifications viennent des décisions 0009 et 0016, du plan et des commentaires de code ; le reste est signalé.

- **Ruff.** *Rôle* : première étape, attrape import inutilisé (F401), ordre des imports, bugs probables ; version fixée après une alerte SonarQube (M1.28). *Pourquoi* : déjà en place, un outil pour le lint et le formatage ; « son formateur suit les règles de Black » (plan). *Écarté* : Black, que demande le TP, remplacé par `ruff format` (M1.36, non fusionné).
- **pytest-cov.** *Rôle* : mesure la couverture de `backend` et `ai` (+ `infra`) et produit un XML lu par SonarQube. *Pourquoi* : l'analyse automatique de SonarQube ne mesure pas la couverture (décision 0009). *Alternative* : aucune consignée pour l'outil Python (non confirmé). Frontend : Vitest avec `@vitest/coverage-v8`.
- **SonarQube Cloud.** *Rôle* : failles de sécurité, fiabilité, bibliothèques vulnérables, et Quality Gate qui bloque `deploy`. *Pourquoi* : budget nul, pas de serveur permanent (0009) ; analyse par la CI le 2026-12-20 pour la couverture. *Écartés (0009)* : SonarQube auto-hébergé (serveur allumé en permanence) ; analyse automatique seule (pas de couverture, incompatible avec l'analyse par la CI sur un même projet).
- **JMeter.** *Rôle* : rejoue des parcours patient et kiné contre l'API lancée par `docker compose` ; `check_results.py` juge. *Pourquoi* : outil demandé par le TP (partie 5), plan versionné, exécutable sans interface, rapport HTML. *Alternative* : aucune consignée (non confirmé).
- **MLflow (lecture du registre DagsHub).** *Rôle* : source de vérité du modèle en ligne ; `check_models.py` lit l'alias `@production` (conventions C8 : `squat-classifier`, `arm-abduction-classifier`) et le `f1_macro` de l'essai d'origine. *Pourquoi* : « registre MLflow au lieu d'un fichier `model.joblib` » (plan) ; lisible sans jeton. *Écarté* : entraîner à chaque push (question 2, section 9).
- **Prometheus.** *Rôle* : lit `/metrics` toutes les 15 s sur le réseau Docker. *Pourquoi* : demandé par le TP, sur la VM existante. *Écartés (0016)* : Prometheus sur un poste (`/metrics` public, surveillance arrêtée avec le poste), Azure Monitor (facturé, propre à Azure), Grafana Cloud (compte et jeton de plus, métriques hors de la VM).
- **Grafana.** *Rôle* : tableau de bord et alertes décrits par fichiers versionnés. *Pourquoi* : demandé par le TP ; configuration reproductible. *Écarté (0016)* : ouvrir son port sur Internet ; tunnel SSH à la place.
- **prometheus-fastapi-instrumentator (8.1.1, journal M4).** *Rôle* : fournit `http_requests_total` et `http_request_duration_seconds` par route sans code répété. *Pourquoi* : retenu par le plan et la décision 0016 ; l'alternative d'un middleware écrit à la main n'est pas discutée (non confirmé). Choix de M4 : un registre par application, car les tests en créent plusieurs par processus.

# 5. Scénarios concrets

## Scénario 1 : une PR fait baisser la couverture

Plus de 20 lignes de logique sont ajoutées sans test. `backend`, `ai` et `frontend` passent (les tests existants réussissent), mais `sonarqube` calcule la couverture du **nouveau code** et attend la Quality Gate : moins de 80 %, le job échoue (`sonar.qualitygate.wait=true`) et `deploy` ne part pas. Sur `main`, la version analysée est le SHA du commit, donc la gate juge ce que la fusion apporte. C'est l'expérience 4 de la partie 11 (`4-code-sans-tests.py.txt`) et, en vrai, l'incident du 2026-12-20 (section 6). Réponse : ajouter les tests ; seul le code que la CI ne peut pas exécuter (carnets Jupyter, entraînements qui exigent REHAB26) est exclu de la couverture, avec sa raison (0009).

## Scénario 2 : un modèle de production n'est plus chargé

Registre injoignable, alias déplacé ou modèle illisible : `production_model` renvoie `(None, None)` et l'IA applique ses règles ; l'analyse réussit, sans `model_version`. Quatre filets :
1. le job `model` échoue avant le déploiement (« ne se charge pas : l'IA appliquerait ses règles ») ;
2. le contrôle rejoué après le déploiement (si `AI_MODE=local`) fait échouer `deploy` ;
3. `coach_analyses_total{source="rules"}` augmente et l'alerte « Modèle non chargé » passe *Firing* dès la première analyse ;
4. à la main : `docker compose -f infra/docker-compose.prod.yml --env-file .env exec -T backend python - < infra/ci/check_models.py` (commande de l'annotation de l'alerte).

C'est l'incident du 2026-12-20 : la VM tournait en `AI_MODE=stub` et renvoyait l'exemple fixe de C4 sans que personne le voie (journal M1, M1.19 ; décision 0016).

## Scénario 3 : la latence P95 dépasse le seuil

*En CI* : `check_results.py` calcule le 95e centile par rang de chaque requête courte et sort en code 1 au-delà de 500 ms ; le résumé du job donne la requête fautive (« P95 812 ms > 500 ms », format du script), l'artefact `performance` contient le rapport HTML. Expérience 6 : `--max-p95-ms 1` doit faire échouer le job. *En ligne* : l'alerte « Latence élevée » passe *Pending* puis *Firing* ; le panneau « Temps de réponse P95, par route » désigne la route. L'annotation rappelle qu'une analyse en cours occupe le processeur de la VM (2 vCPU, décision 0010). Seuls les `GET` comptent : l'envoi d'une vidéo (jusqu'à 50 Mo) est lent par nature (commentaire de la règle).

## Scénario 4 : l'alerte « API indisponible »

Le backend s'arrête. Prometheus ne lit plus `/metrics`, `up` passe à 0 ; la règle (`up < 1`, `for: 1m`, `noDataState: Alerting`) passe *Pending* puis *Firing*, et le panneau « Disponibilité » à DOWN. Constaté en local le 2026-12-20 (journal M1) : *Pending* à 1 minute, *Firing* à 2 minutes, retour à la normale 1 minute après la relance. Limites : aucune notification ; une VM arrêtée la nuit ne surveille rien (arrêt automatique à 23:00 UTC, décision 0010).

## Scénario 5 : les expériences de la partie 11

PR brouillon `exp/tp-partie-11` jamais fusionnée, **une faute par push** (une faute par commit arrêterait les jobs suivants) :

| N° | Faute | Résultat attendu |
|---|---|---|
| 1 | Import inutilisé dans `backend/app/` | `lint` échoue (F401) ; les autres jobs sautés |
| 2 | Fichier mal mis en forme | `lint` échoue à `ruff format --check` (n'existe pas encore sur `main`) |
| 3 | Test faux (`1 + 1 == 3`) | `backend` échoue ; `sonarqube` et `performance` sautés |
| 4 | Code sans tests | `sonarqube` : Quality Gate refusée |
| 5 | Plancher F1 à 0,99 | `model` : « ÉCHEC squat : squat-classifier@1 : f1_macro 0.429 sous le plancher 0.99 » |
| 6 | P95 ≤ 1 ms (étiquette `performance`) | `performance` échoue |
| 7 | `docker compose stop backend` sur la VM | alerte « API indisponible » |
| 8 | 2 ou 3 vidéos envoyées depuis Vercel | « Analyses (24 h) » augmente, source `model` |
| 9 | `MLFLOW_TRACKING_URI` faux, en local | analyse par les règles, alerte « Modèle non chargé » |

À la fin : fermer la PR, puis montrer le dernier run de `main` jusqu'à `deploy`. **État réel (mise à jour du 2026-12-21)** : M1 a joué les expériences 1, 3, 4, 5 et 6 le 2026-12-21 sur la PR d'essai ; le job attendu a échoué à chaque fois, `deploy` n'est pas parti, et le tableau « Résultats » porte les liens des runs (journal M1). M1.39 reste non cochée : l'expérience 2 attend la fusion de M1.36, les expériences 7 et 8 (Grafana, sur la VM) ne sont pas faites et la 9 est facultative. Côté surveillance, seules des vérifications locales existent (journal M1, 2026-12-20).

# 6. Difficultés rencontrées et solutions

| Date | Difficulté | Solution | Source |
|---|---|---|---|
| 2026-11-09 | Premier bilan SonarQube : 15 alertes (sécurité C, fiabilité D) | Triage par propriétaire, tâches au Sprint 1 | décision 0009 |
| 2026-11-14 | Alertes sur `ci.yml` (Ruff non fixé, `npm ci` sans `--ignore-scripts`) ; 2 bibliothèques à risque | Ruff 0.17.5 binaire seul, `--ignore-scripts` ; 6 alertes justifiées et 2 bibliothèques « Accepted » avec commentaire ; **0 alerte ouverte** sur `main` | journal M1 (M1.26 à M1.28) |
| 2026-11-14 | Protection de `main` sans effet (dépôt privé gratuit) | M1.30 reportée ; case SonarQube du modèle de PR ; compensation par `deploy` → `sonarqube` (2026-12-20) | journal M1, 0009 |
| 2026-11-24 | Fin de l'essai Team : analyses en échec en moins d'une seconde | Offre Free (50 000 lignes, 19 942 utilisées) | décision 0009 |
| 2026-11-27 | Premier essai JMeter : toutes les analyses en échec | Stub de l'IA corrigé dans l'image ; essai du 2026-12-20 : 0 erreur | journal M1, `loadtest/README.md` |
| 2026-12-20 | **Retour silencieux aux règles**, découvert par hasard : VM en `AI_MODE=stub`, exemple fixe de C4 | `AI_MODE=local` (M1.19), puis job `model`, contrôle après déploiement, alerte « Modèle non chargé » | journal M1, 0016 |
| 2026-12-20 | Alertes de sécurité SonarQube sur `check_results.py` et `performance` | Fichier de résultats fixe (règle `pythonsecurity:S8707`) ; JMeter en HTTPS avec SHA-512 vérifié | commits `319fc18`, `5252e84` |
| 2026-12-20 | **Première analyse SonarQube de `main` refusée** : couverture du nouveau code 65,1 % pour 80 % | Aucune version analysée avant, donc tout le dépôt était « nouveau » ; `frontend` à 0 % (1 389 lignes, pas de LCOV avant M5.20). Rien contourné : ni gate ni seuil ; une fusion sans code à couvrir, puis M5.20 | décision 0009, journal M1 |
| 2026-12-20 | Expression régulière de validation d'e-mail du frontend signalée (Security Rating C sur la PR n° 102) | Fonction `isEmail`, même règle que le contrat (PR n° 106) | journal M5, commit `03a6b8d` |
| 2026-12-21 | **`/metrics` public** après la mise en ligne : `check.sh` voit 200 au lieu de 404 | Caddyfile monté dans le conteneur : `rsync` le remplace, `up -d` ne recrée pas caddy. `deploy` compare l'empreinte avant et après la copie et recrée caddy si elle change ; correction immédiate à la main (PR n° 104) | journal M1, `ci.yml` |

Non confirmé : après la correction, le journal laisse « vérifier `/metrics` en 404 » comme prochaine étape. Inférence : « déploiement de la surveillance » (entrée du 2026-12-21) suppose que le run de `main` suivant la note de la décision 0009 est allé jusqu'à `deploy`, sans que le journal le dise.

# 7. Tests, vérifications et résultats

**Tests des scripts de la chaîne (lancés pour cette fiche).** `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=contracts:. python -m pytest infra/tests -q -p no:cacheprovider`, avec le Python déjà disponible (3.12.16) : **17 passed in 2.61s** (8 cas pour `test_check_models.py`, 9 pour `test_check_results.py`). Ces tests tournent aussi dans le job `ai` de la CI, ce qui permet à SonarQube de compter leur couverture (commit `cd2d3e1`).

**Lint (lancé pour cette fiche).** `ruff check .` : « All checks passed! » (Ruff 0.17.7 local ; la CI fixe 0.17.5). `ruff format --check .` : « 63 files would be reformatted, 155 files already formatted ». C'est l'écart que M1.36 doit résorber : la branche locale `m1/M1.36-ruff-format` modifie 64 fichiers et ajoute `ruff format --check --diff .` au job `lint`, mais elle n'est ni poussée ni fusionnée.

**Résultats cités par les journaux (non rejoués)** :
- Couverture : backend 97 %, IA 97 % (journal M1, M1.37) ; frontend 39,4 % en local, 147 tests Vitest (journal M5). Mesures SonarQube du 2026-12-20 : `ai` 89,4 %, `backend` 97,8 %, `infra` 95,5 %.
- Modèles : essai sur le vrai registre, 2 modèles « ok » ; `f1_macro` des `@1` : squat 0,429, bras 0,442.
- Performance : essai local du 2026-12-20 (stub, SQLite, 3 patients, 1 kiné, 30 s) : 90 requêtes, 0 erreur, P95 de 8 à 16 ms, `T1` à 1,1 s. **Aucun chiffre du run JMeter de la CI sur GitHub n'est consigné** (non confirmé).
- Surveillance (essai en Docker, profil `monitoring`, `AI_MODE=stub`, journal M1) : cible UP ; Grafana 13.3.3 charge source, tableau et 4 alertes sans erreur ; 2 vidéos donnent `coach_analyses_total{source="model"} 2` ; alerte « API indisponible » *Pending* à 1 min, *Firing* à 2 min ; Compose de la VM refuse de démarrer sans `GRAFANA_ADMIN_PASSWORD`.

**Non fait ou non confirmé** :
- Expériences de la partie 11 : 1, 3, 4, 5 et 6 faites le 2026-12-21 par M1 ; 2 (mise en forme), 7 et 8 (Grafana) non faites ; 9 facultative.
- M1.20 (temps d'analyse et mémoire sur la VM, avec M2 et M3) : non cochée dans `sprint-3.md`, rien dans la décision 0010. Les 512 Mo de Prometheus et Grafana sont donc « à revoir avec la mesure de M1.20 » (0016).
- `check_models.py` contre le registre réel : non relancé ici ; état de la Quality Gate dans l'interface SonarQube : non consulté.

# 8. Limites et perspectives

1. **La Quality Gate ne protège pas `main`.** Protection de branche inopérante sur dépôt privé gratuit (M1.30 reportée ; pistes : GitHub Pro via le Student Developer Pack, ou dépôt public). La chaîne bloque le **déploiement**, pas la **fusion**. Le nom du contrôle à exiger (`SonarCloud Code Analysis`, décision 0009) date de l'analyse automatique : à revoir.
2. **`ruff format --check` n'est pas dans le `lint` de `main`.** La PR de formatage (M1.36) touche 64 fichiers et demande l'accord des propriétaires (M2, M3, M4). Sans elle, l'expérience 2 n'a pas de sens.
3. **Plancher de F1 provisoire.** 0,40, un peu sous les versions `@1` ; à confirmer avec M2 et M3. Il détecte une panne ou une grosse dérive, pas la qualité clinique (F1 macro de 0,43 à 0,44, mesuré sur 5 personnes, décision 0015).
4. **Le test de charge ne mesure pas l'IA.** `AI_MODE=stub`, machine GitHub (pas la VM Azure), 1 kiné et 2 patients de démonstration partagés par tous les utilisateurs virtuels. M1.20 reste à faire.
5. **Pas de seuil de P95 pour `P4` et `T1`.** Le plan prévoyait de les fixer « après un premier passage » ; `ci.yml` ne passe que `--max-error-rate` et `--max-p95-ms`.
6. **Surveillance sans notification ni mémoire longue.** Alertes visibles seulement dans Grafana ; compteurs remis à zéro à chaque redémarrage de l'API ; VM éteinte la nuit ; VM Spot interruptible ; décision 0016 au statut « Proposée ».
7. **Pas d'entraînement relancé par la CI** : le « CT » du TP est remplacé par la porte et le job `model` (adaptation défendue, section 9).
8. **Minutes d'Actions limitées** (2 000 par mois) : d'où l'étiquette `performance` sur les PR.
9. **Plan non tenu à jour** : `plan-tp-integrateur.md` montre M4.24 et M5.20 non cochées alors que les PR n° 101 et n° 105 sont fusionnées.

Perspectives : fusionner M1.36 puis exiger `ruff format --check` ; protéger `main` si le compte passe en Pro ; brancher une notification sur les alertes ; mesurer le temps d'analyse réel (M1.20) puis fixer des seuils pour `P4` et `T1` ; jouer les expériences restantes de la partie 11 (2, 7, 8, 9 facultative) ; confirmer le plancher F1 avec M2 et M3.

# 9. Questions probables du jury et réponses

**1. Quelle est la différence entre CI, CD, CT et CM dans votre projet ?**

La CI est `lint`, les tests avec couverture et `sonarqube` dans `ci.yml`. La CD est le job `deploy`, qui met la VM à jour par un exécuteur GitHub installé dessus (décision 0013). Le CT est partiel : M2 et M3 lancent les entraînements à la main et une porte champion / challenger décide de la promotion ; la CI ne réentraîne pas. La CM est la chaîne `/metrics`, Prometheus, Grafana et ses alertes. Je présente le CT comme une adaptation, pas comme une reproduction du TP.

**2. Pourquoi ne pas réentraîner le modèle à chaque push ?**

Le plan donne trois raisons : les vidéos REHAB26 sont hors du dépôt car elles montrent des personnes filmées, l'extraction MediaPipe est longue, et une promotion se décide avec la porte et l'équipe. À la place, le job `model` valide que le modèle en production se charge et dépasse un plancher. Le registre DagsHub joue le rôle du fichier `model.joblib` du TP.

**3. Que fait le job `model`, et pourquoi un plancher à 0,40 ?**

Pour chaque exercice, il charge la version `@production` comme l'API, lit le `f1_macro` de l'essai qui l'a produite et vérifie qu'il atteint le plancher. 0,40 est un peu sous les versions actuelles (0,429 et 0,442) : il détecte une panne ou une grosse dérive, pas une amélioration. Il est provisoire, à confirmer avec M2 et M3. La comparaison fine entre versions relève de la porte champion / challenger.

**4. Pourquoi le P95 plutôt que la moyenne ?**

La moyenne masque les requêtes lentes : si 5 % des utilisateurs attendent plusieurs secondes, elle reste correcte. Le P95 est la valeur sous laquelle se trouvent 95 % des temps ; `check_results.py` le calcule par rang, comme le TP. Le même seuil sert en CI (500 ms sur les requêtes courtes) et dans l'alerte Grafana (P95 des `GET` au-dessus de 0,5 s pendant 2 minutes). Le tableau de bord montre aussi la moyenne par route.

**5. Pourquoi 80 % de couverture, et sur quoi ?**

C'est le seuil de la Quality Gate par défaut de SonarQube (« Sonar way ») et celui du TP. Il s'applique au **nouveau code**, pas à tout le dépôt, et il est ignoré sous 20 lignes de nouveau code. Les mesures sont de 97 % pour le backend et l'IA, et de 39,4 % pour le frontend avant ajout de tests (journaux M1 et M5). Ce qu'aucun test ne peut exécuter, comme les carnets Jupyter, est exclu explicitement avec sa raison.

**6. Pourquoi SonarQube par la CI plutôt que l'analyse automatique ?**

L'analyse automatique ne mesure pas la couverture et ne peut pas bloquer un déploiement. Avec le job `sonarqube`, `deploy` en dépend : une gate refusée empêche la mise en ligne, même sans protection de `main`. Les deux méthodes ne cohabitent pas sur un projet, donc l'analyse automatique a été désactivée. Le retour en arrière est décrit dans la décision 0009.

**7. La Quality Gate empêche-t-elle de fusionner du mauvais code ?**

Non. Sur un dépôt privé gratuit, la protection de branche n'est pas appliquée (M1.30 reportée). La gate empêche le **déploiement** du mauvais code ; la relecture et la case SonarQube du modèle de PR restent la protection humaine. Je le présente comme une limite assumée, avec la piste GitHub Pro.

**8. Votre test JMeter représente-t-il la charge réelle ?**

Non, c'est un test de non-régression à petite échelle : 5 patients et 1 kiné pendant 60 secondes, IA en stub, sur une machine GitHub. Il détecte une API qui ralentit ou renvoie des erreurs, pas la capacité maximale de la VM ni le temps d'analyse MediaPipe, dont la mesure (M1.20) reste à faire. Je ne revendique aucune capacité chiffrée en production.

**9. Quelles alertes avez-vous, et qui est prévenu ?**

Quatre : API indisponible (`up` à 0 pendant 1 minute), latence élevée (P95 des `GET` au-dessus de 500 ms pendant 2 minutes), erreurs serveur (plus de 5 % de 5xx pendant 2 minutes), modèle non chargé (une analyse par les règles, dès la première). Personne n'est prévenu automatiquement : elles se lisent dans Grafana, faute de serveur de messagerie. C'est une limite assumée de la décision 0016.

**10. Pourquoi Prometheus et Grafana sur la VM, et `/metrics` non public ?**

La surveillance doit tourner aussi longtemps que l'API, et la version « sur un poste » aurait exigé un `/metrics` public (décision 0016). Prometheus lit l'API sur le réseau interne de Docker, Caddy répond 404 à `/metrics`, et Prometheus et Grafana n'écoutent que sur `127.0.0.1` avec un tunnel SSH. Un vrai défaut a existé le 2026-12-21 (Caddy gardait l'ancienne configuration) ; il est corrigé par la recréation de Caddy quand son fichier change.

**11. Comment savez-vous que l'IA en ligne utilise le vrai modèle ?**

Par trois contrôles : le job `model` avant déploiement, le même script rejoué dans le conteneur après déploiement si `AI_MODE=local`, et l'alerte « Modèle non chargé » fondée sur `coach_analyses_total{source="rules"}`. Un résultat dont `model_version` est nul signifie que les règles ont pris le relais. C'est ce défaut silencieux, repéré par hasard le 2026-12-20, qui a motivé ces contrôles.

**12. Que se passe-t-il si un job échoue ?**

L'étape suivante ne démarre pas : un échec de `lint` arrête `contracts`, qui arrête l'étape 3, qui arrête `deploy` ; les jobs dépendants sont « skipped ». `journal` est l'exception : indépendant, il ne bloque rien. Pour diagnostiquer, je lis le job rouge le plus haut dans le graphe, puis son journal et les artefacts (`coverage-*`, `performance`).

**13. Pourquoi `ruff format` et pas Black, et est-ce en place ?**

Ruff est déjà dans la CI et son formateur suit les règles de Black : un outil de moins. Mais `ruff format --check` n'est pas encore dans le job `lint` de `main` : la PR de formatage (M1.36) touche 64 fichiers de tous les propriétaires et attend leur accord. Sur le dépôt actuel, la commande annonce 63 fichiers à reformater. L'écart avec le TP est réel et identifié.

**14. Que mesurent vos métriques personnalisées ?**

`coach_analyses_total{exercise, status, source}` compte les analyses terminées avec la source `model`, `rules` ou `none` ; `coach_analysis_duration_seconds{exercise}` est un histogramme de durée, de 1 s à 600 s. Les requêtes HTTP viennent de l'instrumentateur : un compteur par route et groupe de codes, et un histogramme dont les seuils comprennent 0,5 s. Les compteurs repartent de zéro au redémarrage de l'API, d'où l'usage de `rate` et `increase`.

**15. Quel est votre rôle réel dans ce que vous présentez ?**

Les composants de la chaîne ont été construits par M1 avant mon arrivée, comme le montrent le dépôt et les journaux. J'en ai désormais la charge : je peux expliquer chaque job, chaque seuil et chaque alerte, lancer les tests des scripts, ouvrir Grafana par le tunnel et conduire les expériences restantes de la partie 11. Je ne revendique pas l'écriture du code, mais la responsabilité de l'exploitation et de l'amélioration, dont la liste des écarts figure en section 8.

# 10. Questions pièges et erreurs à éviter

1. **« Vous avez écrit cette CI ? »** Non : elle a été construite par M1 avant mon arrivée (aucun commit de M6 dans le dépôt). J'en reprends la responsabilité, je sais l'expliquer et l'exploiter. Ne jamais dire « j'ai mis en place » ni « j'ai configuré ».
2. **« La Quality Gate empêche donc toute fusion défaillante ? »** Non : elle bloque le `deploy`, pas la fusion ; `main` n'est pas protégée sur ce dépôt privé gratuit (M1.30 reportée). Le dire comme une limite, avec la piste GitHub Pro.
3. **« Le formatage est vérifié par la CI ? »** Pas encore sur `main` : seul `ruff check` tourne. `ruff format --check` n'existe que sur une branche locale (M1.36). Ne pas laisser croire que le TP est appliqué à 100 %.
4. **« Les expériences de la partie 11 sont faites ? »** En partie : cinq sur six dans la CI ont été jouées le 2026-12-21 par M1 (journal M1, liens de runs dans `experiences-tp-partie-11.md`), pas par moi ; restent la mise en forme (attend M1.36) et les expériences Grafana. M1.39 n'est pas cochée. Ne citer que les runs consignés, aucune capture n'existe.
5. **« Vous êtes alerté quand l'API tombe ? »** Non : aucune notification n'est envoyée, les alertes se lisent dans Grafana. Ne pas parler de mail ou de message.
6. **« Le job `model` réentraîne ou valide ? »** Il ne réentraîne rien : il charge le modèle `@production` et lit une métrique déjà enregistrée. Ne pas le confondre avec la porte champion / challenger (M2 et M3), ni parler de « CT automatisé ».
7. **« Le P95 de 500 ms vaut pour toute l'API ? »** Non : pour les requêtes courtes seulement (`P2, P3, P5, K2 à K6`). Connexion (bcrypt), envoi de vidéo et temps total jusqu'au résultat n'ont pas de seuil, et la mesure est faite avec l'IA en stub.
8. **« Le plancher de 0,40 prouve que le modèle est bon ? »** Non : il est provisoire, un peu sous les versions actuelles (0,429 et 0,442), à confirmer avec M2 et M3. Il détecte une panne ou une régression grave ; ces F1 sont mesurés sur 5 personnes (décision 0015). Ne pas sur-vendre.

# 11. Discours oral (≈ 2 minutes)

« Je m'appelle Ilias et j'ai la charge de la qualité, de la validation et de la surveillance du projet Coach-Kine. Je rejoins l'équipe après la construction de ces composants, que M1 avait mis en place pour ne pas bloquer le projet. Je ne m'en attribue donc pas l'écriture : j'en ai la responsabilité, et je peux les expliquer et les exploiter.

Concrètement, la chaîne d'intégration continue enchaîne dix jobs. Ruff vérifie le style ; les tests de contrat, du backend, de l'IA et du frontend mesurent la couverture ; SonarQube Cloud applique une Quality Gate d'au moins 80 % de couverture sur le nouveau code. Le job `model` charge les modèles de production depuis le registre MLflow et exige un F1 macro d'au moins 0,40. Le job `performance` lance JMeter, avec au plus 1 % d'erreurs et un P95 d'au plus 500 millisecondes sur les requêtes courtes. Le déploiement dépend de tous ces contrôles : s'ils échouent, rien n'est mis en ligne.

Après la mise en ligne, l'API expose ses métriques, Prometheus les lit toutes les 15 secondes, et Grafana affiche un tableau de bord de 14 panneaux avec quatre alertes : API indisponible, latence élevée, erreurs serveur, et modèle non chargé, née d'un vrai incident, quand la machine avait basculé silencieusement sur les règles.

Je veux aussi être honnête sur les limites. La Quality Gate bloque le déploiement, pas la fusion, car la protection de branche n'existe pas sur un dépôt privé gratuit. Le formatage `ruff format` n'est pas encore dans la CI. Les alertes ne notifient personne. Le plancher de F1 est provisoire, et les expériences de la partie 11, qui prouvent que la chaîne bloque une faute, ne sont faites que pour cinq jobs sur six (M1, le 21 décembre) : la mise en forme et la surveillance restent à mener.

Mes prochaines étapes : fusionner le formatage, mesurer le temps d'analyse sur la machine virtuelle, faire ces expériences, et confirmer le plancher avec les équipes IA. »

# 12. Checklist de maîtrise

- [ ] Je sais citer les 10 jobs de `ci.yml` dans l'ordre et leurs `needs`.
- [ ] Je sais dire quels jobs bloquent `deploy` et que `journal` n'en fait pas partie.
- [ ] Je sais expliquer pourquoi la chaîne bloque le déploiement mais pas la fusion (M1.30).
- [ ] Je connais les seuils : erreurs ≤ 1 %, P95 ≤ 500 ms, couverture ≥ 80 % sur le nouveau code, duplication ≤ 3 %, F1 macro ≥ 0,40.
- [ ] Je sais quelles requêtes ont un seuil de P95 (`P2, P3, P5, K2 à K6`) et lesquelles n'en ont pas.
- [ ] Je sais expliquer le P95 par rang de `check_results.py` et pourquoi il vaut mieux que la moyenne.
- [ ] Je sais décrire `check_models.py` : chargement, `f1_macro`, code de sortie 1.
- [ ] Je sais distinguer le job `model` de la porte champion / challenger (décision 0015).
- [ ] Je sais expliquer pourquoi il n'y a pas de réentraînement à chaque push.
- [ ] Je sais expliquer l'analyse SonarQube par la CI et la révision de la décision 0009.
- [ ] Je sais raconter la première analyse refusée (65,1 %, frontend à 0 %) et pourquoi rien n'a été contourné.
- [ ] Je sais lancer `python -m pytest infra/tests -q` (avec `PYTHONPATH=contracts:.`) et lire le résultat (17 tests).
- [ ] Je sais décrire la chaîne API, `/metrics`, Prometheus, Grafana, alertes, avec les ports et le tunnel SSH.
- [ ] Je sais ouvrir Grafana et trouver Alerting → Alert rules, dossier Coach-Kine.
- [ ] Je connais les 4 alertes, leurs seuils et durées, et je sais qu'aucune ne notifie.
- [ ] Je sais expliquer `coach_analyses_total` (source `model` / `rules` / `none`) et `coach_analysis_duration_seconds`.
- [ ] Je sais pourquoi `/metrics` est refusé par Caddy et l'incident du 2026-12-21.
- [ ] Je sais énoncer l'état de M1.20, M1.36 et M1.39 (ouvertes ; M1.39 est faite à 5 sur 6 pour la CI, par M1) sans les présenter comme achevées.
- [ ] Je sais dérouler une expérience de la partie 11 (une faute par push, `git revert --no-edit HEAD`, PR brouillon jamais fusionnée).
- [ ] Je sais dire honnêtement que je reprends la chaîne sans en avoir écrit le code.

# 13. Faits chiffrés vérifiés

| Fait | Valeur | Source / commande |
|---|---|---|
| Jobs de la CI | 10 | `.github/workflows/ci.yml` |
| Prérequis de `deploy` | `frontend, backend, ai, model, performance, sonarqube` | `ci.yml` |
| Ruff dans la CI | 0.17.5 ; règles `E, F, I, B, UP` ; ligne 120 | `ci.yml`, `pyproject.toml` |
| pytest / pytest-cov | 9.2.0 / 7.1.0 | `ci.yml` |
| Tests de `infra/tests` | 17 passés en 2,61 s | `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=contracts:. python -m pytest infra/tests -q -p no:cacheprovider` (2026-12-21) |
| `ruff check .` | « All checks passed! » (Ruff 0.17.7 local) | lancé le 2026-12-21 |
| `ruff format --check .` | 63 fichiers à reformater, 155 conformes | lancé le 2026-12-21 (branche `m5/email-sans-regex`) |
| Branche M1.36 | 64 fichiers, 1 845 insertions, 760 suppressions | `git diff --stat main...m1/M1.36-ruff-format` |
| Plancher du job `model` | 0,40 (squat, bras) | `infra/ci/check_models.py` |
| F1 macro des `@1` (2026-12-20) | squat 0,429 ; bras 0,442 | journal M1 (M1.35) |
| JMeter en CI | 5.6.3 ; 5 patients, 1 kiné, montée 10 s, 60 s | `ci.yml` |
| Seuils JMeter | erreurs ≤ 0,01 ; P95 ≤ 500 ms | `ci.yml`, `check_results.py` |
| Essai local JMeter 2026-12-20 | 90 requêtes, 0 erreur, P95 8 à 16 ms, `T1` 1,1 s | `infra/loadtest/README.md` |
| Quality Gate (nouveau code) | ≥ 80 % couverture, ≤ 3 % duplication, 0 nouvelle alerte ; ignoré sous 20 lignes | décision 0009 |
| Première analyse de `main` | 65,1 % (frontend 0,0 % sur 1 389 lignes ; `ai` 89,4 % ; `backend` 97,8 % ; `infra` 95,5 %) | décision 0009 |
| Couverture annoncée en local | backend 97 %, IA 97 % ; frontend 39,4 % (1 510 lignes, 147 tests) | journaux M1 et M5 |
| Bilan SonarQube 2026-11-09 | 15 alertes ; sécurité C, fiabilité D, maintenabilité A ; 0,0 % de duplication sur 6,6 k lignes | décision 0009 |
| Offre SonarQube depuis le 2026-11-24 | Free, 50 000 lignes (19 942 utilisées) | décision 0009 |
| Délai de la Quality Gate | 300 s | `sonar-project.properties` |
| Prometheus | 15 s ; 15 jours, 2 Go ; v3.17.0 | `prometheus.yml`, `docker-compose.prod.yml` |
| Grafana | 13.3.3 ; 127.0.0.1:3001 ; 512 Mo | `docker-compose.prod.yml` |
| Tableau de bord | 14 panneaux (lecture du JSON) | `coach-kine.json` |
| Alertes | 4 ; évaluation chaque minute | `coach-kine.yml` |
| Seuils d'alerte | `up < 1` 1 min ; P95 GET > 0,5 s 2 min ; 5xx > 5 % 2 min ; `rules` > 0 sur 15 min | `coach-kine.yml` |
| Essai local de l'alerte « API indisponible » | *Pending* 1 min, *Firing* 2 min, normale 1 min après relance | journal M1, 2026-12-20 |
| Commits par auteur (toutes branches) | `BADIAMOHAMEDAYMANE` 178, Adil-Bouhoum 28, Achraf Abderrazik 25, Othmanno 18, Younes Mach 10 ; aucun autre | `git log --all --format='%an'` |
| Tâches ouvertes | M1.20, M1.36 (branche locale), M1.39 (5 expériences CI sur 6 faites le 21 décembre, Grafana à faire) | `sprint-3.md`, plan, `experiences-tp-partie-11.md`, `git branch -a` |
| PR de la chaîne fusionnées | n° 101 (M4.24), n° 102 (M1.31 à M1.38), n° 104 (Caddy), n° 105 (M5.20), n° 106 (e-mail) | `git log` (n° 106 vue sur `origin/main`) |


# Questions transversales (toute l'équipe doit savoir répondre)

**1. Pourquoi un monolithe modulaire et pas des microservices ?**
Une équipe de six sur 30 jours n'a pas besoin de la complexité des services répartis. Un seul processus d'API lance l'analyse en tâche de fond ; l'IA est un module Python. Le contrat C4 permettrait de la séparer plus tard si la charge l'exigeait (décision 0001).

**2. À quoi servent les contrats figés ?**
À travailler en parallèle. Chaque bloc s'appuie sur un format écrit à J2 et testé ; jusqu'à J18, chacun a utilisé des simulations (stub de l'IA, mode démo du frontend). Modifier un contrat exige une PR approuvée par les consommateurs.

**3. Quel est le résultat de l'IA, et l'objectif est-il atteint ?**
Non. L'objectif était un F1 supérieur à 0,80 par type d'erreur ; nous obtenons un F1 macro de 0,43 (squat) et 0,44 (bras) sur une personne jamais vue. La cause principale est le jeu de données : 5 personnes. Nous l'assumons et avons ajouté des garde-fous (repli sur les règles, refus des vidéos inexploitables, seuil qui limite les fausses alertes).

**4. Pourquoi ne pas avoir utilisé un grand modèle de langage ?**
Le périmètre l'exclut : l'objectif est un retour structuré et reproductible (codes d'erreur et messages validés d'un catalogue), pas un texte généré. C'est une vision par ordinateur classique plus un apprentissage supervisé.

**5. Comment protégez-vous les données de santé ?**
Ce qui est en place : rôles relus en base à chaque requête, droits dans les requêtes (404 pour une ressource d'autrui), l'admin n'accède qu'à des statistiques, HTTPS avec HSTS, secrets hors du code, base jamais exposée. Ce qui n'est **pas** fait : aucune étude RGPD, pas de limitation des tentatives de connexion. Les données actuelles sont des données de démonstration.

**6. Qu'est-ce qui empêche de mettre en ligne une version cassée ?**
La CI : le déploiement dépend de six jobs (tests frontend, backend et IA, vérification des modèles, performance JMeter, Quality Gate SonarQube). Limite honnête : la branche `main` n'est pas protégée techniquement (dépôt privé gratuit) : la chaîne bloque la **mise en ligne**, pas la **fusion**.

**7. Pourquoi une machine virtuelle Azure et pas un service géré ?**
L'analyse vidéo demande MediaPipe, de la mémoire, un volume pour les vidéos et PostgreSQL : une VM avec Docker Compose réunit tout. Le quota Azure standard était à 0 : la VM est en **Spot** (moins chère, mais interruptible, arrêtée la nuit). Décision 0010.

**8. Que se passe-t-il si le modèle ne se charge pas ?**
`analyze()` retombe sur les règles : le résultat reste « done », `model_version` est vide. Une alerte Grafana « modèle non chargé » le rend visible. Un retour silencieux aux règles a été constaté le 20 décembre et a justifié cette alerte et un contrôle après chaque déploiement.

**9. Comment avez-vous utilisé les assistants d'IA ?**
De façon encadrée : `AGENTS.md` fixe les règles (ne modifier que ses dossiers, ne pas toucher aux contrats sans le signaler), chaque journal indique ce que l'assistant a produit, et le membre relit et reste responsable. Nous ne présentons pas ce code comme écrit sans assistance.

**10. Quelle a été la plus grande difficulté ?**
Techniquement : peu de personnes dans les données (risque de sur-apprentissage sur les individus), traité par une validation par participant. Organisationnellement : une PR « contrat » fusionnée sans approbation parce que GitHub n'applique pas CODEOWNERS sur un dépôt privé gratuit ; nous avons posé une règle d'équipe et obtenu l'accord après coup.

**11. Qu'est-ce qui n'est pas terminé ?**
La vidéo annotée n'est pas servie à l'interface, la gestion des comptes admin et l'ajout de patient depuis l'interface manquent, le temps d'analyse sur la VM n'est pas mesuré, les expériences de validation de la chaîne ne sont pas faites, et le test utilisateur n'est pas documenté.

**12. Que feriez-vous avec plus de temps ?**
Plus de personnes et de vidéos réelles, messages relus par un kinésithérapeute, protection de `main` (GitHub Pro), limitation des tentatives de connexion et étude RGPD, notification des alertes, vidéo annotée lisible.

**13. Quelle est la place d'Ilias (M6) dans le projet ?**
M6 reprend la responsabilité de la qualité, de la validation et de la surveillance (jobs de CI, SonarQube, JMeter, Prometheus, Grafana). Ces composants ont été construits avant son attribution ; il en assume l'exploitation et l'évolution et reprend les tâches ouvertes de ce domaine. Ne jamais dire qu'il a écrit ce qui existait déjà.
