# Backend (propriétaire : M4)

API FastAPI + PostgreSQL ; l'analyse IA tourne dans le même processus, en tâche de fond.
Contrats produits : **C2** (API), **C3** (base de données).
Contrats consommés : C4 (analyse IA), C5 (catalogues de messages), C7 (données de démo) ; C6 (webhook n8n) en réserve.

## Démarrer le serveur

```powershell
cd backend
..\.venv\Scripts\Activate.ps1
uvicorn app.main:create_app --factory --reload --port 8000 --env-file ../.env
```

Puis http://localhost:8000/docs (documentation interactive : bouton **Authorize** pour coller le jeton de connexion).
Au démarrage, les tables absentes sont créées (contrat C3) et, si `DEMO_MODE=1`, les comptes de `seed.json` sont ajoutés.

| Variable | Rôle |
|---|---|
| `DATABASE_URL` | Base PostgreSQL (`sqlite:///coach.db` possible pour un essai rapide). Obligatoire. |
| `JWT_SECRET` | Clé de signature des jetons, **32 caractères au moins** (sinon le serveur refuse de démarrer). En générer une : `python -c "import secrets; print(secrets.token_urlsafe(48))"`. |
| `JWT_EXPIRE_MINUTES` | Durée de validité d'un jeton (120 par défaut). |
| `ALLOWED_ORIGINS` | Adresses du frontend autorisées (CORS), séparées par des virgules : `http://localhost:3000` en local, l'adresse Vercel en ligne. |
| `DEMO_MODE` | `1` : ajoute au démarrage les comptes, liens et programmes de `contracts/examples/seed.json` (C7), sans jamais modifier l'existant. |
| `AI_MODE` | IA qui analyse les vidéos : `stub` (par défaut, `ai/stub.py`, exemple officiel du contrat C4) ou `local` (vraie IA, `ai/core/analyze.py`, Sprint 3). |
| `STORAGE_BACKEND`, `STORAGE_DIR` | Stockage des vidéos (`local` : dossier `STORAGE_DIR`). |

## Créer un compte ou changer un mot de passe (M4.14)

Sans `DEMO_MODE=1` (en ligne), l'API ne crée aucun compte avec mot de passe, et un patient ajouté par son kiné
(`POST /kine/patients`) n'en a pas. La commande `app.create_user` crée un compte avec mot de passe, ou donne un nouveau
mot de passe à un compte existant (sans changer son rôle ni son nom). Le mot de passe est demandé deux fois, sans
affichage : 12 caractères au moins, ceux de `seed.json` (publics) refusés. Il n'existe pas d'option `--password`,
qui laisserait le mot de passe dans l'historique du terminal.

```bash
# Sur la VM, depuis /opt/coach-kine (en local : depuis backend/, « python -m app.create_user … »)
docker compose -f infra/docker-compose.prod.yml exec backend python -m app.create_user admin@exemple.fr --role admin --name "Prénom Nom"
docker compose -f infra/docker-compose.prod.yml exec backend python -m app.create_user kine@exemple.fr --role kine --name "Prénom Nom"
docker compose -f infra/docker-compose.prod.yml exec backend python -m app.create_user patient@exemple.fr
```

La dernière ligne donne son mot de passe à un patient que son kiné a déjà ajouté dans l'application (compte créé sans
mot de passe). On peut aussi créer d'abord le patient (`--role patient --name …`) : son kiné l'ajoute ensuite avec le
même e-mail. Dans les deux cas, c'est le kiné qui lui prescrit un programme. La commande crée les tables si elles
manquent : elle marche aussi sur une base neuve, avant le premier démarrage de l'API.

## Routes disponibles (Sprint 1)

