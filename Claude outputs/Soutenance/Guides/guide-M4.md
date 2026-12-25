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

Les sections suivantes sont numérotées de 1 à 14. Elles sont tirées du code et des journaux du dépôt ; ce qui n'y est pas confirmé est signalé comme tel.


> Sources : `docs/CONTEXT.md`, `docs/journal/M4.md` (entier), `docs/journal/M1.md` (passages M4.14, M4.24, JMeter), contrats C2, C3, C5, `backend/README.md`, décisions 0001, 0002, 0010, code réel de `backend/app/` et `backend/tests/`. Ce qui n'est pas confirmé par un fichier ou un journal est signalé « non confirmé dans le dépôt ». Lignes citées : état du dépôt au 2026-12-21.

# 1. Rôle et périmètre

**M4 est propriétaire de `backend/`** (compte GitHub `younesmach04v2` ; commits signés « Younes Mach » de M4.3 à M4.13). Le backend est une API REST FastAPI adossée à PostgreSQL. Il relie le frontend de M5 (qui n'appelle que cette API), le bloc IA de M2 et M3 (appelé comme une fonction Python `analyze()`) et l'infrastructure de M1.

**M4 produit :**
- **C2, l'API REST** : source `contracts/coach_contracts/api.py` (modèles Pydantic : `LoginRequest`, `TokenResponse`, `UserOut`, `ProgramItem`, `VideoDetail`, `UsageStats`, `ApiError`…), en co-propriété avec M5.
- **C3, la base** : source `backend/app/models.py`, 7 tables. Consommateur : M1 (Compose).

**M4 consomme :** C4 (`Analyzer`, `AnalysisResult`, de M3), C5 (catalogues `data/catalogs/*.csv`, de M2 et M3), C7 (`contracts/examples/seed.json`, de M5), C1 (rôles, statuts, limites vidéo). C6 (webhook n8n) est en réserve, non utilisé.

**Règles appliquées :** trois rôles (patient, kiné, admin) contrôlés côté serveur ; un patient ne voit que ses vidéos, un kiné que celles de ses patients, l'admin aucune vidéo ni résultat, seulement des statistiques ; le kiné prescrit d'abord, le patient se filme ensuite ; analyse IA en tâche de fond, sans jamais bloquer une vidéo ; toutes les erreurs au format `ApiError {code, detail}`.

**Attribution, à dire franchement :**
- **M4.14** (`python -m app.create_user`) a été **reprise par M1** le 2026-12-14, M4 étant indisponible (`docs/sprints/sprint-2.md` : « faite par M1, M4 n'étant pas disponible »). Relecture de M4 demandée.
- **M4.24** (`GET /metrics`, `app/metrics.py`) a été **préparée par M1** (journal M4, 2026-12-20 : « à relire par M4 »).
- Le test de charge JMeter est de M1.
- **Non faites** : M4.15 (modèles chargés au démarrage), M4.16 (vidéo annotée servie), M4.17 (PR « contrat » `/admin/users`) : cases non cochées, `docs/sprints/sprint-3.md` l. 60-62.

# 2. Fichiers et composants

| Chemin (`backend/`) | Rôle | Fonctions / classes clés |
|---|---|---|
| `app/main.py` | Fabrique de l'application, démarrage | `create_app`, `lifespan` (moteur, tables, stockage, catalogues, démo, `AnalysisRunner`, `fail_interrupted`) |
| `app/config.py` | Lit toutes les variables d'environnement | `Settings.from_env`, `check_for_api` (JWT_SECRET ≥ 32), `ConfigError` |
| `app/db.py` | Moteur SQLAlchemy (PostgreSQL, SQLite en test) | `create_db_engine`, `normalize_database_url`, `get_session` |
| `app/models.py` | 7 tables du contrat C3 | `User`, `PatientLink`, `Program`, `Video`, `Analysis`, `Comment`, `UsageEvent`, `ContractJSON`, `create_tables` |
| `app/repository.py` | Seule couche d'accès à la base ; droits dans les requêtes | `Repository` (`video_visible_to`, `patient_of`, `claim_for_analysis`, `save_analysis`, `link_patient`, `active_users`), `repository_scope`, `open_repository` |
| `app/auth.py` | bcrypt, JWT, dépendances de rôle | `hash_password`, `verify_password`, `create_access_token`, `read_access_token`, `current_user`, `require_role` |
| `app/errors.py` | Format `ApiError` partout | `ApiException`, `install_error_handlers` |
| `app/routers/auth.py`, `kine.py`, `programs.py`, `videos.py`, `admin.py` | Les routes | `login`, `add_patient`, `set_patient_program`, `upload_video`, `get_video`, `add_comment`, `usage` |
| `app/services/analysis.py` | Analyse en tâche de fond, choix de l'IA | `AnalysisRunner.run`, `fail_interrupted`, `load_analyzer`, `failed_result` |
| `app/services/storage.py` | Interface de stockage des vidéos | `VideoStorage`, `LocalStorage`, `SupabaseStorage`, `get_storage`, `check_key` |
| `app/services/video_check.py` | Contrôle d'une vidéo (format, taille, durée) | `read_at_most`, `mp4_duration_s` |
| `app/services/catalog.py` | Codes IA → messages français (C5) | `Catalogs.load`, `Catalogs.feedback` |
| `app/services/usage.py` | Statistiques admin | `resolve_period`, `usage_stats` |
| `app/metrics.py` | `GET /metrics` (M4.24, préparée par M1) | `ApiMetrics`, `analysis_source` |
| `app/seed.py`, `create_user.py`, `check_connections.py` | Démo ; création de compte (M4.14, par M1) ; contrôle base et stockage | `load_demo_seed`, `main` |
| `tests/` (18 fichiers + `conftest.py`) | Droits, API, base, stockage | `Accounts`, `fake_mp4`, `start_api` |

Volume (`wc -l`) : `app/` 2 277 lignes, `tests/` 2 420 lignes.

# 3. Architecture et fonctionnement

## 3.1 Couches

```
Navigateur (Vercel) ─HTTPS─► Caddy ─► uvicorn + FastAPI (un seul processus)
  routes (app/routers)        validation Pydantic C2, dépendance de rôle
  dépendances (app/auth.py)   jeton → compte relu en base → rôle
  logique (services/ + routes)  contrôle vidéo, analyse, catalogue, statistiques
  repository                  SEUL endroit avec des requêtes SQLAlchemy ; droits dans les requêtes
  models.py + db.py     ─►    PostgreSQL 16 (VM) / SQLite (tests)
```

Nuance : il n'y a pas de couche « service » pour tout ; certaines règles sont dans les routes (cas de conflit de `add_patient`, ordre des contrôles de `upload_video`). Ce qui est imposé, c'est la frontière avec la base : `tests/test_repository.py::test_no_sql_outside_the_repository` parcourt avec `ast` les fichiers de `app/` et échoue si l'un importe `sqlalchemy`, sauf `db.py`, `models.py`, `main.py`, `check_connections.py`, `repository.py` (`SETUP_FILES`).

## 3.2 JWT et rôles

- `POST /auth/login` : compte cherché par e-mail (mis en minuscules), mot de passe vérifié par `bcrypt.checkpw`, compte désactivé refusé (403 `ACCOUNT_DISABLED`), événement `LOGIN`, puis `TokenResponse`.
- Jeton : **HS256** (PyJWT), contenu `sub`, `iat`, `exp`, **120 min** par défaut (`config.py:33`). **Le rôle n'est pas dans le jeton** : il est relu en base à chaque requête (docstring de `auth.py`).
- Anti-énumération : e-mail inconnu → `spend_password_check_time` dépense le même temps ; même message que pour un mauvais mot de passe.
- Mots de passe : **bcrypt, coût 12** (4 dans les tests), refus au-delà de 72 octets ; compte sans mot de passe = `"!"`.
- `require_role(*roles)` → alias `PatientUser`, `KineUser`, `PatientOrKineUser` ; mauvais rôle : 403 `FORBIDDEN`. Démarrage refusé si `JWT_SECRET` < 32 caractères.

## 3.3 Droits d'accès : 403 ou 404 ?

1. **Mauvais rôle → 403 `FORBIDDEN`** (admin sur `GET /videos`, patient sur `/kine/*`, test `test_each_route_checks_the_role`). Le routeur `/admin` est protégé en bloc.
2. **Bon rôle, ressource d'un autre → 404 `NOT_FOUND`**, identique à « inexistante » : `GET /videos/{id}`, `POST /videos/{id}/comments`, routes de programme (`_my_patient`). Le test compare la réponse exacte `{"code": "NOT_FOUND", "detail": "Vidéo introuvable"}`.

Le filtre est **dans les requêtes du repository** (`video_visible_to`, `patient_of`, `videos_of_kine`).

| Rôle | Peut | Ne peut pas |
|---|---|---|
| patient | ses vidéos et résultats, son programme, les commentaires reçus ; envoyer une vidéo d'un exercice de son programme | vidéo d'un autre, `/kine/*`, `/admin/*` |
| kiné | ses patients, leurs vidéos, prescrire, commenter | patients d'un autre kiné, `POST /videos`, `/admin/*` |
| admin | `GET /admin/usage`, `GET /me` | toute vidéo, tout résultat, tout nom de patient |

## 3.4 Flux d'une vidéo

1. **Envoi** direct du navigateur à `POST /videos` (multipart `file`, `exercise`), jamais via Next.js.
2. **Contrôles** (`upload_video`), dans l'ordre : rôle patient → exercice dans le programme (409) → extension `.mp4`/`.mov` (415) → taille ≤ 50 Mo lue par morceaux de 1 Mo (413) → durée lue dans l'en-tête `moov/mvhd`, sans OpenCV (415 si illisible) → ≤ 60 s (422).
3. **Stockage** : clé `<patient_id>/<video_id>.<ext>` via l'interface `VideoStorage`. `STORAGE_BACKEND=local` (dossier `STORAGE_DIR`, volume Docker `videos` sur la VM) ou `supabase` (bucket privé, `httpx`, « en secours »). L'écriture locale passe par un fichier temporaire puis `os.replace`.
4. **Base** : ligne `videos` (`pending`, clé, durée) et événement `VIDEO_UPLOADED` ; **la vidéo n'est pas en base**. Si la base refuse : rollback puis `storage.delete`.
5. **Réponse 201** immédiate, puis `background.add_task(analysis.run, video.id)` (`BackgroundTasks`).
6. **Analyse** : `claim_for_analysis` (`pending → processing`, un seul `UPDATE` conditionnel) → IA appelée avec le chemin du fichier → résultat validé (`AnalysisResult`, exercice comparé) → `save_analysis` (ligne `analyses`, statut `done` ou `failed`, événement `ANALYSIS_DONE` si `done`). **`AI_MODE`** : `stub` (défaut, `ai/stub.py` renvoie l'exemple C4 sans lire la vidéo) ou `local` (`ai/core/analyze.py`, MediaPipe et modèles DagsHub).
7. **Suivi** : le frontend interroge `GET /videos` tant que le statut est `pending` ou `processing`.
8. **Résultat** : `GET /videos/{id}` → `VideoDetail` (`analysis` null tant que non fini, `feedback`, `comments`, `annotated_video_url` toujours `null`).
9. **Catalogue C5** : l'IA ne renvoie que des codes (`SHALLOW_SQUAT`…) ; `Catalogs.feedback` les traduit en message et conseil français, un par erreur et par répétition ; code inconnu ou catalogue absent → message générique, l'API reste en ligne.

## 3.5 Tables de C3 (`models.py`)

| Table | Contenu essentiel |
|---|---|
| `users` | `id`, `email` (unique, minuscules), `password_hash`, `full_name`, `role`, `active` ; jamais supprimé, désactivé |
| `patient_links` | `patient_id` (PK), `kine_id` : **un seul kiné par patient** |
| `programs` | `patient_id` (PK), `items` (JSON de `ProgramItem`), remplacé en entier |
| `videos` | `patient_id`, `exercise`, `status`, `storage_key` (unique), `duration_s` |
| `analyses` | `video_id` (PK), `result_json` (C4 tel quel), `model_version` extrait |
| `comments` | `video_id`, `kine_id`, `text` |
| `usage_events` | `user_id`, `kine_id`, `event_type` (LOGIN, PATIENT_LINKED, VIDEO_UPLOADED, ANALYSIS_DONE), `value` ; **seule source de l'admin** |

Choix : énumérations en `VARCHAR` + `CHECK` (pas d'`ENUM` PostgreSQL) ; colonnes JSON validées par `coach_contracts` (JSONB sous PostgreSQL) ; dates `timestamptz` UTC ; cascade à la suppression d'un patient, événements d'usage conservés (`SET NULL`). **Pas de migration** : `create_all` crée les tables absentes, ne modifie jamais une table existante.

## 3.6 Routes (d'après le code)

| Méthode | Chemin | Rôle autorisé |
|---|---|---|
| GET | `/health` | public |
| GET | `/metrics` | interne (Caddy répond 404 de l'extérieur), hors OpenAPI |
| POST | `/auth/login` | public |
| GET | `/me` | tout compte connecté et actif |
| GET, POST | `/kine/patients` | kiné |
| GET, PUT | `/kine/patients/{patient_id}/program` | kiné (patient à lui, sinon 404) ; le GET est absent de C2 |
| GET | `/me/program` | patient |
| POST | `/videos` | patient |
| GET | `/videos`, `/videos/{video_id}` | patient ou kiné (admin : 403) |
| POST | `/videos/{video_id}/comments` | kiné |
| GET | `/admin/usage` | admin |

FastAPI publie aussi `/docs`. Dans C2 mais **non implémentées** : `GET /admin/users`, `PATCH /admin/users/{id}` (M4.17).


![Séquence : envoi d'une vidéo et résultat](../images/sequence-upload.png)
*Séquence : envoi d'une vidéo et résultat*

![Modèle de données (contrat C3)](../images/modele-donnees.png)
*Modèle de données (contrat C3)*

![Cas d'utilisation par rôle](../images/cas-utilisation.png)
*Cas d'utilisation par rôle*

# 4. Technologies et justification des choix

Versions du fichier verrouillé `infra/backend-requirements.lock` ; Python 3.11 (image, CI).

| Technologie | Rôle | Pourquoi / alternative |
|---|---|---|
| **FastAPI** 0.163.1 | Routes, `Depends`, OpenAPI `/docs`, `BackgroundTasks` | Les modèles Pydantic des contrats servent tels quels en `response_model`. Comparaison écrite avec Flask ou Django : **non confirmé dans le dépôt**. |
| **Pydantic** 2.14.3 | Contrats `coach_contracts`, validation des JSON en base | Décision 0002 : contrats exécutables avec exemples testés en CI, plutôt qu'un Word ou un wiki qui diverge. |
| **SQLAlchemy** 2.1.8 (ORM) + **psycopg 3** | Modèles C3, `Repository` | Vérifié dans `models.py` : c'est SQLAlchemy. Même schéma sous PostgreSQL et SQLite ; `prepare_threshold=None` pour un pooler en mode transaction. |
| **PostgreSQL 16** | Base en ligne | Décision 0010 : conteneur sur la VM, volume `pgdata`, non exposé ; remplace Supabase (0006 : données de santé réparties chez plusieurs fournisseurs). |
| **PyJWT** 2.15.1 | Jeton HS256 | Jeton dans l'en-tête, sans cookie (`main.py`), adapté à un frontend Vercel avec CORS. JWT contre sessions : raisonnement déduit du code, aucune décision écrite. Supabase Auth écarté explicitement (journal 2026-11-08). |
| **bcrypt** 5.0.0 | Hachage (coût 12) | Bibliothèque directe, sans passlib. Choix de l'algorithme non documenté au-delà de « bcrypt » (journal M4.4). |
| **BackgroundTasks** | Analyse après la réponse, même processus | Décision 0001. Écartés : microservices. Celery ou une file : **non discutés dans le dépôt** ; seule parade citée : `ProcessPoolExecutor`. |
| **uvicorn** 0.54.0 | Serveur ASGI | `--factory`, `--proxy-headers` derrière Caddy ; **un seul processus** (aucun `--workers`). |
| httpx, python-multipart, python-dotenv | Supabase REST (sans SDK), multipart, `.env` | — |
| prometheus-fastapi-instrumentator 8.1.1 | `/metrics` | Décision 0016. |

**Décision 0001 (2026-11-02, auteur M1), monolithe modulaire :** un backend contient la logique et l'IA ; blocs aux frontières nettes, un propriétaire par bloc. Microservices écartés (« trop coûteux à déployer et à surveiller pour un mois »). Conséquence écrite : l'IA occupe le processeur du backend, l'API peut ralentir ; évolution prévue : IA en service séparé (`POST /analyze`) sans changer C4.

# 5. Explication du code

## 5.1 Vérification du jeton — `backend/app/auth.py:87-98` (`current_user`)

```python
    if credentials is None:
        raise unauthorized("Jeton d'accès manquant : se connecter avec POST /auth/login")
    try:
        user_id = read_access_token(credentials.credentials, settings)
    except (jwt.InvalidTokenError, ValueError):
        raise unauthorized("Jeton d'accès invalide ou expiré : se reconnecter") from None
    user = repo.get_user(user_id)
    if user is None:
        raise unauthorized("Compte introuvable : se reconnecter")
    if not user.active:
        raise ApiException(403, "ACCOUNT_DISABLED", "Ce compte est désactivé")
    return user
```

Toute route protégée passe ici. Le jeton est décodé (ligne 70 : HS256 imposé, `exp` et `sub` obligatoires) puis **le compte est relu en base** : un compte désactivé est bloqué tout de suite et le rôle n'est jamais lu dans le jeton. Tests : `test_token_of_an_account_disabled_afterwards_is_refused`, `test_expired_forged_or_malformed_tokens_are_refused`.

## 5.2 Envoi d'une vidéo — `backend/app/routers/videos.py:99-113` (`upload_video`)

```python
    video_id = uuid.uuid4()
    key = f"{patient.id}/{video_id}{extension}"
    storage.save(key, io.BytesIO(data), video_check.CONTENT_TYPES[extension])
    try:
        video = repo.add_video(
            video_id=video_id, patient_id=patient.id, exercise=exercise, storage_key=key, duration_s=duration_s
        )
        repo.add_event(UsageEventType.VIDEO_UPLOADED, user_id=patient.id, kine_id=repo.kine_of(patient.id))
        repo.commit()
    except Exception:
        repo.rollback()
        storage.delete(key)  # pas de fichier orphelin dans le stockage si la base refuse
        raise
    background.add_task(analysis.run, video.id)
    return VideoOut.model_validate(video, from_attributes=True)
```

Les contrôles sont faits avant. Le fichier est déposé, puis la vidéo et son événement d'usage sont enregistrés dans une seule transaction ; si la base échoue, le fichier est supprimé (`test_no_orphan_file_when_the_database_fails`). L'analyse est programmée **après** la réponse : le patient reçoit tout de suite `pending`.

## 5.3 Analyse en fond — `backend/app/services/analysis.py:89-103` (`AnalysisRunner.run`)

```python
        try:
            with self.repositories() as repo:
                video = repo.claim_for_analysis(video_id)  # pending → processing
                if video is None:
                    return  # déjà analysée, en cours ailleurs ou supprimée
                exercise, key, duration_s = video.exercise, video.storage_key, video.duration_s
                repo.commit()

            started = time.perf_counter()
            result = self._analyze(key, exercise, duration_s)
            if self.metrics is not None:
                self.metrics.record_analysis(result, time.perf_counter() - started)

            with self.repositories() as repo:
                repo.save_analysis(video_id, result)  # processing → done | failed
                repo.commit()
```

(Le `except Exception` qui journalise sans relancer est ligne 105.) Trois temps : réservation de la vidéo par un `UPDATE ... WHERE status = 'pending'` (`repository.py:140-155`, jamais deux analyses) ; session fermée **avant** l'IA, qui dure des dizaines de secondes ; seconde session pour le résultat. `_analyze` (l. 109-118) transforme toute exception, résultat invalide ou mauvais exercice en résultat `failed` (`INTERNAL_ERROR`). Limite : si c'est la base qui tombe, la vidéo reste `processing` jusqu'au prochain démarrage.

## 5.4 Règle d'accès kiné–patient — `backend/app/repository.py:179-190` (`video_visible_to`)

```python
    def video_visible_to(self, user: User, video_id: uuid.UUID) -> Video | None:
        """La vidéo si ce compte a le droit de la voir (la sienne, ou celle d'un de ses patients), sinon None."""
        query = select(Video).where(Video.id == video_id)
        if user.role == Role.PATIENT:
            query = query.where(Video.patient_id == user.id)
        elif user.role == Role.KINE:
            query = query.join(PatientLink, PatientLink.patient_id == Video.patient_id).where(
                PatientLink.kine_id == user.id
            )
        else:
            return None  # l'admin ne voit aucune vidéo
        return self.session.scalar(query)
```

Le filtre de droits est **dans la requête** : on ne charge pas la vidéo pour vérifier ensuite. Patient : la vidéo doit être à lui ; kiné : une ligne `patient_links` doit relier le propriétaire à ce kiné ; admin : `None` sans interroger la base. Les routes traduisent `None` en 404 « Vidéo introuvable ».

## 5.5 Statistiques admin — `backend/app/repository.py:236-245` (`active_users`)

```python
        query = (
            select(func.count(distinct(UsageEvent.user_id)))
            .join(User, User.id == UsageEvent.user_id)
            .where(
                UsageEvent.event_type.in_([UsageEventType.LOGIN, UsageEventType.VIDEO_UPLOADED]),
                UsageEvent.occurred_at >= since,
                UsageEvent.occurred_at < until,
                User.role != Role.ADMIN,
            )
        )
```

Tout vient de `usage_events` (identifiants, types, nombres). Un utilisateur actif s'est connecté ou a envoyé une vidéo dans la période ; l'admin n'est pas compté. `usage_stats` (`services/usage.py:46-80`) assemble minutes analysées, répartition par kiné (UUID) et par semaine. `test_usage_reveals_no_content` vérifie l'absence de noms, e-mails et identifiants de patients.

# 6. Scénarios concrets

**Scénario 1 — Un patient envoie une vidéo de squat.** Le kiné a prescrit `squat` (sinon 409 `EXERCISE_NOT_IN_PROGRAM`). Le patient se connecte (`LOGIN`), envoie `POST /videos`. Le backend contrôle extension, taille, durée, dépose le fichier, crée la ligne `pending` et l'événement `VIDEO_UPLOADED`, répond 201. La tâche de fond passe à `processing`, appelle `analyze()`, enregistre le résultat, `done`, événement `ANALYSIS_DONE`. Le frontend voit `done` via `GET /videos`, lit `GET /videos/{id}` : résultat C4 et messages français du catalogue C5. Repère : l'IA seule prend 46,6 à 51,8 s pour 30 s de vidéo (mesure de M3, 2 cœurs), d'où la tâche de fond.

**Scénario 2 — Le kiné ajoute un patient, prescrit, commente.** `POST /kine/patients {email, full_name}` : compte patient créé avec mot de passe inutilisable (`"!"`) et rattaché (`PATIENT_LINKED`) ; déjà son patient, ou e-mail d'un autre kiné, d'un kiné ou d'un admin : 409 `CONFLICT`. `PUT /kine/patients/{id}/program` remplace tout le programme (séries 1–10, répétitions 1–50, fréquence 1–14) ; patient d'un autre kiné : 404. Le patient ne se connecte qu'après `app.create_user <e-mail>` lancé par M1 (pas d'invitation). Puis `POST /videos/{id}/comments` (1 à 2 000 caractères) ; le patient le lit dans `comments`.

**Scénario 3 — L'IA plante.** `_analyze` attrape l'exception, journalise, fabrique `failed_result` : statut `failed`, `INTERNAL_ERROR`, « Analyse impossible : erreur interne du serveur. Renvoyer la vidéo plus tard. ». Pas d'événement `ANALYSIS_DONE` ; métrique `coach_analyses_total{status="failed", source="none"}`. `GET /videos/{id}` renvoie l'échec, `feedback` vide. Tests : `test_unexpected_problems_never_leave_a_video_stuck` (IA qui plante, résultat invalide, mauvais exercice), `test_missing_video_file_gives_a_failed_analysis`. Si `ai/` ne se charge pas, l'API reste en ligne (`unavailable_analyzer`, `test_api_stays_up_when_the_ai_cannot_be_loaded`). Un échec prévu par C4 (`NO_PERSON_DETECTED`) est enregistré tel quel.

**Scénario 4 — Redémarrage avec des analyses en cours.** La VM Spot s'arrête : la tâche de fond, qui vit dans le processus, est perdue. Au démarrage, `lifespan` appelle `fail_interrupted()` (`analysis.py:120-127`) : chaque vidéo `pending` ou `processing` reçoit un résultat `failed` « Analyse interrompue par un redémarrage du serveur : renvoyer la vidéo. ». Le patient renvoie sa vidéo ; base et fichiers (volumes `pgdata`, `videos`) survivent. Test : `test_analyses_interrupted_by_a_restart_are_declared_failed` (une vidéo `done` reste `done`). Hypothèse de la docstring : un seul processus uvicorn.

**Scénario 5 — L'admin consulte les statistiques.** `GET /admin/usage` (défaut : 4 dernières semaines ; `?start=&end=`, 366 jours au plus) ne renvoie que `active_users`, `videos_uploaded`, `minutes_analyzed`, `by_kine` (UUID, patients, vidéos), `by_week`. `GET /videos` ou `/videos/{id}` par l'admin : 403 (`test_admin_never_sees_videos`). Patient ou kiné sur `/admin/usage` : 403 (`test_only_the_admin_reads_usage`).

# 7. Difficultés rencontrées et solutions

| Date, tâche | Difficulté | Solution |
|---|---|---|
| 2026-11-08, M4.2 | C2 : 10 points à régler avec M5 (mot de passe des patients créés par le kiné, vidéos annotées, codes d'erreur) | Revue de C2 ; codes listés dans `README` et `errors.py` ; mot de passe du patient toujours ouvert |
| 2026-11-11, M4.23 | Alerte SonarQube : `assert` de `check_connections.py` | `if` qui lève `StorageError` ; 3 tests, verts avec `python -O` |
| 2026-11-15, M4.1 | Même schéma sous PostgreSQL et SQLite | `PRAGMA foreign_keys=ON`, `UTCDateTime`, `ContractJSON`, `VARCHAR` + `CHECK`, contraintes nommées |
| 2026-11-15, M4.3-M4.8 | Garantir les droits | `repository.py` unique ; 120 tests ; **2 failles volontaires détectées** ; `JWT_SECRET` ≥ 32 caractères |
| 2026-11-24, M4.9 | Vidéo jamais bloquée, jamais analysée deux fois | `UPDATE` conditionnel, tout échec → `failed`, `fail_interrupted`, API en ligne sans IA ; 137 tests |
| 2026-11-24, M4.10 | Codes ou catalogues absents | Message générique ; `data/catalogs/` copié dans l'image (M4.13) |
| 2026-11-24, M4.11 | Qui prescrit, qui filme | « Le kiné prescrit d'abord » : 409 `EXERCISE_NOT_IN_PROGRAM` ; `GET .../program` ajoutée hors C2 |
| 2026-11-27 (M1) | Premier JMeter : **toutes les analyses `failed`**, l'image n'avait pas `ai/` | Correctif de `backend.Dockerfile` par M1, bloc IA complet en M4.13 |
| 2026-12-01, M4.12 | Stats par kiné sans lire d'autres tables ; `full_name` contredit « jamais de nom » | `usage_events.kine_id` ; `PATIENT_LINKED` dans `link_patient` ; `/admin/users` reporté à une PR « contrat » |
| 2026-12-02, M4.13 | Écriture interrompue par l'arrêt d'une VM Spot ; tests sur la vraie base | Fichier temporaire puis `os.replace` ; image unique 2,8 Go ; `TEST_DATABASE_URL` : 199 tests verts sur SQLite et PostgreSQL 16.16 ; conteneur recréé sans perte |
| 2026-12-14, M4.14 | **M4 indisponible**, M1.16 bloquée : aucun compte avec mot de passe en `DEMO_MODE=0` | Reprise par M1 : `create_user` (saisie sans affichage, 12 caractères, pas de `--password`) ; 218 tests ; 6 erreurs volontaires détectées |
| 2026-12-20, M4.24 | Prometheus sans exposer `/metrics` ; plusieurs applications par processus de test | Registre par application, Caddy répond 404, 229 tests |

# 8. Tests, validation et résultats

**Nombre.** Journal M4 du 2026-12-20 : **229 tests du backend au vert, ruff OK**. Historique : 29, 32, 44, 120, 137, 150, 174, 197, 199, 218, 229. **Je n'ai pas pu lancer `python -m pytest backend --collect-only -q`** : `bcrypt` et `prometheus_client` ne sont installés dans aucun environnement Python de la machine et je ne devais rien installer. Comptage statique : 164 fonctions `def test_` dans 18 fichiers, étendues par `parametrize` jusqu'aux 229 annoncés (chiffre du journal, non recompté ici).

**Couverture** : 97 % pour le backend (journal M1, M1.37). La CI exécute `pytest --cov=app` en Python 3.11 avec les dépendances verrouillées par empreinte.

**Bases.** Par défaut SQLite en mémoire ; `TEST_DATABASE_URL` rejoue sur PostgreSQL 16. Documentés : 199 tests (M4.13) et 218 (M4.14) sur les deux. Les 229 sur PostgreSQL : **non confirmé**.

**Ce que les tests garantissent :**
- **Droits** : `test_auth.py` (rôles, jetons expirés, forgés ou d'un compte inconnu, compte désactivé après coup), `test_videos.py` et `test_video_detail.py` (chacun ne voit que ses vidéos, 404 entre patients, l'admin aucune), `test_programs.py`, `test_comments.py`, `test_kine.py`, `test_admin_usage.py`.
- **Pas de SQL hors repository** : `test_repository.py`.
- **Analyse** : `test_analysis.py` (statut `processing` visible, jamais deux analyses, échecs, redémarrage).
- **Stockage** : `test_storage.py` (clés invalides, `../x.mp4` refusé, écriture interrompue sans vidéo tronquée).
- **Base** : `test_models.py` (un seul kiné par patient, cascade, types PostgreSQL).
- **Contrat** : `test_main.py` (format `ApiError` pour 404, 405, 422, 500 ; CORS), `test_config.py`, `test_metrics.py`.

**Contre-épreuves** (erreurs introduites volontairement) : 2 failles de droits (M4.3-M4.8), 7 erreurs de statistiques (M4.12), 6 sur `create_user` (M4.14) : toutes détectées. Ruff et SonarQube Cloud (décision 0009).

**JMeter (de M1)** : `infra/loadtest/coach-kine.jmx`. Parcours patient (connexion, programme, liste, envoi, suivi jusqu'à `done`) et kiné (patients, programme, détail, commentaire). Seuils : au plus 1 % d'erreurs, P95 ≤ 500 ms pour les requêtes courtes. CI : job `performance`, 5 patients, 1 kiné, 60 s, `AI_MODE=stub`. Essai local du 2026-12-20 : 3 patients, 1 kiné, 30 s, **90 requêtes, 0 erreur, P95 de 8 à 16 ms, T1 de 1,1 s**. Premier essai (2026-11-27) : 0 % d'erreur HTTP, mais analyses en échec (image sans `ai/`). Limites : IA simulée, charge faible, comptes partagés, jamais lancé sur la VM. Paliers à 20 et 50 patients prévus, **aucun résultat documenté**.

# 9. Limites et perspectives

**Limites :**
- **Analyse dans le processus de l'API** : pas de file ni de reprise ; une analyse interrompue est déclarée échouée ; l'IA partage le processeur avec l'API (décision 0001) ; un seul processus uvicorn.
- **Modèles chargés à la première analyse** de chaque exercice (M4.15 non faite) ; **vidéo annotée non servie** (M4.16) ; **gestion des comptes absente** (M4.17) : aucune route pour désactiver un compte ou supprimer une vidéo.
- **Mots de passe des patients** donnés par M1 via `create_user` : ni invitation, ni réinitialisation.
- **Sécurité absente du code** : pas de limitation des tentatives de connexion (rien trouvé dans `backend/` ni le Caddyfile), pas de déconnexion ni de révocation, pas de jeton de rafraîchissement.
- **RGPD et données de santé** : aucun document du dépôt ne les traite. Écrit : « données de démonstration uniquement » (décision 0006), France Central, HTTPS avec HSTS, sauvegardes quotidiennes (7 gardées). Aucun consentement, effacement ni export ; un compte n'est jamais supprimé. Conformité : **non confirmée**, à ne pas affirmer.
- **Lecture du code, non signalée dans le journal** : `POST /kine/patients` rattache sans consentement un patient existant non rattaché et renvoie son nom complet ; le 409 révèle l'existence d'un compte.
- `GET /videos` non paginé (signalé par M1) ; fichier assemblé en mémoire (50 Mo au plus) ; pas de migration ; tests sur SQLite par défaut.
- **Documents en retard** : C2 liste des routes non faites et ignore `GET .../program` et `start`/`end` ; C3 évoque encore Supabase pour la base en ligne.

**Perspectives :** M4.15, M4.16, M4.17 ; IA hors du processus (`ProcessPoolExecutor` ou service `POST /analyze`) ; invitation du patient ; migrations avec sauvegarde `pg_dump`.

# 10. Questions probables du jury et réponses

**Q1. Pourquoi FastAPI ?**

Les formats d'échange sont des modèles Pydantic que FastAPI utilise directement comme `response_model` : contrat et code ne divergent pas, et `/docs` est généré pour M5. `Depends` exprime les droits par rôle dans la signature des routes. Aucun document ne compare avec Flask ou Django : ces deux raisons sont les miennes.

**Q2. JWT ou sessions ?**

Le client envoie e-mail et mot de passe à `POST /auth/login`, reçoit un JWT HS256 de 120 minutes et le renvoie dans `Authorization: Bearer`, sans cookie, car le frontend est sur un autre domaine. Le jeton ne porte que l'identifiant : rôle et état actif sont relus en base à chaque requête, ce qui donne l'effet d'une session (désactivation immédiate). Prix : une lecture par requête, pas de révocation individuelle. Aucune décision écrite ne compare les deux.

**Q3. Comment sont stockés les mots de passe ?**

Hachés avec bcrypt, coût 12, sel aléatoire ; impossible à déchiffrer, on recalcule et on compare. Au-delà de 72 octets on refuse, bcrypt ignorerait la suite. Un compte sans mot de passe vaut `"!"`, qui ne correspond à aucun hachage. Un e-mail inconnu dépense le même temps de calcul qu'un vrai compte.

**Q4. Comment un patient est-il empêché de voir la vidéo d'un autre ? Pourquoi 404 ?**

`require_role` refuse le mauvais rôle (403). Puis le filtre de propriété est dans la requête (`video_visible_to`, `patient_of`) : une vidéo qui n'est pas la sienne n'est jamais chargée. On répond 404, identique à « inexistante », pour ne pas révéler son existence ; un test compare la réponse mot pour mot.

**Q5. L'admin voit-il des vidéos ou des noms ?**

Non. Il reçoit 403 sur les vidéos, et `video_visible_to` renvoie `None` pour son rôle. `GET /admin/usage` ne lit que `usage_events` : identifiants, types, nombres. La réponse ne contient que des UUID de kinés et des totaux ; un test vérifie l'absence de noms, e-mails et identifiants de patients. `GET /admin/users`, qui renverrait `full_name`, est reportée pour cette raison.

**Q6. Que se passe-t-il si l'IA plante ?**

La vidéo ne reste jamais bloquée : `_analyze` transforme toute exception, tout résultat invalide et tout résultat du mauvais exercice en `failed` / `INTERNAL_ERROR`, avec un message demandant de renvoyer la vidéo. Si le module d'IA ne s'importe pas, l'API démarre quand même et chaque analyse échoue proprement. Ces cas sont testés.

**Q7. Pourquoi `BackgroundTasks` et pas Celery ?**

La décision 0001 retient un monolithe : toute la logique et l'IA dans un backend, sur une VM de 2 vCPU, pour 30 jours. Une file ajouterait un courtier et un processus de travail à déployer et surveiller. Coût assumé : une analyse en cours est perdue au redémarrage et l'IA partage le processeur de l'API. Le dépôt ne compare pas avec Celery ; la parade citée est un `ProcessPoolExecutor`, non réalisé.

**Q8. Et si le serveur redémarre pendant une analyse ?**

La tâche meurt avec le processus. Au démarrage, `fail_interrupted` passe en `failed` les vidéos `pending` ou `processing` avec « renvoyer la vidéo ». Comptes, autres vidéos et fichiers sont intacts (volumes Docker). L'inconvénient est réel : le patient doit renvoyer. Cela suppose un seul processus uvicorn.

**Q9. L'application tient-elle la charge ?**

Le test JMeter est de M1. Essai local en `stub` : 3 patients, 1 kiné, 30 s, 90 requêtes, 0 erreur, P95 de 8 à 16 ms. La CI rejoue 5 patients 60 s avec seuils de 1 % d'erreurs et 500 ms. C'est une charge de démonstration avec une IA simulée : cela ne prouve pas la scalabilité. Le vrai goulot est l'analyse (46 à 52 s pour 30 s de vidéo) dans le processus de l'API ; pour monter en charge il faudrait l'en sortir.

**Q10. Pourquoi un stockage sur disque local ?**

Décision 0010 : une seule VM porte API, IA, base et vidéos, sur un disque persistant, ce qui évite les limites de l'ancien plan (veille des services, 50 Mo par fichier, données réparties). Le code n'en dépend pas : `VideoStorage` (`save`, `open`, `local_path`, `delete`), et `STORAGE_BACKEND=supabase` est déjà implémenté et testé. Le risque restant : une seule machine, protégée par les sauvegardes de M1.

**Q11. Pourquoi pas de migrations ?**

`create_all` crée les tables absentes et ne modifie jamais une table existante : décision de M4.13, écrite dans le README. Acceptable tant que le schéma est stable ; dès qu'une table existante change, il faudra une migration avec `pg_dump` préalable, à préparer avec M1. Je le déclare comme limite.

**Q12. Est-ce conforme au RGPD pour des données de santé ?**

Je ne peux pas l'affirmer. En place : données de démonstration, hébergement en France Central, HTTPS avec HSTS, mots de passe hachés, cloisonnement par rôle, admin sans contenu, sauvegardes copiées sur le poste de M1 (consigne de `infra/README.md` : disque chiffré). Absents : consentement, droit à l'effacement et à l'export (aucune route ne supprime un compte ou une vidéo), registre de traitements, hébergement certifié. Rien de cela n'est confirmé dans le dépôt ; c'est un préalable à tout usage réel.

**Q13. Quelles protections de sécurité, lesquelles manquent ?**

Présentes : secret JWT d'au moins 32 caractères, rôle relu en base, bcrypt, même réponse pour compte inconnu et mauvais mot de passe, CORS limité à `ALLOWED_ORIGINS` sans cookie, `/metrics` refusé par Caddy, conteneur sans root, clés de stockage validées contre la sortie de dossier, aucun secret dans le code. Absentes : limitation des tentatives, révocation de jeton, jeton de rafraîchissement, journal d'audit.

**Q14. Pourquoi une couche repository ?**

Un seul endroit pour changer l'accès à la base et un seul pour les droits dans les requêtes. Elle est imposée : `test_no_sql_outside_the_repository` lit les imports de chaque fichier de `app/` et échoue si l'un importe `sqlalchemy`, hors fichiers de préparation de la base.

**Q15. Des tests sur SQLite sont-ils représentatifs ?**

En partie, d'où un schéma écrit pour les deux (clés étrangères activées, `VARCHAR` + `CHECK`, fuseaux rétablis). `TEST_DATABASE_URL` rejoue la suite sur PostgreSQL 16 : 199 tests verts en M4.13, 218 en M4.14 ; un test vérifie les types natifs. Je ne peux pas affirmer que les 229 ont tous été rejoués sur PostgreSQL.

**Q16. Comment contrôlez-vous une vidéo ?**

Dans l'ordre : exercice dans le programme (409), `.mp4` ou `.mov` (415), 50 Mo au plus lus par morceaux avec arrêt au dépassement (413), durée lue dans l'en-tête `moov/mvhd` (415 si illisible), 60 s au plus (422), avec le même arrondi que l'IA. L'IA refait ses propres contrôles (C4). Limites issues de C1.

**Q17. Comment coordonner C2 et C3 avec M5 et M1 ?**

Les formats sont des modèles Pydantic dans `contracts/`, figés par la décision 0002 : modification par PR validée par les consommateurs, CI en échec sinon. Les ajouts du backend non encore inscrits dans C2 (`GET .../program`, `start` et `end`) sont notés au journal et prévus dans M4.17. M1 a repris M4.14 et préparé M4.24 en l'absence de M4, relecture de M4 demandée.

**Q18. Que feriez-vous avec plus de temps ?**

Dans l'ordre du plan : modèles chargés au démarrage (M4.15), vidéo annotée servie (M4.16), gestion des comptes (M4.17). Puis la sécurité : limitation des tentatives, invitation du patient. Puis l'architecture : analyse hors du processus, migrations. Enfin une étude juridique sur les données de santé avant tout usage réel.

# 11. Questions pièges et erreurs à éviter

1. **« Les mots de passe sont chiffrés. »** Le rapport PDF dit « chiffrés avec bcrypt ». Bonne réponse : **hachés** (bcrypt, coût 12, sel), à sens unique.
2. **« Le rôle est dans le jeton. »** Faux : seulement `sub`, `iat`, `exp` ; le rôle est relu en base (`current_user`).
3. **« 403 quand on lit la vidéo d'un autre ? »** Non, **404**. Le 403 sert au mauvais rôle et au compte désactivé.
4. **« Conforme RGPD, hébergeur de données de santé ? »** Ne jamais l'affirmer : données de démonstration, bonnes pratiques techniques, mais ni consentement, ni effacement, ni certification.
5. **« L'analyse reprend après un redémarrage ? »** Non : déclarée `failed`, le patient renvoie. Pas de file persistante.
6. **« Les vidéos sont en base, chez Supabase ? »** Non : seule la clé est en base ; fichiers sur le volume Docker `videos` de la VM ; Supabase est « en secours » ; base en ligne = conteneur PostgreSQL 16 de la VM.
7. **« JMeter prouve le passage à l'échelle. »** Non : stub, 3 à 5 patients, comptes partagés, test de M1, seuils de démonstration.
8. **« M4 a tout écrit, tout est fini. »** Non : M4.14 reprise par M1, M4.24 préparée par M1 ; M4.15, M4.16, M4.17 non faites ; `/admin/users` et la vidéo annotée n'existent pas ; les 229 tests tournent par défaut sur SQLite et je ne les ai pas recomptés.

# 12. Discours oral (≈ 2 minutes)

Bonjour. Je présente le backend du projet, le bloc de M4, avec les parties que M1 a reprises. C'est une API FastAPI adossée à PostgreSQL. Elle relie le frontend de M5, l'IA de M2 et M3, et l'infrastructure.

Il y a trois rôles : patient, kiné, admin. La règle centrale est la confidentialité. Un patient ne voit que ses vidéos, un kiné que celles de ses patients, et l'admin aucune vidéo, seulement des chiffres agrégés. Cette règle est écrite dans les requêtes du repository, pas seulement dans les routes, et la réponse est un 404, identique à une vidéo inexistante, pour ne pas révéler son existence. Un test interdit tout SQL en dehors de ce repository.

L'authentification est un jeton JWT signé, valable 120 minutes. Il ne contient que l'identifiant : le rôle est relu en base à chaque requête, donc un compte désactivé est bloqué immédiatement. Les mots de passe sont hachés avec bcrypt.

Le parcours principal : le patient envoie sa vidéo directement à l'API. Le backend contrôle le format, 50 Mo, 60 secondes, enregistre le fichier derrière une interface de stockage, crée la ligne en base et répond tout de suite. L'analyse tourne ensuite en tâche de fond, dans le même processus : pending, processing, puis done ou failed. Elle dure environ une minute pour 30 secondes de vidéo. Une vidéo ne reste jamais bloquée : si l'IA plante, l'analyse passe en échec, et au redémarrage les analyses interrompues sont déclarées échouées. L'IA ne renvoie que des codes ; le backend les traduit en messages français avec le catalogue C5.

Le backend est validé par 229 tests, une couverture de 97 pour cent mesurée par M1, des contre-épreuves où l'on casse volontairement le code, et un test de charge JMeter de M1.

Je dois être honnête sur les limites : l'analyse n'est pas dans une file et se perd au redémarrage, il n'y a pas de limitation des tentatives de connexion, pas de migrations, et la conformité RGPD des données de santé n'est pas traitée : nous travaillons sur des données de démonstration. Restent à faire : le chargement des modèles au démarrage, la vidéo annotée et la gestion des comptes par l'admin. Merci.

# 13. Checklist de maîtrise

- [ ] Je cite les 7 tables de C3 et le rôle de chacune.
- [ ] Je déroule les couches : routes, dépendances, logique, repository, base.
- [ ] J'explique le jeton (`sub`, `iat`, `exp`), HS256, 120 minutes, et pourquoi le rôle est relu en base.
- [ ] Je dis que bcrypt hache (coût 12) et ne chiffre pas.
- [ ] Je distingue 401, 403 `FORBIDDEN`, 403 `ACCOUNT_DISABLED` et 404.
- [ ] J'explique `video_visible_to` et la réponse 404.
- [ ] Je déroule l'envoi d'une vidéo avec le code d'erreur de chaque contrôle.
- [ ] J'explique `claim_for_analysis` (un seul `UPDATE` conditionnel).
- [ ] J'explique `fail_interrupted` et l'hypothèse d'un seul processus uvicorn.
- [ ] Je distingue `AI_MODE=stub` et `local` (`local` sur la VM depuis M1.19, 2026-12-20).
- [ ] Je décris `VideoStorage`, `STORAGE_BACKEND` et l'écriture par fichier temporaire.
- [ ] J'explique comment les codes de l'IA deviennent des messages (C5, message générique).
- [ ] J'explique `GET /admin/usage` et pourquoi il n'a ni nom ni contenu.
- [ ] Je cite l'alternative écartée de la décision 0001 (microservices) et sa conséquence.
- [ ] Je sais que M1 a repris M4.14 et préparé M4.24, et que M4.15 à M4.17 ne sont pas faites.
- [ ] Je connais les chiffres : 229 tests, 97 %, 14 routes, 7 tables, 50 Mo, 60 s, 120 min.
- [ ] Je sais ce que garantit `test_no_sql_outside_the_repository` et ses exceptions.
- [ ] Je dis ce qui est fait et pas fait sur le RGPD, sans exagérer.
- [ ] Je sais ce que JMeter prouve et ne prouve pas.

# 14. Faits chiffrés vérifiés

| Fait | Valeur | Source |
|---|---|---|
| Tables | 7 (`users`, `patient_links`, `programs`, `videos`, `analyses`, `comments`, `usage_events`) | `backend/app/models.py`, C3 |
| Routes applicatives | 14 couples méthode + chemin (dont `/health`, `/metrics`) | `main.py`, `routers/*.py`, `metrics.py` |
| Rôles / statuts / événements d'usage | 3 / 4 / 4 | `conventions.py`, `models.py` |
| Jeton | HS256, 120 min, secret ≥ 32 caractères | `auth.py:24`, `config.py:15,33` |
| Hachage | bcrypt, coût 12, 72 octets au plus | `auth.py:25-26` ; lock `bcrypt==5.0.0` |
| Limites vidéo | 50 Mo, 60 s, `.mp4` / `.mov` | `conventions.py:17-19`, `video_check.py:14` |
| Commentaire ; programme | 1 à 2 000 caractères ; séries 1–10, répétitions 1–50, fréquence 1–14 | `api.py` |
| Statistiques admin | défaut 4 semaines, 366 jours au plus | `services/usage.py:22-23` |
| Tests du backend | **229** au vert (SQLite), non recomptés | `docs/journal/M4.md`, 2026-12-20 |
| Fonctions de test | 164 `def test_` dans 18 fichiers (comptage statique) | `grep -c backend/tests/*.py` |
| Historique des tests | 29, 32, 44, 120, 137, 150, 174, 197, 199, 218, 229 | `docs/journal/M4.md`, `M1.md` |
| Tests sur PostgreSQL 16.16 | 199 (M4.13), 218 (M4.14) | `docs/journal/M4.md`, `Claude outputs/pr-m4-M4.14-creation-comptes.md` |
| Couverture backend | 97 % | `docs/journal/M1.md` (M1.37) |
| Taille du code | `app/` 2 277 lignes ; `tests/` 2 420 lignes | `wc -l`, 2026-12-21 |
| Commits touchant `backend/` | 14 | `git log -- backend/` |
| JMeter local 2026-12-20 | 3 patients, 1 kiné, 30 s : 90 requêtes, 0 erreur, P95 8 à 16 ms, T1 1,1 s | `infra/loadtest/README.md` |
| JMeter CI | 5 patients, 1 kiné, 60 s ; 1 % d'erreurs, P95 ≤ 500 ms | `infra/loadtest/README.md`, `ci.yml` |
| Analyse IA (hors backend) | 46,6 à 51,8 s pour 30 s de vidéo, 2 cœurs | `docs/journal/M3.md` (2026-11-27) |
| Image Docker ; mémoire API | 2,8 Go ; 285 Mo (M4.13), ~300 Mo (README) | `docs/journal/M4.md`, `backend/README.md` |
| VM | Azure France Central, 2 vCPU, 8 Go, Spot, SSD 30 Go | décision 0010 |
| Sauvegardes | `pg_dump` quotidien à 22:45 UTC, 7 gardées | `docs/journal/M1.md` (M1.11) |
| Livraisons M4 | M4.23 : 11-11 ; M4.1, M4.3-M4.8 : 11-15 ; M4.9-M4.11 : 11-24 ; M4.12 : 12-01 ; M4.13 : 12-02 ; M4.14 (M1) : 12-14 ; M4.24 (M1) : 12-20 | `docs/journal/M4.md`, `git log` |
| Restant | M4.15, M4.16, M4.17 | `docs/sprints/sprint-3.md` l. 60-62 |

**Points « non confirmé dans le dépôt » :**
- décompte exact des 229 tests : `pytest --collect-only` impossible sans installer `bcrypt` et `prometheus_client` ;
- les 229 tests rejoués sur PostgreSQL (seuls 199 et 218 sont documentés) ;
- comparaisons écrites FastAPI/Flask, JWT/sessions, bcrypt/argon2, BackgroundTasks/Celery (seuls les microservices sont écartés, décision 0001) ;
- conformité RGPD et hébergement de données de santé ;
- résultats JMeter à 20 et 50 patients ;
- comportement avec plusieurs processus uvicorn (déduit de la docstring, non testé).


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
