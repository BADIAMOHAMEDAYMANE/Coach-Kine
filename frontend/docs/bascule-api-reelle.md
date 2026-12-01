# Bascule sur l'API réelle (M5.11)

L'interface fonctionne sur la vraie API (`NEXT_PUBLIC_MOCK=0`) comme en mode démo : les pages ne savent pas quel
mode est actif, seul le client de l'API ([`api.ts`](../src/lib/api.ts)) change d'implémentation. Le mode démo
reste le plan B des démonstrations et la base des tests.

## Lancer l'interface sur l'API locale

### 1. L'API

**Avec Docker (méthode du README, M1.10)** : à la racine du dépôt, `cp .env.example .env`, remplir `JWT_SECRET`
(commande indiquée dans le fichier), puis `docker compose up -d --build --wait` → API sur `http://localhost:8000`
(`/docs`). Arrêter : `docker compose down` (les données restent dans les volumes). **Attention** : tant que
`infra/backend.Dockerfile` ne copie pas `ai/` et `data/catalogs/` (point ouvert de M1, voir obstacle 26), les
analyses lancées dans ce conteneur échouent et les messages de correction sont génériques.

**Sans Docker (méthode de `backend/README.md`, utilisée pour M5.11)** : Python 3.11 ou 3.12, dépendances de
`backend/requirements.txt`, puis depuis `backend/` :

```bash
uvicorn app.main:create_app --factory --port 8000 --env-file <fichier d'environnement>
```

avec, dans ce fichier (local, jamais versionné) : `DATABASE_URL=sqlite:///coach.db` (ou le PostgreSQL du Compose :
`docker compose up -d postgres`), `JWT_SECRET` de 32 caractères au moins, `DEMO_MODE=1` (comptes de `seed.json`),
`AI_MODE=stub`, `ALLOWED_ORIGINS=http://localhost:3000`, `STORAGE_BACKEND=local`, `STORAGE_DIR=<dossier>`.

Vérifier : `http://localhost:8000/health` → `{"status":"ok","schema_version":"1.0"}`, puis `/docs`.

### 2. Le frontend

Dans `frontend/.env.local` (ou sur la ligne de commande, qui l'emporte sur le fichier) :

```bash
NEXT_PUBLIC_MOCK=0
NEXT_PUBLIC_API_URL=http://localhost:8000
```

puis `npm run dev` (ou `npm run build && npm start`) et ouvrir **`http://localhost:3000`** : c'est l'origine
autorisée par `ALLOWED_ORIGINS` ; un autre port est refusé par CORS.

Comptes (avec `DEMO_MODE=1`, mots de passe dans `contracts/examples/seed.json`) : `patient1@demo.local`,
`patient2@demo.local`, `kine@demo.local`, `admin@demo.local`. En mode réel, la page de connexion ne les affiche
pas (le code du mock et les mots de passe ne sont pas dans le build).

### 3. Vérification rapide de l'API (facultatif)

```bash
cd frontend
node --env-file=.env.local scripts/smoke-api.mjs        # ou : node scripts/smoke-api.mjs http://localhost:8000
```

[`scripts/smoke-api.mjs`](../scripts/smoke-api.mjs) (Node 22, `fetch`, aucune dépendance) vérifie **en lecture
seule** : `/health`, CORS pour `http://localhost:3000` (`SMOKE_ORIGIN` pour une autre origine), mauvais mot de
passe (401), connexion et `GET /me` des 4 comptes de démo, listes par rôle (`GET /videos`, `GET /kine/patients`,
admin refusé), `GET /me/program`, accès croisé au détail d'une vidéo (404). Il n'est pas dans la CI (il faut une
API qui tourne). Aucun raccourci `npm run smoke:api` : il modifierait `package.json`.

## Passer d'un mode à l'autre

| | Mode démo | API locale | En ligne (Vercel) |
|---|---|---|---|
| `NEXT_PUBLIC_MOCK` | `1` | `0` | `0` |
| `NEXT_PUBLIC_API_URL` | inutile | `http://localhost:8000` | `https://<API_DOMAIN>` (VM Azure, décision 0010) |
| Bandeau | « Mode démo (données fictives) » | aucun | aucun |
| Données | exemples des contrats, état gardé dans l'onglet | base de l'API | base de l'API |

Les variables `NEXT_PUBLIC_*` sont **figées au build** : après un changement, relancer `npm run dev` ou refaire
le build. En mode réel, une adresse vide ou invalide (pas `http://` ou `https://`) affiche dès l'ouverture un
bandeau « Configuration incomplète » ([`ConfigBanner`](../src/components/layout/ConfigBanner.tsx)) et chaque
appel renvoie une erreur claire au lieu d'appeler une adresse devinée.

**Vercel** : réglages, variables Production et Preview, vérifications et dépannage dans
[deploiement-vercel.md](deploiement-vercel.md) (M5.12). En résumé : Production `NEXT_PUBLIC_MOCK=0` et
`NEXT_PUBLIC_API_URL=https://coach-kine.francecentral.cloudapp.azure.com` (sans « / » final, obligatoirement en
`https://`) ; côté API, `ALLOWED_ORIGINS=https://coach-kine.vercel.app`.

**Docker** : il n'y a pas de Dockerfile du frontend dans `infra/` (le frontend est sur Vercel ; le service est en
commentaire dans `docker-compose.yml`). S'il est écrit, il doit recevoir `NEXT_PUBLIC_API_URL` et
`NEXT_PUBLIC_MOCK` en **arguments de build** (`ARG` + `ENV` avant `npm run build`), avec une adresse joignable
depuis le **navigateur** (`http://localhost:8000`), jamais le nom du service Docker (`http://backend:8000`).