| Route | Rôle | Réponse |
|---|---|---|
| `GET /health` | public | `{status, schema_version}` |
| `GET /metrics` | interne | Métriques pour Prometheus (M4.24, décision 0016), au format texte de Prometheus ; hors OpenAPI, hors contrat C2 ; refusée de l'extérieur par Caddy (404) |
| `POST /auth/login` | public | `TokenResponse` ; puis en-tête `Authorization: Bearer <access_token>` |
| `GET /me` | connecté | `UserOut` |
| `GET /kine/patients` | kiné | `list[UserOut]` : ses patients |
| `POST /kine/patients` | kiné | `UserOut` (201) : rattache le patient, crée son compte s'il n'existe pas |
| `POST /videos` | patient | `VideoOut` (201, statut `pending`) : multipart, champs `file` (MP4 / MOV, ≤ 60 s, ≤ 50 Mo) et `exercise`, **qui doit figurer dans son programme** (sinon 409) ; l'analyse démarre juste après la réponse |
| `GET /videos` | patient, kiné | `list[VideoOut]` : patient → les siennes ; kiné → celles de ses patients ; plus récentes d'abord |
| `GET /videos/{id}` | patient, kiné | `VideoDetail` : résultat de l'IA (`analysis`, null tant que l'analyse n'est pas finie), messages de correction (`feedback`, catalogue C5), commentaires du kiné ; 404 pour la vidéo d'un autre patient |
| `POST /videos/{id}/comments` | kiné | `CommentOut` (201) : `{"text": "…"}` (1 à 2 000 caractères) sur la vidéo d'un de ses patients ; 404 sinon |
| `PUT /kine/patients/{id}/program` | kiné | `Program` : corps = **liste** de `ProgramItem` ; remplace tout le programme d'un de ses patients ; 404 sinon |
| `GET /kine/patients/{id}/program` | kiné | `Program` d'un de ses patients, pour le relire avant de le modifier ; 404 sans programme. **Route ajoutée par le backend, à inscrire dans le contrat C2.** |
| `GET /me/program` | patient | `Program` ; 404 tant que le kiné n'en a pas prescrit |
| `GET /admin/usage` | admin | `UsageStats` : chiffres agrégés de la période `?start=AAAA-MM-JJ&end=AAAA-MM-JJ` (jours UTC inclus ; par défaut les 4 dernières semaines, semaine en cours comprise ; 366 jours au plus) ; aucun contenu |

