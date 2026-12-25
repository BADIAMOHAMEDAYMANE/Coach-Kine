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