## Comparaison route par route (contrat C2 ↔ API réelle)

Relevé sur l'API locale (`main` après M4.11, `AI_MODE=stub`, `DEMO_MODE=1`), avec `openapi.json`, des appels
directs et le parcours dans le navigateur.

| Route | Le frontend envoie | L'API attend | L'API renvoie | Écart | Action |
|---|---|---|---|---|---|
| `POST /auth/login` | JSON `{email, password}` | `LoginRequest` en JSON (mot de passe ≥ 8 caractères, e-mail valide) | `TokenResponse {access_token, token_type: "bearer", role}` ; 401 `INVALID_CREDENTIALS` ; 403 `ACCOUNT_DISABLED` ; 422 `VALIDATION_ERROR` | 422 pour un mot de passe trop court | 422 affiché comme « E-mail ou mot de passe incorrect. » |
| `GET /me` | `Authorization: Bearer` | idem | `UserOut` ; 401 `UNAUTHORIZED` (absent, invalide, expiré) | aucun | 401 → `/login?expired=1` (corrigé, obstacle 29) |
| `POST /videos` | multipart `file` + `exercise`, XHR (avancement, annulation), direct navigateur → API | champs `file` et `exercise` | 201 `VideoOut` `pending` ; 409 `EXERCISE_NOT_IN_PROGRAM` ; 413 `VIDEO_TOO_LARGE` ; 415 `UNSUPPORTED_FORMAT` ; 422 `VIDEO_TOO_LONG` ; 403 | **409 : règle de l'API absente de C2** (obstacle 27) | seuls les exercices du programme sont proposés ; message dédié ; même règle dans le mock |
| `GET /videos` | Bearer | idem | `VideoOut[]`, plus récentes d'abord ; admin 403 | aucun | — |
| `GET /videos/{id}` | Bearer | identifiant UUID | `VideoDetail` (`analysis` `null` tant que l'analyse tourne, `feedback` du catalogue C5, `comments`) ; 404 pour un autre patient ; **422 pour un identifiant mal formé** ; `annotated_video_url` toujours `null` | 422 au lieu de 404 (obstacle 28) ; pas de vidéo annotée (obstacle 30) | 404 et 422 → « Cette vidéo est introuvable » ; emplacement « pas encore disponible » |
| `POST /videos/{id}/comments` | JSON `{text}` (sans espaces autour) | `CommentIn` (1 à 2000 caractères) | 201 `CommentOut` ; 422 si vide après suppression des espaces ou trop long ; 404 | l'API retire les espaces (plus strict que C2) : déjà fait par l'interface | — |
| `GET /kine/patients` | Bearer | idem | `UserOut[]` par ordre alphabétique ; 403 | aucun | — |
| `PUT /kine/patients/{id}/program` | JSON : liste de `ProgramItem` | idem ; remplace tout | `Program` ; 422 hors bornes ; 404 patient d'un autre kiné ; 403 | aucun | — |
| `GET /kine/patients/{id}/program` | **non utilisée** | — | `Program` ; 404 | **route hors contrat** (obstacle 32) | contournement de M5.10 gardé ; PR « contrat » C2 v1.1 à faire avec M4 |
| `GET /me/program` | Bearer | idem | `Program` ; 404 `NOT_FOUND` sans programme ; 403 | aucun | 404 = « pas encore d'exercice » |
| `GET /admin/usage` | Bearer (page admin) | — | **404 : pas encore livrée** | route C2 non livrée (obstacle 31) | message « statistiques pas encore disponibles » + « Réessayer » |
| `GET /health` | (script `smoke-api.mjs`) | — | `{"status": "ok", "schema_version": "1.0"}` | — | — |
| `POST /kine/patients` | non utilisée par l'interface | — | — | — | hors périmètre |

**Format des erreurs** : toutes les réponses d'erreur observées suivent `ApiError {code, detail}`, y compris les
422 de validation de FastAPI (`"Requête invalide — champ : message"`), les 401 et les adresses inconnues (404
`NOT_FOUND`). **CORS** : la requête préalable `OPTIONS` depuis `http://localhost:3000` reçoit
`access-control-allow-origin: http://localhost:3000`, méthodes `GET, POST, PUT, PATCH, DELETE`, en-têtes
`Authorization, Content-Type` ; une autre origine reçoit 400.

**Dates** : l'API renvoie de l'UTC avec microsecondes (`2026-11-26T18:50:46.621054Z`), lu sans problème par
`Date` et affiché en heure locale française.

## Vidéo annotée

L'API renvoie toujours `annotated_video_url: null` pour l'instant (M4.10 : « la vidéo annotée n'est pas encore
servie ») : la page affiche l'emplacement prévu « La vidéo annotée n'est pas encore disponible pour cette
analyse. ». Quand l'API la servira :
- **chemin relatif** (`/videos/{id}/annotated`) : déjà géré, `resolveMediaUrl` ([`results.ts`](../src/lib/results.ts))
  le préfixe par `NEXT_PUBLIC_API_URL` ;
- **URL complète publique ou signée** (avec un jeton temporaire dans l'adresse) : utilisée telle quelle, rien à
  changer ;
- **route protégée par `Authorization: Bearer`** : un élément `<video>` ne peut pas envoyer cet en-tête ; il
  faudrait alors télécharger la vidéo (`fetch` + jeton, puis `URL.createObjectURL`), ce qui charge tout le fichier
  avant la lecture. C'est pourquoi l'URL signée est demandée à M4 (obstacle 30).

## Erreurs, API endormie, session expirée

| Situation | Ce que voit l'utilisateur |
|---|---|
| API arrêtée, réseau coupé, CORS refusé | « Le serveur ne répond pas ; il est peut-être en train de démarrer. Réessayez dans une minute. » + « Réessayer » |
| Pas de réponse en 20 s (`REQUEST_TIMEOUT_MS`, hors envoi de vidéo) | même message (code `TIMEOUT`) |
| 502, 503, 504 (proxy Caddy de la VM sans API derrière) | même message |
| 500 | « Le serveur a rencontré une erreur. Réessayez dans un instant. » |
| 401 (jeton expiré après `JWT_EXPIRE_MINUTES`, ou invalide) | retour à `/login?expired=1`, « Votre session a expiré. Reconnectez-vous. », sans boucle |
| Configuration absente ou invalide | bandeau « Configuration incomplète » dès l'ouverture |

L'envoi de vidéo n'a pas de délai maximal (un gros fichier sur une connexion lente peut prendre du temps) ; il
reste annulable.

## Dépannage

| Symptôme | Cause probable | Solution |
|---|---|---|
| « Le serveur ne répond pas » dès la connexion | API arrêtée, mauvaise adresse, ou CORS refusé (la console du navigateur l'indique) | vérifier `http://localhost:8000/health` ; ouvrir l'interface sur `http://localhost:3000` ; `ALLOWED_ORIGINS` du backend |
| Le mode ne change pas après modification de `.env.local` | variables figées au build | relancer `npm run dev` ou refaire `npm run build` |
| Bandeau « Configuration incomplète » | `NEXT_PUBLIC_MOCK=0` sans `NEXT_PUBLIC_API_URL` valide | renseigner l'adresse complète (`http://…`), relancer |
| Retour à la connexion « session expirée » | jeton expiré (120 min par défaut) ou `JWT_SECRET` changé au redémarrage de l'API | se reconnecter |
| « Cet exercice ne fait pas partie de votre programme » | règle de l'API : le kiné prescrit d'abord | le kiné ajoute l'exercice au programme du patient |
| Toutes les analyses en échec, messages génériques (API en Docker) | image du backend sans `ai/` ni `data/catalogs/` | point M1 (obstacle 26) ; en attendant, lancer l'API sans Docker |
| `GET /videos/...` appelle `http://backend:8000` | adresse du réseau Docker utilisée au build | `NEXT_PUBLIC_API_URL` = adresse vue par le navigateur |