**Analyse en tâche de fond (M4.9)** : statut de la vidéo, à suivre avec `GET /videos` (le frontend l'interroge
toutes les quelques secondes tant qu'il voit `pending` ou `processing`) :

```
pending ──► processing ──► done      résultat de l'IA enregistré (analyses.result_json)
 (envoi)    (IA en cours)  └─► failed  échec annoncé par l'IA (NO_PERSON_DETECTED…) ou INTERNAL_ERROR
```

- Une vidéo ne reste jamais bloquée : IA qui plante, résultat invalide ou fichier introuvable → `failed` (`INTERNAL_ERROR`).
- Un seul processus uvicorn : au démarrage, les analyses restées `pending` ou `processing` (serveur arrêté pendant
  l'analyse) sont déclarées `failed` (« Analyse interrompue… : renvoyer la vidéo »).
- Le backend trouve seul le dossier `ai/`, à la racine du dépôt à côté de `backend/`. Si l'IA ne se charge pas
  (dossier absent, MediaPipe manquant en mode `local`), l'API reste en ligne et chaque analyse échoue (`INTERNAL_ERROR`).
- **Docker** : l'image contient le bloc IA complet, ses dépendances et le modèle de pose (M4.13, voir « Mise en ligne
  sur la VM Azure ») : `AI_MODE=stub` et `AI_MODE=local` fonctionnent tous deux dans le conteneur.

**Messages de correction (M4.10)** : l'IA ne renvoie que des codes (`SHALLOW_SQUAT`…) ; `GET /videos/{id}` les traduit
en `feedback` (une entrée par erreur et par répétition) avec `data/catalogs/<exercice>.csv` (contrat C5), lus au démarrage.
Un code absent du catalogue reçoit un message générique (« Un point du mouvement est à corriger. ») ; si les catalogues
manquent, l'API reste en ligne avec ces messages génériques. **Docker** : `data/catalogs/` est copié dans l'image (M4.13).

**Programmes et commentaires (M4.11)** : le kiné prescrit d'abord, le patient se filme ensuite. Un patient n'envoie
une vidéo que pour un exercice de son programme ; un patient sans programme (ajouté par son kiné, ou sans kiné) ne
peut donc rien envoyer tant que son kiné n'a pas écrit son programme. Le programme est rattaché au patient
(table `programs`, un par patient) ; le kiné qui le gère est celui de `patient_links`.

**Statistiques admin (M4.12)** : `GET /admin/usage` ne lit que la table `usage_events` (contrat C3) et ne renvoie que des
chiffres et des identifiants de kinés : jamais de vidéo, de résultat, de commentaire, de nom ni d'e-mail. Toutes les routes
`/admin/*` sont réservées au rôle admin (403 `FORBIDDEN` pour les autres).

| Champ | Calcul (période du jour `start` au jour `end`, UTC, inclus) |
|---|---|
| `active_users` | Comptes patient ou kiné qui se sont connectés (`LOGIN`) ou ont envoyé une vidéo (`VIDEO_UPLOADED`) ; l'admin n'est pas compté |
| `videos_uploaded` | Vidéos envoyées (`VIDEO_UPLOADED`) |
| `minutes_analyzed` | Durée des vidéos dont l'analyse s'est terminée (`ANALYSIS_DONE`), en minutes, arrondie à 0,1 |
| `by_kine` | Par kiné : patients rattachés à la fin de la période (`PATIENT_LINKED`, patients supprimés exclus) et vidéos de ses patients envoyées dans la période ; les plus actifs d'abord ; un kiné sans patient ni vidéo n'apparaît pas |
| `by_week` | Une ligne par semaine (du lundi au dimanche) touchée par la période, semaines vides comprises ; `week_start` est le lundi |

Événements enregistrés : `LOGIN` à chaque connexion, `PATIENT_LINKED` à chaque rattachement (dans `Repository.link_patient` :
aussi pour les comptes de démo ; `user_id` = le patient, `kine_id` = son kiné), `VIDEO_UPLOADED` à chaque envoi, `ANALYSIS_DONE`
à chaque analyse réussie (valeur : durée en secondes). Période invalide (fin avant le début, plus de 366 jours, date mal écrite)
→ 422 `VALIDATION_ERROR`.

Limites connues : `annotated_video_url` vaut toujours `null` (la vidéo annotée n'est pas encore servie) ; un patient créé par
`POST /kine/patients` n'a pas de mot de passe : il le reçoit par `python -m app.create_user` (M4.14) ; le choix du mot de
passe par le patient lui-même reste un point ouvert du contrat C2 avec M5.

**Erreurs** : toujours au format `ApiError` `{"code": "…", "detail": "…"}` (texte en français, affichable tel quel).

| Code | HTTP | Quand |
|---|---|---|
| `VALIDATION_ERROR` | 422 | Champ absent ou invalide |
| `INVALID_CREDENTIALS` | 401 | E-mail ou mot de passe incorrect |
| `UNAUTHORIZED` | 401 | Jeton absent, invalide ou expiré : se reconnecter |
| `ACCOUNT_DISABLED` | 403 | Compte désactivé |
| `FORBIDDEN` | 403 | Rôle non autorisé pour cette route |
| `NOT_FOUND`, `METHOD_NOT_ALLOWED` | 404, 405 | Adresse ou méthode inconnue |
| `CONFLICT` | 409 | Patient déjà rattaché, ou e-mail d'un compte qui ne peut pas l'être |
| `EXERCISE_NOT_IN_PROGRAM` | 409 | Vidéo d'un exercice que le kiné n'a pas prescrit au patient |
| `VIDEO_TOO_LARGE` | 413 | Vidéo de plus de 50 Mo |
| `UNSUPPORTED_FORMAT` | 415 | Ni MP4 ni MOV, ou fichier illisible |
| `VIDEO_TOO_LONG` | 422 | Vidéo de plus de 60 s |
| `INTERNAL_ERROR` | 500 | Erreur du serveur |

## Métriques pour Prometheus (M4.24)

`GET /metrics` sert Prometheus, qui tourne sur la VM (décision 0016, tableau de bord et alertes dans Grafana :
`infra/README.md`, « Surveillance »). Les métriques de l'application :

| Métrique | Contenu |
|---|---|
| `http_requests_total{method, handler, status}` | Requêtes par route ; `status` groupé (`2xx`, `4xx`, `5xx`) ; sans `/health` ni `/metrics` |
| `http_request_duration_seconds{method, handler}` | Temps de réponse par route (histogramme ; 0,5 s = seuil de l'alerte de latence) |
| `process_resident_memory_bytes` | Mémoire du processus, IA comprise (Linux seulement) |
| `coach_analyses_total{exercise, status, source}` | Analyses terminées ; `source` : `model` (vrai modèle), `rules` (modèle non chargé, retour aux règles), `none` (échec) |
| `coach_analysis_duration_seconds{exercise}` | Durée d'une analyse (histogramme) |

En mode `stub`, les exemples du contrat C4 portent un `model_version` : les analyses comptent comme `model`. Chaque
application a son propre registre (`ApiMetrics`) : les compteurs repartent de zéro à chaque redémarrage. En local :
`curl http://localhost:8000/metrics`.

## Organisation du code

```
backend/
├── app/
│   ├── main.py          create_app : configuration, tables, CORS, erreurs, comptes de démo, routes
│   ├── config.py        lecture de toutes les variables d'environnement
│   ├── db.py            connexion (SQLAlchemy, DATABASE_URL), session par requête
│   ├── models.py        tables (contrat C3)
│   ├── repository.py    couche unique d'accès à la base : aucune requête SQL ailleurs (vérifié par un test)
│   ├── auth.py          JWT, mots de passe hachés (bcrypt), dépendances par rôle
│   ├── errors.py        format ApiError pour toutes les erreurs
│   ├── seed.py          chargement de seed.json en mode démo
│   ├── create_user.py   commande : compte avec mot de passe, ou nouveau mot de passe (comptes en ligne)
│   ├── metrics.py       GET /metrics : requêtes par route, mémoire, analyses par exercice et par source (M4.24)
│   ├── routers/         auth (login, me), kine, programs, videos (et commentaires), admin (statistiques)
│   └── services/
│       ├── analysis.py  analyse en tâche de fond (AI_MODE), statuts pending → processing → done | failed
│       ├── catalog.py   codes d'erreur de l'IA → messages de correction en français (catalogue C5)
│       ├── storage.py   interface de stockage des vidéos (local : volume « videos » de la VM ; Supabase en secours)
│       ├── usage.py     statistiques admin (UsageStats) calculées depuis usage_events
│       └── video_check.py  contrôle de l'envoi : format, taille, durée lue dans l'en-tête MP4 / MOV
└── tests/               dont les tests d'autorisation (un patient ne voit que ses vidéos, l'admin aucune)
```

À venir : vidéo annotée ; `GET` et `PATCH /admin/users` (gestion des comptes), en attente d'une PR « contrat » C2 :
aucun format de requête pour le `PATCH`, et `UserOut.full_name` contredit la règle « jamais de nom de patient » des routes `/admin/*`.

Les schémas de requête et de réponse viennent de `coach_contracts.api` : ne pas les redéfinir ici.

## Schéma de la base (contrat C3)

Source de vérité : [app/models.py](app/models.py) (SQLAlchemy). Les mêmes tables servent en local (PostgreSQL du Compose),
en ligne (conteneur PostgreSQL 16 de la VM Azure) et dans les tests (SQLite, ou PostgreSQL avec `TEST_DATABASE_URL`).

```mermaid
erDiagram
    users ||--o| patient_links : "patient"
    users ||--o{ patient_links : "kiné"
    users ||--o| programs : "patient"
    users ||--o{ videos : "patient"
    videos ||--o| analyses : "résultat"
    videos ||--o{ comments : "sur"
    users ||--o{ comments : "kiné"
    users |o--o{ usage_events : "user_id, kine_id"

    users {
        uuid id PK
        string email UK "en minuscules"
        string password_hash
        string full_name
        string role "patient, kine, admin"
        bool active
        timestamptz created_at
    }
    patient_links {
        uuid patient_id PK, FK
        uuid kine_id FK
        timestamptz created_at
    }
    programs {
        uuid patient_id PK, FK
        json items "liste de ProgramItem (C2)"
        timestamptz updated_at
    }
    videos {
        uuid id PK
        uuid patient_id FK
        string exercise "squat, arm_abduction"
        string status "pending, processing, done, failed"
        string storage_key UK "clé dans le stockage"
        float duration_s
        timestamptz uploaded_at
    }
    analyses {
        uuid video_id PK, FK
        json result_json "AnalysisResult (C4) tel quel"
        string model_version "extrait du résultat"
        timestamptz created_at
    }
    comments {
        uuid id PK
        uuid video_id FK
        uuid kine_id FK
        text text
        timestamptz created_at
    }
    usage_events {
        uuid id PK
        uuid user_id FK
        uuid kine_id FK
        string event_type "LOGIN, PATIENT_LINKED, VIDEO_UPLOADED, ANALYSIS_DONE"
        float value "1, ou durée en s"
        timestamptz occurred_at
    }
```

| Table | Rôle |
|---|---|
| `users` | Comptes patient, kiné et admin ; désactivés (`active`), jamais supprimés par l'application. |
| `patient_links` | Rattachement patient → kiné : **un seul kiné par patient** (`patient_id` en clé primaire). |
| `programs` | Programme d'un patient, remplacé en entier à chaque `PUT` ; `items` validé par `ProgramItem` (C2). |
| `videos` | Vidéo envoyée : la vidéo elle-même reste dans le stockage, seule sa clé est en base. |
| `analyses` | Une analyse par vidéo ; `result_json` validé par `AnalysisResult` (C4), `model_version` en est extrait. |
| `comments` | Commentaires du kiné sur une vidéo. |
| `usage_events` | **Seule source de l'espace admin** : identifiants et chiffres, jamais de nom ni de contenu. |

Choix de conception :

- **Formats des contrats jamais redéfinis** : les colonnes JSON sont validées par `coach_contracts`
  à l'écriture comme à la lecture ; une donnée invalide n'entre pas en base.
- **Énumérations stockées par leur valeur C1** (`patient`, `squat`…) dans un `VARCHAR` avec contrainte `CHECK`,
  sans type `ENUM` PostgreSQL : schéma identique sous SQLite, et une nouvelle valeur ne demande qu'une contrainte.
- **Dates en UTC avec fuseau** (`timestamptz`) ; une date sans fuseau est refusée.
- **Suppression d'un patient** : ses liens, son programme, ses vidéos, leurs analyses et commentaires sont supprimés
  (`ON DELETE CASCADE`) ; ses événements d'usage restent comptés, sans identifiant (`SET NULL`). Les vidéos
  du stockage sont à supprimer par l'application.
- **`usage_events.kine_id`** : permet de calculer les statistiques par kiné (`UsageStats.by_kine`) sans lire d'autre table.
- **Mot de passe obligatoire** (`password_hash` non nul ; `!` pour un patient ajouté par son kiné, que la commande
  `app.create_user` remplace) : à revoir si le contrat C2 retient une invitation du patient (point en discussion avec M5).

## Mise en ligne sur la VM Azure (M4.13)

En ligne, l'API tourne dans un conteneur de la VM Azure, derrière Caddy (HTTPS), avec un conteneur PostgreSQL 16 et
le volume `videos` (décision 0010 ; VM, Compose et `.env` : M1, [infra/README.md](../infra/README.md)). Même image en
local (`docker compose up`) et sur la VM : [infra/backend.Dockerfile](../infra/backend.Dockerfile).

| Élément | Où | Ce qui survit à une mise à jour |
|---|---|---|
| Tables (contrat C3) | Conteneur `postgres`, volume `pgdata` ; créées par l'API à son démarrage si elles manquent | Tout : comptes, vidéos, analyses, événements |
| Vidéos | Volume `videos` monté sur `/storage` (`STORAGE_BACKEND=local`, `STORAGE_DIR=/storage`) | Tout : le reste du conteneur est recréé à chaque mise à jour |
| IA | Image : `ai/` (sans tests ni entraînement), MediaPipe, OpenCV, MLflow, modèle de pose `/app/pose_landmarker_full.task` | — (reconstruite) |
| Modèles des exercices | Lus sur DagsHub (`MLFLOW_TRACKING_URI`, alias `production`) à la première analyse de chaque exercice après un démarrage | — (relus après chaque démarrage) |
| Messages de correction | Image : `data/catalogs/` (contrat C5) | — (reconstruite) |

- **L'API n'écrit que dans `STORAGE_DIR`** (et dans `/tmp` pour les fichiers temporaires de MLflow, perdus sans
  dommage) : une vidéo est d'abord écrite dans un fichier temporaire du même dossier, puis renommée ; une VM Spot
  arrêtée pendant l'écriture ne laisse jamais de vidéo tronquée.
- **`DATABASE_URL`** pointe vers le conteneur : `postgresql://<POSTGRES_USER>:<POSTGRES_PASSWORD>@postgres:5432/<POSTGRES_DB>`
  (caractères spéciaux du mot de passe encodés : `@` → `%40`).
- **Pas de migration** : au démarrage, l'API crée les tables absentes mais ne modifie jamais une table existante.
  Après la mise en ligne, toute modification de `app/models.py` qui touche une table existante demande une migration
  (à préparer avec M1 : sauvegarde `pg_dump`, puis changement de schéma).
- **`AI_MODE=local`** : premier envoi d'un exercice après un démarrage plus lent (chargement des modèles, 5 à 30 s
  depuis DagsHub) ; DagsHub injoignable → les règles des modules prennent le relais (`model_version` vide).
- **Le chemin du modèle de pose est imposé par Compose** (`AI_POSE_MODEL` dans `environment`) : une ligne
  `AI_POSE_MODEL=` vide dans le `.env` l'emporterait sinon sur l'image, et chaque analyse échouerait.
- **Image de 2,8 Go** (MediaPipe, OpenCV, MLflow) ; mémoire mesurée : environ 300 Mo pour l'API après des analyses.

Vérifier sur la VM (M1), depuis `/opt/coach-kine` :

```bash
docker compose -f infra/docker-compose.prod.yml exec backend python -m app.check_connections
#   Base OK : postgresql 16.x (postgres)        Stockage OK (local, /storage)
docker compose -f infra/docker-compose.prod.yml exec backend python -m app.create_user <e-mail> [--role … --name "…"]
#   comptes en ligne (DEMO_MODE=0), voir « Créer un compte ou changer un mot de passe »
docker compose -f infra/docker-compose.prod.yml exec backend python -m ai.core.analyze /storage/<clé>.mp4 squat
#   résultat C4 et durée de chaque étape (temps d'analyse sur la VM, Sprint 3)
```

Règles qui permettent ce déploiement sans changer le code :

- **Configuration par variables d'environnement** uniquement : `DATABASE_URL`, `JWT_SECRET`, `ALLOWED_ORIGINS`,
  `AI_MODE`, `STORAGE_BACKEND`, `STORAGE_DIR`, `MLFLOW_TRACKING_URI`. Jamais de `localhost` dans le code.
- **Stockage des vidéos derrière une interface** (`save`, `open`, `local_path`, `delete`) : dossier local
  (`STORAGE_BACKEND=local`) ou Supabase Storage (`supabase`, ancien plan gardé en secours).
- **Accès à la base regroupé dans une couche unique** (`app/repository.py`).
- **CORS piloté par `ALLOWED_ORIGINS`** : en ligne, l'adresse Vercel du frontend.
- **Upload reçu directement du navigateur** (multipart sur `POST /videos`), vidéos ≤ 50 Mo (contrat C1).

## Utiliser Supabase (ancien plan 0006, gardé en secours)

Déjà en place : `app/config.py` (variables), `app/db.py` (SQLAlchemy + psycopg 3) et `app/services/storage.py`
(`LocalStorage`, `SupabaseStorage` par l'API REST de Storage, avec `httpx` ; aucun SDK Supabase).
L'authentification reste celle du backend (JWT, contrat C2) : Supabase Auth n'est pas utilisé.

Dans le `.env` à la racine du dépôt (jamais versionné) :

| Variable | Où la trouver dans Supabase |
|---|---|
| `DATABASE_URL` | Bouton **Connect** → chaîne du **Session pooler** (port 5432) ou du **Transaction pooler** (port 6543). Pas la « Direct connection » : elle n'est joignable qu'en IPv6. Encoder les caractères spéciaux du mot de passe (`@` → `%40`). |
| `STORAGE_BACKEND` | `supabase` (sinon `local`, dossier `STORAGE_DIR`) |
| `SUPABASE_URL` | Project Settings → API : `https://<projet>.supabase.co` |
| `SUPABASE_SERVICE_KEY` | Project Settings → API Keys : clé `service_role` (ou clé secrète `sb_secret_…`). Donne tous les droits : backend uniquement. |
| `SUPABASE_BUCKET` | Facultative, `videos` par défaut : bucket **privé** créé dans Storage. |

Les adresses `postgresql://…` copiées depuis Supabase sont acceptées telles quelles (passage automatique à psycopg 3) ;
les requêtes préparées sont désactivées pour rester compatibles avec le pooler en mode transaction.

Vérifier les accès (dépose puis supprime un petit fichier `healthcheck/…` dans le bucket) :

```powershell
cd backend
python -m app.check_connections     # « Base OK » et « Stockage OK » attendus
python -m pytest                    # tests du backend, sans réseau (SQLite, Storage simulé)
```

## Rejouer les tests sur PostgreSQL

Les tests tournent sur SQLite en mémoire ; `TEST_DATABASE_URL` les rejoue sur un vrai PostgreSQL 16, comme celui de la VM
(la base est **vidée avant chaque test** : ne jamais y mettre une base qui contient des données) :

```powershell
docker run -d --rm --name coach-test-db -e POSTGRES_PASSWORD=test -p 55432:5432 postgres:16
$env:TEST_DATABASE_URL = "postgresql://postgres:test@localhost:55432/postgres"
python -m pytest                    # mêmes tests, sur PostgreSQL
Remove-Item Env:TEST_DATABASE_URL; docker stop coach-test-db
```
