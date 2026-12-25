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

Les sections suivantes sont numérotées de 1 à 15. Elles sont tirées du code et des journaux du dépôt ; ce qui n'y est pas confirmé est signalé comme tel.


Fiche de préparation fondée sur le dépôt `Coach-Kine` (branche `m5/email-sans-regex`, état du 21 décembre 2026). Sources : `docs/CONTEXT.md`, `docs/journal/M5.md`, décision 0005, contrats C2 et C7, `frontend/docs/*.md`, code de `frontend/src/`, `ci.yml`. Quand un fait n'est confirmé par aucun fichier, il est écrit « non confirmé dans le dépôt ».

# 1. Rôle et périmètre

**Qui.** M5 (compte GitHub `Othmanno`, `.github/CODEOWNERS` : `/frontend/ @Othmanno`) est propriétaire du dossier `frontend/` (Next.js, TypeScript, Tailwind), du **contrat C7** (données de démonstration) et du **test utilisateur** (`docs/CONTEXT.md`, tableau des rôles ; titre du journal : « Frontend et test utilisateur »). M5 est aussi **consommateur** de l'API (contrat C2, propriétaire M4) et du format de résultat de l'IA (C4), et il utilise les conventions C1 et les catalogues C5.

**Ce que fait le frontend.** Une application web à **trois espaces** selon le rôle, plus une page de connexion :

- **Patient** : voir ses séances et leur analyse répétition par répétition, consulter son programme, filmer et envoyer une vidéo (60 s et 50 Mo au maximum, MP4 ou MOV), lire le mot de son kiné.
- **Kiné** : voir ses patients, les vidéos et résultats de chacun, commenter une vidéo, définir le programme d'un patient.
- **Admin** : voir uniquement des **statistiques agrégées** (`UsageStats`), jamais de vidéo, de résultat, de commentaire ni de nom de patient (règle de `docs/contrats/C2-api.md`).

**Ce qu'il ne fait pas.** Il n'analyse rien (l'IA est dans `ai/`), ne stocke aucune donnée métier et ne contient aucune route API Next.js (vérifié : aucun `route.ts` ni `"use server"` dans `frontend/src`).

**Contrats.**

| Contrat | Rôle de M5 | Fichiers |
|---|---|---|
| C7 — données de démo | **Producteur** (consommateurs : M4, M1) | `contracts/coach_contracts/seed.py`, `contracts/examples/seed.json` |
| C2 — API REST | Consommateur (avec M4, qui en est propriétaire) | `contracts/coach_contracts/api.py` |
| C4 — résultat d'analyse | Consommateur | `contracts/coach_contracts/analysis.py` |
| C5 — messages | Consommateur indirect (le `feedback` vient du backend) | `data/catalogs/*.csv` |

C7 : 1 admin, 1 kiné, 2 patients rattachés au kiné, 1 programme par patient ; mots de passe de démonstration uniquement ; chargé par le backend en mode démo et lu par le frontend en mode mock (`NEXT_PUBLIC_MOCK=1`). Contenu réel de `seed.json` : 4 utilisateurs, 2 liens patient-kiné, 2 programmes (squat 3×10, 3 fois par semaine pour Patient Un ; abduction du bras 3×12, 4 fois par semaine pour Patient Deux). Journal du 6 novembre 2026 : revue de C7 (tests de contrat 18/18), version inchangée (1.0).

**Règles d'équipe** (`AGENTS.md`) : ne modifier que `frontend/` ; ne jamais éditer `contracts/` ni `data/catalogs/` sans PR « contrat » ; ne jamais éditer `src/types/contracts.ts` à la main ; aucune adresse ni secret dans le code ; pas de nouvelle alerte SonarQube.

# 2. Fichiers et composants

Racine : `/Users/aymanebadia/Coach-Kine/frontend/`. Le dossier `src/` compte 55 fichiers `.tsx` et 32 fichiers `.ts` hors tests (dont `types/contracts.ts`, 423 lignes générées), soit environ 7 760 lignes de TypeScript hors types générés, tests compris (comptage `find` et `wc` du 21 décembre 2026).

| Chemin (sous `frontend/`) | Rôle | Éléments clés |
|---|---|---|
| `src/app/layout.tsx` | Racine de l'application : langue, viewport mobile, fournisseur de session | `lang="fr"`, lien « Aller au contenu », `AuthProvider`, `ConfigBanner`, police Archivo |
| `src/app/page.tsx` | Accueil | `redirect("/login")` |
| `src/app/login/page.tsx` | Connexion | `LoginForm` dans `<Suspense>`, `validateCredentials`, comptes de démo en un clic en mode mock seulement |
| `src/app/patient/{layout,page}.tsx` | Espace patient « Mes séances » | `RoleGuard role="patient"`, `AppShell`, `SessionPicker`, `VideoDetailView`, `WeekBlock`, `usePolledData` |
| `src/app/patient/programme/page.tsx`, `upload/page.tsx`, `videos/[id]/page.tsx` | « Mon programme », « Nouvelle vidéo », ancienne adresse du résultat | `MyProgram`, `UploadForm`, redirection vers `/patient?seance=<id>` |
| `src/app/kine/{layout,page}.tsx`, `patients/[patientId]/page.tsx`, `.../videos/[videoId]/page.tsx` | Espace kiné | `RoleGuard role="kine"`, `KineShell`, `PatientVideosPanel`, `KineVideoPage` ; `params` est une promesse (Next.js 16) |
| `src/app/admin/{layout,page}.tsx`, `comptes/page.tsx` | Espace admin | `KeyFigures`, `WeeklyChart`, `KineTable` ; page « Comptes » d'attente (dépend de M4.17) |
| `src/components/auth/AuthProvider.tsx`, `RoleGuard.tsx` | Session et garde de rôle | `useAuth()`, `login`, `logout`, gestionnaire de 401 ; `RoleGuard` |
| `src/components/layout/AppShell.tsx`, `ConfigBanner.tsx` | Cadre des espaces ; erreur de configuration visible | barre latérale, onglets en bas sur téléphone, encart « Mode démo » ; bandeau si `NEXT_PUBLIC_API_URL` invalide |
| `src/components/kine/` (10 fichiers) | Espace kiné | `KineDataProvider`, `KineShell`, `PatientSidebar`, `PatientVideosPanel`, `KineVideoTable`, `KineVideoPage`, `SessionReview`, `ErrorMatrix`, `ProgramEditor`, `NotFound` |
| `src/components/patient/` | Espace patient | `SessionPicker`, `WeekBlock`, `MyProgram` |
| `src/components/upload/` | Envoi de vidéo | `UploadForm`, `ExercisePicker`, `FramingTips`, `VideoPicker` |
| `src/components/video/` | Résultat partagé patient/kiné | `VideoDetailView`, `SessionTimeline`, `RepDetail`, `PoseFigure`, `RepBarcode`, `AnnotatedVideo`, `FailureNotice`, `CommentForm`, `CommentList`, `StatusBadge` |
| `src/components/ui/` | Éléments communs | `Icon`, `Wordmark`, `button.ts`, `TapeProgress`, `ProgressBar`, `Skeleton`, `ErrorMessage`, `LoadingState`, `Avatar`, `LeaveGuard` |
| `src/lib/api.ts` | **Façade unique** du client API | objet `api` (login, getMe, uploadVideo, listVideos, getVideo, listPatients, addComment, getMyProgram, updatePatientProgram, getPatientProgram, getUsage), choix mock/réel |
| `src/lib/api-backend.ts`, `api-http.ts`, `api-error.ts`, `config.ts` | Interface commune, implémentation réelle, erreurs typées, configuration | `ApiBackend`, `httpApi`, `uploadWithProgress` (XMLHttpRequest), `ApiRequestError`, `commonErrorMessage`, `configProblem` |
| `src/lib/session.ts`, `auth.ts` | Session et règles de connexion | `saveSession`, `readSession`, `clearSession`, `loginPath` ; `isEmail`, `validateCredentials`, `ROLE_HOME`, `loginErrorMessage` |
| `src/lib/mock/` (`api-mock.ts`, `data.ts`, `state.ts`, `tab-store.ts` + 2 tests) | Mode mock fondé sur les exemples des contrats | `mockApi`, `mockVideos`, `usageStats`, état gardé dans le `sessionStorage` de l'onglet |
| `src/lib/usePolledData.ts`, `results.ts`, `video-details.ts` | Chargement répété, règles d'affichage, résumés du kiné | `usePolledData`, `POLL_INTERVAL_MS = 5000`, `needsPolling`, `createLimiter`, `MAX_CONCURRENT = 3` |
| `src/lib/video-checks.ts`, `constants.ts`, `framing.ts`, `format.ts` | Contrôles avant envoi (C1) | `checkVideoFile`, `checkVideoDuration`, `readVideoDuration`, `uploadErrorMessage` |
| `src/lib/kine.ts`, `seen-videos.ts`, `comments.ts`, `program.ts`, `contract-limits.ts`, `my-program.ts` | Logique de l'espace kiné et du programme | `summarizePatients`, `markSeen` (`localStorage`), `commentProblem`, `fieldError`, `PROGRAM_LIMITS`, `loadPrescribedExercises` |
| `src/lib/sessions.ts`, `pose.ts`, `useReplay.ts`, `admin.ts`, `navigation.ts`, `labels.ts` | Refonte v0.2 | `weeklyChange`, `kineRows`, `NAV`, silhouettes schématiques |
| `src/types/contracts.ts` | Types générés depuis `contracts/schemas/` | **jamais édité à la main** ; `Status2` = statut d'une vidéo |
| `scripts/sync-contracts.mjs`, `scripts/smoke-api.mjs` | Copie des exemples et bornes des contrats ; vérification en lecture seule de l'API | `src/mocks/` (hors Git), `contract-limits.json` ; `smoke-api.mjs` |
| `next.config.ts`, `vitest.config.mts`, `package.json`, `.env.example` | Configuration | en-têtes de sécurité, couverture v8, scripts `sync`, `gen:types`, `typecheck`, `lint`, `test` |
| `contracts/coach_contracts/seed.py`, `contracts/examples/seed.json` | **C7** (hors de `frontend/`, propriété de M5) | `SeedUser`, `SeedLink`, `SeedProgram`, `SeedData` (validateur : liens et programmes cohérents) |

# 3. Architecture et fonctionnement

## 3.1 Structure des pages par rôle

| Route | Rôle | Contenu (source : `architecture.md`, code des pages) |
|---|---|---|
| `/` | tous | redirige vers `/login` |
| `/login` | non connecté | formulaire ; un utilisateur déjà connecté est renvoyé vers son espace |
| `/patient` | patient | « Mes séances » : sélecteur, séance choisie (`?seance=<id>`), mot du kiné, « Cette semaine » |
| `/patient/programme` | patient | « Mon programme » (`GET /me/program`) |
| `/patient/upload` | patient | « Nouvelle vidéo » (`?exercise=` présélectionne) |
| `/kine` | kiné | vue d'ensemble, liste « Mes patients », aperçu |
| `/kine/patients/[patientId]` | kiné | tableau des vidéos, séance choisie, commentaire, matrice des erreurs, programme |
| `/kine/patients/[patientId]/videos/[videoId]` | kiné | résultat complet, commentaires |
| `/admin` | admin | statistiques agrégées |
| `/admin/comptes` | admin | page d'attente : gestion des comptes non disponible (M4.17 puis M5.13) |

## 3.2 Flux de données

```
 Page / composant client
          │  (jamais fetch, jamais d'URL, jamais de JSON)
          ▼
   src/lib/api.ts  ── objet `api` (types de contracts.ts)
          │
          │  process.env.NEXT_PUBLIC_MOCK  (figée au build)
   ┌──────┴───────────────┐
   │ "1"                  │ autre
   ▼                      ▼
 mock/api-mock.ts     api-http.ts ── fetch (JSON, délai 20 s) / XMLHttpRequest (vidéo)
 (exemples C7, C4,        │  Authorization: Bearer <jwt>
  C5 copiés dans          ▼
  src/mocks/)       API FastAPI (NEXT_PUBLIC_API_URL, HTTPS en ligne)
```

## 3.3 Session et redirection selon le rôle

1. `/login` valide les champs (e-mail, mot de passe d'au moins 8 caractères), puis `AuthProvider.login` fait `POST /auth/login` puis `GET /me` avec le jeton reçu ; si `active === false`, la connexion est refusée et rien n'est enregistré.
2. La session `{ token, user }` est écrite dans le **`sessionStorage`** (clé `coach-kine-session`), donc propre à l'onglet et effacée à sa fermeture. React la lit avec `useSyncExternalStore` : `undefined` côté serveur et pendant l'hydratation, `null` si personne n'est connecté.
3. Redirection selon le rôle : `ROLE_HOME = { patient: "/patient", kine: "/kine", admin: "/admin" }` (`lib/auth.ts`).
4. Chaque espace a un `layout.tsx` qui enveloppe ses pages dans `RoleGuard` : session pas lue → « Vérification de la session… » ; non connecté → `/login` ; autre rôle → son propre espace. **C'est un confort d'interface, pas une sécurité** : l'API vérifie le rôle à chaque route (`authentification.md`, C2).
5. Un 401 efface la session et renvoie vers `/login?expired=1` (« Votre session a expiré »).

## 3.4 Client de l'API typé et mode mock

- `api.ts` délègue à l'interface `ApiBackend` (`api-backend.ts`), implémentée par `httpApi` (réel) et `mockApi` (mock).
- Les types viennent de `src/types/contracts.ts`, généré par `npm run gen:types` (`json2ts` lit `contracts/schemas/coach_contracts.schema.json`). La CI échoue si le fichier diffère (`git diff --exit-code src/types/contracts.ts`, `ci.yml`).
- **Mode mock** (`NEXT_PUBLIC_MOCK=1`) : réponses construites depuis `contracts/examples/*.json` copiés dans `src/mocks/` par `scripts/sync-contracts.mjs`, catalogues C5 convertis en `catalogs.json`, bornes du schéma extraites dans `contract-limits.json`. Le mock reproduit les règles de l'API : filtre par rôle, 403, 404, 409 `EXERCISE_NOT_IN_PROGRAM`, 422, délai simulé de 250 ms (`mockSettings.delayMs`), progression d'envoi factice (1,5 s), passage `pending` → `processing` (6 s) → `done` (15 s). Neuf vidéos de démonstration (`mock/data.ts`).
- **Mode réel** (`NEXT_PUBLIC_MOCK=0`) : `NEXT_PUBLIC_API_URL` obligatoire (sinon `CONFIG_ERROR` et bandeau) et en `https://` hors machine locale.
- Le mock est chargé par **import dynamique** : en build réel, son code et les mots de passe de démo disparaissent (vérifié par M5 dans `.next/static` : 0 mot de passe de démo, 0 e-mail `demo.local`, `deploiement-vercel.md`).

## 3.5 Envoi direct de la vidéo à l'API

Le navigateur envoie la vidéo en `multipart` (`FormData`, champs `file` et `exercise`) **directement** à `POST {NEXT_PUBLIC_API_URL}/videos`, avec `XMLHttpRequest` (seul moyen de suivre `upload.onprogress`) et possibilité d'annuler (`AbortSignal`). Jamais par une route Next.js : Vercel limite les requêtes à 4,5 Mo et la vidéo peut atteindre 50 Mo (décision 0005, C2, `deploiement-vercel.md`). Les contrôles se font avant l'envoi : extension `.mp4` ou `.mov`, taille ≤ 50 Mo, durée ≤ 60 s lue par un élément `<video>` invisible (`loadedmetadata`), exercice du programme, consentement coché. L'API refait les mêmes contrôles.

## 3.6 Suivi de l'analyse par appels répétés (polling)

Le backend lance l'analyse en tâche de fond. Le frontend n'est pas prévenu : `usePolledData` recharge les données toutes les **5 s** (`POLL_INTERVAL_MS`) **tant qu'une vidéo est `pending` ou `processing`** (`needsPolling`), puis s'arrête. Le minuteur est un `setTimeout` relancé après chaque réponse (jamais deux requêtes en parallèle) et annulé quand on quitte la page ; une erreur passagère garde les dernières données. Pas de WebSocket : C2 n'en prévoit pas (`obstacles-et-decisions.md`, tableau des décisions).

## 3.7 Génération des types depuis les contrats

Chaîne : modèles Pydantic (`contracts/coach_contracts/`) → schéma JSON (`python -m coach_contracts.export_schema`, décision 0005) → `npm run gen:types` → `src/types/contracts.ts`. `npm run sync` (avant `dev`, `build`, `typecheck`, `test`) recopie aussi exemples, catalogues et bornes. Les bornes du programme (séries 1–10, répétitions 1–50, fréquence 1–14) et du commentaire (1–2000 caractères) sont **lues dans le schéma**, pas recopiées.

## 3.8 En ligne

Vercel (`https://coach-kine.vercel.app`) ne sert que l'interface ; le navigateur appelle l'API HTTPS de la VM Azure (Caddy), dont `ALLOWED_ORIGINS` doit contenir l'origine Vercel (CORS).


![Frontend : session, client typé, mode démo, envoi direct](../images/frontend.png)
*Frontend : session, client typé, mode démo, envoi direct*

![Cas d'utilisation par rôle](../images/cas-utilisation.png)
*Cas d'utilisation par rôle*

# 4. Technologies et justification des choix

| Technologie | Version installée (`node_modules`) | Rôle | Pourquoi | Alternative écartée |
|---|---|---|---|---|
| **Next.js** | 16.4.6 | Framework web : routes, build, rendu | Décision 0005 : application multi-rôles avec envoi de vidéo depuis un smartphone ; **App Router confirmé** (dossier `src/app/`, `params` en promesse, décision 0005 « Next.js (App Router) ») | **Streamlit** : rapide, mais gestion des rôles « bricolée », interface peu adaptée au mobile ; deux frontends (Streamlit pour l'admin, Next.js pour le reste) : double maintenance |
| **React** | 19.3.1 | Interface en composants | `useSyncExternalStore`, `use()` | non documenté |
| **TypeScript** (mode strict) | 5.9.3 | Typage | Types générés depuis les contrats ; `typecheck` en CI ; le code ne contient ni `any`, ni `@ts-ignore`, ni `eslint-disable` (`mobile-et-qualite.md`, daté du 14 novembre) | JavaScript seul (non évoqué dans les documents) |
| **Tailwind CSS** | 4.3.3 | Styles utilitaires | Cités par la décision 0005 ; préfixes `sm:`, `lg:` pour le mobile d'abord | Non documenté |
| **Vitest** | 5.1.0 | Tests unitaires de la logique, sans navigateur | Obstacle 7 : `AGENTS.md` demande des tests, le frontend n'en avait aucun ; environnement Node | Tests de composants par navigateur : vérifiés à la main et par un audit Playwright hors dépôt |
| `@vitest/coverage-v8` | 5.1.0 | Couverture lue par SonarQube | M5.20, décision 0009 | — |
| **ESLint** | 9.39.5 | Lint (`eslint-config-next`) | `next lint` supprimé de Next.js 16 | ESLint 10 écarté (plugins « peer ») |
| **Vercel** | — | Hébergement de l'interface | Décisions 0006 et 0010 ; compte et projet gérés par M1, contenu par M5 ; déploiement Git (préversion par branche, production à la fusion sur `main`) | Space Hugging Face / Supabase (ancien plan 0006, remplacé en partie par 0010) |
| **Génération de types** (`json-schema-to-typescript`) | `^15` | `contracts.ts` | « Les contrats restent la source unique » (0005) | Réécrire les types à la main : écarté, risque de dérive |
| `@fontsource-variable/archivo` | `^5.3.1` | Police embarquée | Aucun appel à Google Fonts (refonte) ; seule dépendance ajoutée par la refonte | Police distante |

**Streamlit et le professeur.** `docs/decisions/0005-frontend-nextjs.md` : « Le cours de Développement attend Streamlit […]. Le professeur a approuvé le remplacement. » ; `docs/CONTEXT.md` : « remplace Streamlit, accord du professeur ». Conséquence assumée par la décision : plus de code côté frontend (formulaires, session, état) et deux langages dans le dépôt, d'où les types générés.

Grâce à « tout passe par l'API », le backend reste en Python et M5 démarre dès J3 sur le mode mock.

# 5. Explication du code

## 5.1 Client API : choix du mock ou de l'API réelle

`frontend/src/lib/api.ts:26-32` :

```ts
function backend(): Promise<ApiBackend> {
  // Variable lue ici et non via MOCK (config.ts) : Next.js la remplace par sa valeur au build, le test devient
  // constant et, en mode réel, l'import du mock (et des mots de passe de démo) disparaît du build.
  return process.env.NEXT_PUBLIC_MOCK === "1"
    ? import("./mock/api-mock").then((m) => m.mockApi)
    : Promise.resolve(httpApi);
}
```

`frontend/src/lib/api.ts:37-45` :

```ts
async function call<T>(run: (b: ApiBackend) => Promise<T>, isLogin = false): Promise<T> {
  const b = await backend();
  try {
    return await run(b);
  } catch (e) {
    if (!isLogin && e instanceof ApiRequestError && e.status === 401) handleUnauthorized();
    throw e;
  }
}
```

*Explication simple.* Toutes les pages parlent à un seul objet, `api`. Au moment de la construction du site, Next.js remplace `process.env.NEXT_PUBLIC_MOCK` par sa valeur ; en mode réel, la ligne de l'import du mock devient inutile et disparaît du site publié, avec les mots de passe de démo. `call` ajoute un comportement commun : si l'API répond 401 (jeton expiré), l'utilisateur est renvoyé à la connexion. Cette difficulté a été rencontrée (obstacle 6 : Turbopack ne propageait pas la constante d'un module à l'autre).

## 5.2 Session et garde de rôle

`frontend/src/components/auth/RoleGuard.tsx:15-27` :

```tsx
export function RoleGuard({ role, children }: Readonly<{ role: Role; children: ReactNode }>) {
  const router = useRouter();
  const { session } = useAuth();
  const actual = session?.user.role;

  useEffect(() => {
    if (session === null) router.replace(loginPath()); // /login?expired=1 si l'API a refusé le jeton
    else if (actual && actual !== role) router.replace(ROLE_HOME[actual]);
  }, [session, actual, role, router]);

  if (actual !== role) return <LoadingState label="Vérification de la session…" />;
  return children;
}
```

*Explication simple.* Chaque espace attend un rôle. Tant que le rôle de l'utilisateur n'est pas celui de l'espace, rien n'est affiché (donc aucun appel d'API ne part). Pas connecté : retour à la connexion ; mauvais rôle : renvoi vers son propre espace. Cette garde ne protège rien en réalité : c'est l'API qui refuse les requêtes interdites. Elle évite seulement de montrer à un patient une page de kiné.

## 5.3 Envoi de la vidéo directement à l'API

`frontend/src/lib/api-http.ts:55-62` :

```ts
    const target = url("/videos");
    const xhr = new XMLHttpRequest();
    xhr.open("POST", target);
    xhr.setRequestHeader("Accept", "application/json");
    if (token) xhr.setRequestHeader("Authorization", `Bearer ${token}`);
    xhr.upload.onprogress = (event) => {
      if (event.lengthComputable) options.onProgress?.(event.loaded / event.total);
    };
```

`frontend/src/lib/api-http.ts:107-112` :

```ts
  async uploadVideo(token, file, exercise, options = {}) {
    const form = new FormData();
    form.append("file", file);
    form.append("exercise", exercise);
    return uploadWithProgress(token, form, options);
  },
```

*Explication simple.* Le fichier est mis dans un formulaire (`file`, `exercise`) puis posté vers l'adresse de l'API, avec le jeton dans l'en-tête. `XMLHttpRequest` est choisi parce qu'il signale l'avancement de l'envoi (barre de progression). Aucune route Next.js n'intervient : la vidéo ne transite pas par Vercel. Les noms de champs `file` et `exercise` ne sont pas écrits dans C2 ; le frontend les a pris du squelette et demandé confirmation à M4 (`api-client-et-mock.md`). L'API (journal M5.11) les accepte : parcours réel 36/36 avec envoi d'une vraie vidéo.

## 5.4 Suivi de l'analyse par appels répétés

`frontend/src/lib/usePolledData.ts:35-41` :

```ts
  const { data, loads } = state;
  const polling = data !== null && shouldPoll(data);
  useEffect(() => {
    if (!polling) return;
    const timer = setTimeout(run, intervalMs);
    return () => clearTimeout(timer);
  }, [polling, loads, run, intervalMs]);
```

`frontend/src/lib/results.ts:65-67` :

```ts
export function needsPolling(videos: readonly Pick<VideoOut, "status">[] | null): boolean {
  return videos?.some((v) => isRunning(v.status)) ?? false;
}
```

*Explication simple.* Après chaque réponse (`loads` change), on programme un seul nouvel appel dans 5 s, tant qu'au moins une vidéo est en attente ou en cours. Quand tout est terminé, `polling` devient faux et plus rien n'est relancé. Quitter la page annule le minuteur. Choisir `setTimeout` plutôt que `setInterval` évite d'empiler des requêtes si l'API est lente.

## 5.5 Vérification de l'e-mail sans expression régulière

`frontend/src/lib/auth.ts:11-17` :

```ts
export function isEmail(value: string): boolean {
  if (/\s/.test(value)) return false;
  const [local, domain, ...rest] = value.split("@");
  if (rest.length > 0 || !local || domain === undefined) return false;
  const dot = domain.indexOf(".", 1);
  return dot > 0 && dot < domain.length - 1;
}
```

*Explication simple.* Même règle que le contrat (`EMAIL_PATTERN = ^[^@\s]+@[^@\s]+\.[^@\s]+$` dans `contracts/coach_contracts/api.py`) : un seul `@`, aucun espace, et dans le domaine un point avec au moins un caractère avant et après. L'ancienne expression régulière pouvait, sur une longue saisie pleine de points, prendre un temps proportionnel au carré de la longueur (retours arrière) : SonarQube la signalait (« Security Rating on New Code » à C sur la PR #102). Mesure du journal (20 décembre) : sur une saisie piégée de 40 000 caractères, 1,3 s pour l'expression, 0,01 ms pour la fonction ; mêmes réponses sur les 349 525 chaînes de 0 à 9 caractères testées. Le test `auth.test.ts` vérifie la rapidité (< 500 ms sur deux saisies de 200 000 caractères environ). Le backend garde la regex : pydantic l'exécute avec un moteur Rust dont le temps reste proportionnel (journal).

# 6. Scénarios concrets

## 6.1 Le patient envoie une vidéo et consulte le résultat

1. Patient Un se connecte (`/login`) ; `RoleGuard` le laisse entrer sur `/patient`.
2. Il ouvre « Nouvelle vidéo » (`/patient/upload`). Seuls les exercices de son programme sont proposés (`GET /me/program`) : l'autre est grisé « Pas dans votre programme » (visible sur `refonte-patient-envoi-ordinateur.png`).
3. Il choisit une vidéo (ou « Filmer maintenant » sur téléphone) ; contrôles immédiats MP4/MOV, ≤ 50 Mo, ≤ 60 s ; il coche le consentement. Le bouton « Envoyer la vidéo » reste désactivé tant qu'une étape manque, et la liste de ce qui manque s'affiche.
4. L'envoi part directement vers `POST /videos` (progression, annulation), puis retour sur `/patient?seance=<id>&sent=1` : « Vidéo envoyée. L'analyse démarre ».
5. Le statut passe de « En attente » à « Analyse en cours » puis « Analyse terminée » sans rechargement (polling 5 s). Le résultat affiche la chronophotographie (une silhouette schématique par répétition), le message et le conseil du `feedback` (C5), la vidéo annotée si elle existe, et le mot du kiné.
6. En cas d'échec, `FailureNotice` explique selon `failure.code` (`NO_PERSON_DETECTED`, `LOW_VISIBILITY`, `VIDEO_TOO_LONG`, `UNSUPPORTED_FORMAT`, `INTERNAL_ERROR`) avec « Refaire une vidéo ».

## 6.2 Le kiné commente et définit un programme

1. Le kiné voit « Mes patients (2) » avec la pastille « N nouvelles » (vidéos terminées pas encore consultées, retenues dans le `localStorage` par kiné et par patient : `lib/seen-videos.ts`).
2. Sur la fiche de Patient Un, le tableau montre date, exercice, statut, mini-histogramme et erreurs. Les résumés demandent `GET /videos/{id}` par vidéo terminée, 3 requêtes au plus à la fois, avec cache (`video-details.ts`).
3. Commentaire (`POST /videos/{id}/comments`) : puces « + Conseil » issues de `advice_fr`, compteur sur 2000 caractères, Ctrl/Cmd + Entrée, ajout immédiat, texte conservé en cas d'échec.
4. Programme (`PUT /kine/patients/{id}/program`, remplace tout) : une ligne par exercice, boutons − / + bornés par le contrat, avertissement avant de quitter avec des modifications non enregistrées (`LeaveGuard`). Le patient le voit dans « Mon programme ».
5. Limite connue : le kiné ne peut pas relire le programme actuel (pas de `GET` dans C2) ; en mode réel, un avertissement l'indique jusqu'au premier enregistrement.

## 6.3 L'admin voit des statistiques, jamais de contenu

L'admin arrive sur `/admin` : encart « Chiffres agrégés uniquement », chiffres clés, histogramme par semaine (survol, focus clavier, tableau caché pour lecteurs d'écran), activité par kiné désignée « Kiné 1 » (l'API ne fournit pas de nom). La page n'appelle que `GET /admin/usage` ; en mode mock, `GET /videos` lui répond 403 (`mockApi`). La page « Comptes » indique que la gestion n'est pas disponible. Capture : `refonte-admin-ordinateur.png`.

## 6.4 L'API est injoignable

Réseau coupé, VM Spot arrêtée, CORS refusé, délai de 20 s ou 502/503/504 : un seul message, « Le serveur ne répond pas ; il est peut-être en train de démarrer. Réessayez dans une minute. », avec un bouton « Réessayer » (`commonErrorMessage`, `ErrorMessage`). Capture réelle : `reel-api-injoignable.png`. Si `NEXT_PUBLIC_API_URL` est vide ou en `http://` hors machine locale, un bandeau « Configuration incomplète/invalide » s'affiche dès l'ouverture. Un jeton expiré ramène à `/login?expired=1`. Plan B de démonstration : `NEXT_PUBLIC_MOCK=1` dans Vercel puis Redeploy, ou `npm run dev` en local.

## 6.5 Usage sur mobile

Le patient se filme avec son téléphone : conception 360–414 px d'abord, cibles tactiles ≥ 44 px, « Filmer maintenant » (`capture="environment"`, écran tactile seulement), onglets en bas, champs à 16 px (pas de zoom automatique sur iOS). Audit du 14 novembre : 8 pages à 5 largeurs sans défilement horizontal ni cible trop petite ; refonte : 10 pages. Non testé sur un vrai téléphone ni avec un lecteur d'écran (`mobile-et-qualite.md`). Captures : `refonte-patient-envoi-telephone.png`, `refonte-kine-telephone.png`.

# 7. Captures d'écran

Le dossier `frontend/docs/captures/` contient **33 fichiers PNG** (tous regardés avec l'outil Read). Trois familles :

- **Design v0.1 (avant refonte), mode mock** : préfixes `kine-` (11) et `patient-programme-` (2) ; bandeau jaune « Mode démo (données fictives) », en-tête vert foncé « Coach kiné à domicile ». Ajoutées dans les commits M5.9 et M5.10 (24-25 novembre).
- **Design v0.1, API réelle** : préfixe `reel-` (6), commit M5.11 (26 novembre) ; **pas de bandeau démo**, vraies vidéos de 2,2 s envoyées le 26 novembre.
- **Refonte (design v0.2, bande de kinésio, police Archivo), mode démo** : préfixe `refonte-` (14), commit du 15 décembre ; barre latérale bleu nuit, encart « Mode démo », silhouettes schématiques.

**À savoir** : sur plusieurs captures « téléphone » pleine page de la refonte (séances, envoi, programme, admin), la barre d'onglets en bas apparaît au milieu de la page : artefact de capture pleine hauteur, pas un défaut ; préférer les captures « ordinateur » ou recadrer. `refonte-interface.md` indique des captures prises en mode démo à 1280 et 390 px.

| Fichier | Ce qu'il montre | Section du rapport |
|---|---|---|
| `refonte-connexion-ordinateur.png` | Page de connexion v0.2 : descente de squat décomposée sur fond bleu nuit, formulaire, comptes de démo en un clic (mock) | Présentation de l'interface ; authentification |
| `refonte-connexion-telephone.png` | Même page en largeur téléphone (780 px), illustration au-dessus du formulaire | Mobile |
| `refonte-patient-seances-ordinateur.png` | « Mes séances » : sélecteur de séances, chronophotographie (silhouette 2 « à corriger »), « Revoir le geste », mot du kiné, « Cette semaine » (0 séance sur 3) | Espace patient ; résultat de l'analyse |
| `refonte-patient-seances-telephone.png` | Même écran sur téléphone (barre d'onglets au milieu : artefact) | Mobile |
| `refonte-patient-programme-ordinateur.png` | « Mon programme » : geste attendu (schéma), séries et fréquence, consignes du kiné, conseils de cadrage | Espace patient |
| `refonte-patient-programme-telephone.png` | Même page sur téléphone | Mobile |
| `refonte-patient-envoi-ordinateur.png` | « Nouvelle vidéo » : étapes, exercice (Abduction grisée « Pas dans votre programme »), consignes, zone de dépôt, consentement, bouton désactivé avec la liste de ce qui manque | Envoi direct de la vidéo |
| `refonte-patient-envoi-telephone.png` | Même page avec « Filmer maintenant » et « Choisir une vidéo » | Mobile ; envoi |
| `refonte-kine-ordinateur.png` | Fiche de Patient Un : tableau, séance du 12 novembre, commentaire avec puce « + Conseil », matrice « Erreurs au fil des séances », programme avec boutons − / + | Espace kiné |
| `refonte-kine-telephone.png` | Même fiche sur téléphone (long défilement) | Mobile |
| `refonte-kine-resultat-ordinateur.png` | Résultat complet vu par le kiné : « Revoir le geste », message C5, angle 128°, commentaires, formulaire | Espace kiné ; résultat |
| `refonte-kine-resultat-telephone.png` | Même écran sur téléphone | Mobile |
| `refonte-admin-ordinateur.png` | Statistiques : 3 utilisateurs actifs, 19 vidéos (+40 %), 7,8 min, 1 kiné, histogramme sur 4 semaines, « Kiné 1 » | Espace admin (statistiques seulement) |
| `refonte-admin-telephone.png` | Statistiques sur téléphone (onglets au milieu : artefact) | Mobile ; admin |
| `kine-accueil-ordinateur.png` | v0.1 mock : « Mes patients », 2 patients, 6 vidéos à consulter, 3 analyses en cours, aperçu de Patient Deux | Historique ; à éviter (remplacée) |
| `kine-accueil-telephone.png` | v0.1 mock : vue d'ensemble puis liste des patients sur téléphone | Historique |
| `kine-patient-ordinateur.png` | v0.1 mock : fiche de Patient Un, tableau à 6 colonnes avec statuts En attente / Analyse en cours / terminée / Échec | Historique ; badges de statut |
| `kine-patient-tablette.png` | v0.1 mock : même fiche à 768 px, en cartes | Responsive |
| `kine-patient-telephone.png` | v0.1 mock : fiche en cartes sur téléphone | Responsive |
| `kine-resultat-ordinateur.png` | v0.1 mock : résultat d'un squat (3 répétitions, 2 correctes), conseil du feedback, commentaire | Historique ; résultat |
| `kine-resultat-telephone.png` | v0.1 mock : vidéo « En attente », « Cette page se met à jour toute seule » | Polling (état d'attente) |
| `kine-commentaire-ordinateur.png` | v0.1 mock : résultat avec 3 commentaires, formulaire, « Commentaire envoyé » | Commentaires |
| `kine-commentaire-telephone.png` | v0.1 mock : fin du résultat, commentaires et formulaire sur téléphone | Commentaires ; mobile |
| `kine-programme-ordinateur.png` | v0.1 mock : « Commenter la séance du 12 nov. », programme enregistré (4×12, 5 fois ; 2×8, 3 fois), « Programme enregistré » | Programme |
| `kine-programme-telephone.png` | v0.1 mock : champ Séries à 0, message « De 1 à 10 séries. » (validation par les bornes du contrat) | Validation ; programme |
| `patient-programme-ordinateur.png` | v0.1 mock : carte « Mon programme » au-dessus de la liste des vidéos | Historique ; programme |
| `patient-programme-telephone.png` | v0.1 mock : même carte sur téléphone | Mobile |
| `reel-patient-liste.png` | v0.1 **API réelle** : « Vidéo envoyée. L'analyse va démarrer », 4 vidéos « Analyse terminée » | Bascule sur l'API réelle |
| `reel-patient-resultat.png` | v0.1 **API réelle** : résultat 3 répétitions, « La vidéo annotée n'est pas encore disponible » | Résultats réels ; limite vidéo annotée |
| `reel-patient-telephone.png` | v0.1 **API réelle** : « Mon programme » (4×12, 2×8) et liste sur téléphone | Mobile ; réel |
| `reel-kine-commentaire.png` | v0.1 **API réelle** : résultat avec commentaire créé par le test | Commentaires réels |
| `reel-kine-programme.png` | v0.1 **API réelle** : fiche, tableau, commentaire, programme mis à jour | Programme réel |
| `reel-api-injoignable.png` | v0.1 **API coupée** : message « Le serveur ne répond pas ; … » avec « Réessayer », deux fois (programme et liste) | Scénario API injoignable |

Aucune capture ne montre le déploiement en ligne sur Vercel : les fichiers `vercel-*.png` annoncés dans `deploiement-vercel.md` n'existent pas dans `captures/` (non confirmé dans le dépôt). Toutes les captures de la refonte sont en **mode démo**, pas en API réelle ; le journal indique cependant un parcours réel de la refonte (12/12) sans capture associée.


![Connexion (refonte v0.2, mode démo)](../images/captures/refonte-connexion-ordinateur.png)
*Connexion (refonte v0.2, mode démo)*

![Envoi d'une vidéo (mode démo)](../images/captures/refonte-patient-envoi-ordinateur-haut.png)
*Envoi d'une vidéo (mode démo)*

![Mes séances : résultat par répétition (mode démo)](../images/captures/refonte-patient-seances-ordinateur-haut.png)
*Mes séances : résultat par répétition (mode démo)*

![Fiche d'un patient côté kiné (mode démo)](../images/captures/refonte-kine-ordinateur-haut.png)
*Fiche d'un patient côté kiné (mode démo)*

![Statistiques d'usage, espace admin (mode démo)](../images/captures/refonte-admin-ordinateur.png)
*Statistiques d'usage, espace admin (mode démo)*

![Résultat réel, API réelle (design antérieur à la refonte)](../images/captures/reel-patient-resultat.png)
*Résultat réel, API réelle (design antérieur à la refonte)*

![API injoignable : message et bouton « Réessayer »](../images/captures/reel-api-injoignable.png)
*API injoignable : message et bouton « Réessayer »*

# 8. Difficultés rencontrées et solutions

Source : `docs/journal/M5.md` et `frontend/docs/obstacles-et-decisions.md` (42 obstacles numérotés, cités par numéro).

| Date / tâche | Difficulté | Solution |
|---|---|---|
| 14 nov., M5.3 (obstacles 1-4) | Next.js 16 a supprimé `next lint` ; règle React 19 `set-state-in-effect` ; adresse d'API en dur dans `config.ts` | ESLint 9 ; `useSyncExternalStore` ; plus aucune adresse par défaut (`CONFIG_ERROR`) |
| 14 nov., M5.4 (obstacles 6-7) | Turbopack gardait le mock (et les mots de passe de démo) dans le build réel ; aucun test | `NEXT_PUBLIC_MOCK` lu à l'endroit de l'import dynamique ; Vitest ajouté |
| 14 nov., M5.5 (obstacles 8-10, 14) | `useSearchParams` exige `Suspense` ; contraste du texte orange (~3:1) ; « session expirée » après une déconnexion volontaire ; SonarQube en échec (promesse sans `.catch`) | `Suspense` ; `warn-dark` ; le gestionnaire ne fait rien sans session ; `.catch()` |
| 14 nov., M5.6 et M5.8 (obstacles 11-13, 15) | Pas de vidéo de test ; audit mobile faussé par la session par onglet ; serveur de dev instable ; « last analysis failed » SonarQube | Vidéo de 2,5 s fabriquée hors dépôt ; un onglet par rôle ; vérifications sur le build de production ; branches poussées une par une |
| 23 nov., M5.9 (obstacles 16-21) | Build refusé (Next.js 16.4.3, avis de sécurité) ; résultats absents de `GET /videos` ; pas d'info « vu » ; défilement horizontal à 360/768 px | Next.js 16.4.6 ; 3 requêtes au plus et cache ; `localStorage` ; tableau dès 1024 px |
| 25 nov., M5.10 (obstacles 22-25) | Pas de `GET` du programme pour le kiné ; routes M4.11 pas encore livrées | `api.getPatientProgram` unique (mock/réel/inconnu) ; mock servant de référence ; proposition de PR « contrat » C2 v1.1 |
| 26 nov., M5.11 (obstacles 26-32) | API en Docker sans `ai/` ni `data/catalogs/` ; 409 `EXERCISE_NOT_IN_PROGRAM` absent de C2 ; message « session expirée » perdu à cause de `RoleGuard` ; `annotated_video_url` toujours `null` | API lancée sans Docker ; exercices du programme seuls proposés ; `clearSession("expired")` et `loginPath()` ; emplacement « pas encore disponible » |
| 29 nov., M5.12 (obstacles 33-37) | API de la VM hors ligne ; contenu mixte ; mots de passe de démo valables sur l'API publique ; préversions et CORS | HTTPS obligatoire (bandeau) ; `DEMO_MODE=0` demandé à M1/M4 ; préversions en mode démo ; pas de CSP |
| 15 déc., refonte (obstacles 38-42) | Prototype non conforme aux contrats (routes, courbe d'angle, objectif chiffré, noms) ; comptes admin bloqués ; contraste du rose (4,1:1) ; défilement horizontal à 360 px | Apparence reprise, code non copié, tableau « élément du design → source → décision » ; page « Comptes » d'attente ; rose foncé `#B02457` (≈ 6:1) ; bloc `sr-only` |
| 20 déc., e-mail (journal) | Expression régulière signalée par SonarQube (retours arrière) | Fonction `isEmail` à temps proportionnel (voir 5.5) |
| 20 déc., M5.20 | Couverture à mesurer comme SonarQube | `@vitest/coverage-v8` 5.1.0 ; tous les fichiers de `src/` comptent |
| 10 nov., M5.19 | Promesses non gérées signalées par SonarQube dans les pages admin, kiné, patient | `.catch` et message d'erreur (assistant : Antigravity, selon le journal) |

# 9. Tests, validation et résultats

**Tests Vitest (comptage du 21 décembre 2026).**

| Mesure | Valeur | Source |
|---|---|---|
| Fichiers de tests | **12** (`src/**/*.test.ts`) | `find` |
| Lignes `it(` et `it.each(` littérales | 105 (réparties : mock 22, refonte 15, kine 11, real-api 10, program 8, results 8, video-checks 8, auth 6, data 6, api-error 4, session 4, format 3) | `grep` |
| Tests exécutés | **165 réussis** (12/12 fichiers), durée 483 ms | `npx vitest run` lancé en lecture seule |
| Tests annoncés par le journal | 147 au 20 décembre (M5.20) | `docs/journal/M5.md` ; la fonction `isEmail` (même jour) en a ajouté d'autres |

L'écart entre 105 lignes et 165 tests vient des `it.each` (cas multiples) : l'ordre de grandeur du nombre de tests est celui d'exécution, 165. Aucun test de composant React : la logique est testée sans navigateur, les composants sont vérifiés à la main et par audit (obstacle 7).

**Couverture (M5.20).** Journal : 12 fichiers et 147 tests au vert, couverture **39,4 % des lignes** (1 510 lignes, pages React comprises, parce que tous les fichiers de `src/` comptent, comme dans SonarQube). Le rapport local `coverage/lcov.info` (non versionné, 21 déc. 20:16) donne 599 lignes couvertes sur 1 514, soit 39,6 %. La Quality Gate de SonarQube demande 80 % sur le **nouveau** code (plus de 20 lignes) : un nouveau module de logique vient avec son fichier `*.test.ts`. La CI (`ci.yml`) lance `npm test -- --coverage` si `@vitest/coverage-v8` est installé, conserve `coverage/lcov.info` et le lit dans SonarQube.

**Typecheck et autres commandes.** `npm run typecheck` (TypeScript strict) et `git diff --exit-code src/types/contracts.ts` tournent en CI, ainsi que `npm run build` avec `NEXT_PUBLIC_MOCK=1`. `npm run lint` : au vert d'après les journaux, mais **aucune étape `lint` dans le job frontend de `ci.yml`** (non confirmé dans le dépôt que M1 l'ait ajoutée). Le texte de `mobile-et-qualite.md` (« npm test … en CI : non ») est antérieur à M1.37 : le job exécute désormais les tests.

**Parcours et audits (journal).** M5.8 : audit de 8 pages à 5 largeurs, connexion 19/19, envoi 16/16, résultats 21/21 ; M5.9 : 40/40 ; M5.10 : 44/44 ; M5.11 : `smoke-api.mjs` 20/20 et parcours réel 36/36 ; M5.12 : 13/13 ; refonte : démo 49/49, réel 12/12, audit de 10 pages sans problème. Playwright et Chromium sont installés **hors du dépôt** : ces parcours ne sont pas rejouables depuis le dépôt.

**Test utilisateur.** Le rôle « test utilisateur » est attribué à M5 (`docs/CONTEXT.md`, titre du journal M5). **Aucun protocole, participant, résultat ni tâche de test utilisateur n'est documenté** : aucune entrée du journal M5, aucune tâche M5 des sprints 0 à 3 (non confirmé dans le dépôt). Seule mention : le journal M3 (« si le test utilisateur montre… »), comme chose à venir. `mobile-et-qualite.md` renvoie lui-même « pas de test sur un vrai téléphone ni avec un lecteur d'écran ; à faire lors du test utilisateur ». À dire au jury : anticipé, non documenté.

**Déploiement.** `deploiement-vercel.md` (29 novembre) : interface en ligne en mode démo, API de la VM alors hors ligne. `docs/sprints/sprint-2.md` : « Vercel sur l'API de la VM depuis le 2026-12-14 », vérifications en ligne faites par M1 (`smoke-api.mjs` 20/20 avec l'origine Vercel), M5 devant les refaire et confirmer. La confirmation par M5 n'est pas documentée (non confirmé dans le dépôt).

# 10. Limites et perspectives

- **Vidéo annotée** : l'API renvoie encore `annotated_video_url=None` (`backend/app/routers/videos.py:146`) ; tâches M4.16 et M5.14 non cochées. Une balise `<video>` ne peut pas envoyer `Authorization` : il faudra une URL signée. En attendant, « Revoir le geste » utilise une silhouette animée.
- **Silhouettes** : schématiques (calculées depuis l'exercice, `key_angle_deg` et les codes C5), annoncées comme telles ; pas la vraie pose. Pas de courbe d'angle ni d'objectif chiffré (absents de C4). Perspective proposée : `angle_trace` facultatif (C4 v1.1) et seuil de référence par exercice validé par un kiné.
- **Comptes admin** : page « Comptes » d'attente ; `GET`/`PATCH /admin/users` sans format dans C2 (M4.17 puis M5.13, non cochées). Les kinés sont « Kiné 1, 2… » (aucun nom).
- **Ajout d'un patient** : absent de l'interface (`POST /kine/patients` existe dans C2) ; tâche M5.15 non cochée, manque constaté à la mise en ligne (`sprint-2.md`).
- **Programme lisible par le kiné** : pas de `GET /kine/patients/{id}/program` dans C2 ; la route existe dans l'API mais n'est pas utilisée tant que C2 ne la décrit pas.
- **« Nouvelles vidéos »** : approximation dans le `localStorage` (propre à l'appareil). Une vraie solution demande une information côté API.
- **Jeton** dans le `sessionStorage` : lisible par un script injecté (XSS) ; défenses : React échappe le texte, aucun HTML brut (aucun `dangerouslySetInnerHTML` dans `src/`), aucun script tiers, durée bornée côté API. Cookie `httpOnly` à rediscuter avec M4.
- **Pas de Content-Security-Policy** ; **polling** à 5 s ; **couverture** 39,4 % ; pas de tests de composants ; accessibilité vérifiée par audit automatique seulement.
- **Documentation en partie périmée** : `espace-patient.md` décrit des composants supprimés par la refonte (`VideoList`, `RepetitionList`…) ; l'obstacle 31 est dépassé (`backend/app/routers/admin.py` existe) ; le commit « M5.13: refonte » ne correspond pas à M5.13 du sprint 3 (comptes admin, non fait).
- **Perspectives** : test utilisateur réel, lecteur de vidéo annotée, gestion des comptes, ajout de patient, CSP, couverture vers 80 % sur le nouveau code.

# 11. Questions probables du jury et réponses

**Q1. Pourquoi Next.js et pas Streamlit ?**

Le cours attendait Streamlit, mais l'application a trois rôles et un envoi de vidéo depuis un smartphone. Streamlit gère mal les rôles et le mobile, et deux frontends auraient doublé la maintenance. Le professeur a approuvé le remplacement (décision 0005). Le backend est resté en Python : tout passe par l'API.

**Q2. Qu'est-ce que l'App Router ?**

C'est le système de routes de Next.js fondé sur les dossiers de `src/app/` : chaque dossier est une adresse, avec un `layout.tsx` partagé. Nous l'utilisons pour les espaces `/patient`, `/kine`, `/admin`, dont chaque layout contient la garde de rôle. Les paramètres d'adresse (`params`) sont des promesses en Next.js 16.

**Q3. Où est stocké le jeton, et est-ce sûr ?**

Dans le `sessionStorage` de l'onglet : effacé à la fermeture, jamais envoyé automatiquement. Limite assumée : un script injecté (XSS) pourrait le lire ; nous la réduisons (React échappe le texte, aucun HTML brut ni script tiers, jeton à durée limitée). Le cookie `httpOnly` est écarté : deux domaines, et C2 renvoie le jeton dans le corps.

**Q4. La garde de rôle protège-t-elle les données ?**

Non, c'est un confort d'interface. Le vrai contrôle est fait par l'API à chaque route (C2) : un patient qui forcerait l'adresse d'un autre patient reçoit 404. La garde évite seulement d'afficher la mauvaise page et d'envoyer des appels inutiles.

**Q5. À quoi sert le mode mock ?**

À développer et démontrer sans backend (`NEXT_PUBLIC_MOCK=1`) : il lit les exemples officiels des contrats et reproduit les règles de l'API (droits, erreurs 403, 404, 409, 422). Il sert de plan B de démonstration et de base des tests. En build réel, son code et les mots de passe de démo ne sont pas inclus.

**Q6. Comment la vidéo arrive-t-elle à l'API ?**

Directement du navigateur vers `POST /videos` en multipart, avec `XMLHttpRequest` pour la barre de progression et l'annulation. Jamais par une route Next.js, car Vercel limite les requêtes à 4,5 Mo alors qu'une vidéo peut faire 50 Mo. L'API doit autoriser l'origine du frontend (CORS, `ALLOWED_ORIGINS`).

**Q7. Comment l'interface sait-elle que l'analyse est terminée ?**

Par appels répétés : toutes les 5 s, tant qu'une vidéo est en attente ou en cours, puis plus rien. Le minuteur est relancé après chaque réponse, pour ne pas empiler les requêtes. Nous n'avons pas de WebSocket : C2 n'en prévoit pas, et le polling est simple et suffisant pour une analyse de quelques secondes.

**Q8. Comment garantissez-vous que les types suivent les contrats ?**

Les types sont générés à partir du schéma JSON exporté des modèles Pydantic (`npm run gen:types`) et jamais édités à la main. La CI échoue si `src/types/contracts.ts` diffère du schéma. Les bornes de saisie (séries, répétitions, 2000 caractères) sont lues dans le schéma, pas recopiées.

**Q9. Que voit l'administrateur ?**

Uniquement des statistiques agrégées (`UsageStats`) : utilisateurs actifs, vidéos, minutes, activité par kiné et par semaine. Jamais de vidéo, de résultat, de commentaire ni de nom de patient. Les kinés sont affichés « Kiné 1 », « Kiné 2 », car l'API n'envoie pas de nom sur `/admin/*`. Un encart le rappelle à l'écran.

**Q10. Comment avez-vous traité l'accessibilité ?**

Contrastes AA, focus clavier visible, libellés reliés aux champs (`aria-invalid`, `aria-describedby`), statut jamais indiqué par la seule couleur, `prefers-reduced-motion`, lien « Aller au contenu ». Vérifié par audit automatique ; pas de test avec un lecteur d'écran.

**Q11. Que se passe-t-il si l'API est éteinte ?**

Un message unique, « Le serveur ne répond pas ; il est peut-être en train de démarrer », avec « Réessayer » (réseau coupé, délai de 20 s, CORS refusé, 502/503/504). La VM Azure est en Spot et peut s'arrêter. Plan B : mode démo.

**Q12. Pourquoi les silhouettes ne sont-elles pas la vraie pose ?**

Le contrat C4 ne fournit qu'un angle clé par répétition, pas les points du squelette. Les silhouettes sont calculées depuis l'exercice, l'angle et les codes d'erreur, et annoncées « schématiques » à l'écran. Nous n'avons rien inventé : la vraie vidéo annotée sera lue quand l'API la servira.

**Q13. D'où viennent les messages de correction ?**

Du champ `feedback` renvoyé par l'API (catalogue C5 traduit par le backend). Le frontend ne les recopie pas ; sans feedback pour un code, il affiche un repli neutre. Même principe pour le mock, qui lit les catalogues convertis par `sync-contracts.mjs`.

**Q14. Qu'est-ce que le contrat C7 et à quoi sert-il ?**

Ce sont les données de démonstration : 1 admin, 1 kiné, 2 patients rattachés, 1 programme par patient, avec des mots de passe de démonstration. Le backend les charge en mode démo, le frontend les lit en mode mock. M5 en est propriétaire ; M4 et M1 sont consommateurs. Fichiers : `seed.py` et `seed.json`.

**Q15. Combien de tests et quelle couverture ?**

12 fichiers de tests Vitest et 165 tests réussis à la date du 21 décembre (147 annoncés par le journal le 20 décembre, avant l'ajout de la vérification d'e-mail). Couverture : 39,4 % des lignes, tous fichiers confondus (pages React comprises). La Quality Gate de SonarQube vise 80 % sur le nouveau code.

**Q16. Qu'avez-vous appris du test utilisateur ?**

À dire franchement : le dépôt ne documente pas de test utilisateur réalisé. Il est prévu dans le rôle de M5 et mentionné comme perspective, mais je ne peux pas citer de résultat. Ce que nous avons fait : audits automatiques sur 5 largeurs, parcours scriptés en mode démo et en mode réel.

**Q17. Pourquoi avoir refait l'interface en décembre ?**

Pour appliquer une direction visuelle plus lisible (design v0.2) : chronophotographie, une silhouette par répétition, bleu pour correct et rose pour à corriger, jamais seul (icône et libellé). L'architecture n'a pas changé ; chaque élément du design hors contrat a été écarté et justifié (courbe d'angle, objectif chiffré, noms de kinés).

**Q18. Comment le frontend est-il déployé ?**

Sur Vercel, par déploiement Git : une préversion par branche, la production à la fusion sur `main`. Variables `NEXT_PUBLIC_MOCK=0` et `NEXT_PUBLIC_API_URL` en HTTPS, figées au build (Redeploy après changement). M1 gère le projet, M5 le contenu. En-têtes de sécurité dans `next.config.ts` ; pas de CSP pour l'instant.

# 12. Questions pièges et erreurs à éviter

1. **« Le RoleGuard sécurise l'application. »** Faux. C'est de l'ergonomie ; la sécurité est dans l'API, qui vérifie le rôle à chaque route. Dire « garde d'interface ».
2. **« Le jeton est dans un cookie httpOnly. »** Faux : `sessionStorage`, une session par onglet ; un lien ouvert dans un nouvel onglet demande de se reconnecter. Reconnaître la limite XSS.
3. **« La vidéo passe par Vercel / par une route Next.js. »** Faux : directe du navigateur vers l'API (Vercel limite à 4,5 Mo). Le projet n'a aucune route API.
4. **« Le temps réel est fait avec des WebSocket. »** Faux : polling toutes les 5 s, uniquement tant qu'une vidéo est en attente ou en cours.
5. **« Le test utilisateur a donné tel résultat. »** Piège : rien n'est documenté. Répondre « prévu, non documenté dans le dépôt », sans inventer de chiffre ni de retour.
6. **« Les silhouettes montrent la pose réelle de la personne. »** Faux : schématiques, calculées depuis l'angle clé. La vidéo annotée n'est pas encore servie par l'API (`annotated_video_url` à `null`).
7. **« La couverture est de 80 %. »** Faux : 39,4 % au total ; 80 % est le seuil de la Quality Gate sur le **nouveau** code. Et « 147 tests » est la valeur du 20 décembre ; 165 à l'exécution du 21 décembre.
8. **« L'admin peut gérer les comptes, voir les noms ou les vidéos. »** Faux : statistiques agrégées seulement ; page « Comptes » d'attente (M4.17 puis M5.13 non faits) ; kinés anonymisés « Kiné 1 ». Autre piège voisin : « Streamlit a été refusé par le professeur » : faux, le remplacement a été **approuvé** par le professeur.

# 13. Discours oral (≈ 2 minutes, ≈ 300 mots)

Bonjour. Je suis M5 : j'ai réalisé le frontend de Coach Kiné, l'interface web que voient le patient, le kiné et l'administrateur, et je suis propriétaire du contrat C7, les données de démonstration.

Nous avons choisi Next.js, avec TypeScript et Tailwind, à la place de Streamlit, avec l'accord de notre professeur : trois rôles et un envoi de vidéo depuis un téléphone demandaient un vrai framework web. Le backend reste en Python ; l'interface n'est qu'un client de l'API.

Trois idées structurent le code. Premièrement, les types viennent des contrats : ils sont générés à partir du schéma, jamais écrits à la main, et la CI vérifie qu'ils sont à jour. Deuxièmement, un client d'API unique : les pages ne savent pas si elles parlent à la vraie API ou au mode mock, qui lit les exemples officiels des contrats. Ce mode nous a permis de travailler sans attendre le backend et sert de plan B en démonstration. Troisièmement, la vidéo part directement du navigateur vers l'API, jamais par Next.js ni Vercel, qui limite les requêtes à 4,5 mégaoctets ; l'avancement de l'analyse est suivi par un appel toutes les 5 secondes tant qu'elle n'est pas terminée.

Le patient filme, envoie, et voit répétition par répétition ce qu'il faut corriger. Le kiné commente et règle le programme. L'administrateur ne voit que des chiffres agrégés, jamais de contenu.

Nous avons rencontré des difficultés réelles : le mock qui restait dans le build, une session expirée mal signalée, une expression régulière que SonarQube jugeait dangereuse, remplacée par une fonction plus sûre. Aujourd'hui : 12 fichiers de tests, 165 tests au vert, une couverture globale de 39 % que nous voulons augmenter.

Limites honnêtes : la vidéo annotée n'est pas encore servie par l'API, les silhouettes sont schématiques, la gestion des comptes admin attend le contrat, et le test utilisateur n'est pas encore documenté. Merci, je suis prêt pour vos questions.

# 14. Checklist de maîtrise

- [ ] Je sais dire ce que M5 possède : `frontend/`, contrat C7, test utilisateur ; et ce qu'il consomme : C2, C4, C5.
- [ ] Je peux décrire les trois espaces et les routes de chacun.
- [ ] Je sais pourquoi Next.js (App Router) remplace Streamlit, avec l'accord du professeur (décision 0005).
- [ ] Je peux expliquer le flux page → `api.ts` → mock ou `api-http.ts` → API.
- [ ] Je sais pourquoi `process.env.NEXT_PUBLIC_MOCK` est lu dans `api.ts` (import dynamique, mock absent du build réel).
- [ ] Je peux expliquer la session : `sessionStorage`, `useSyncExternalStore`, `ROLE_HOME`, `/login?expired=1`.
- [ ] Je sais que `RoleGuard` est une garde d'interface et que l'API fait le vrai contrôle.
- [ ] Je peux justifier `sessionStorage` face à `localStorage` et au cookie `httpOnly`, et donner la limite XSS.
- [ ] Je sais pourquoi l'envoi de vidéo est direct (4,5 Mo de Vercel) et pourquoi `XMLHttpRequest`.
- [ ] Je peux expliquer le polling (5 s, `setTimeout` relancé, arrêt à la fin).
- [ ] Je sais comment les types sont générés (schéma JSON → `gen:types`) et que la CI le vérifie.
- [ ] Je connais les contrôles avant envoi : MP4/MOV, 50 Mo, 60 s, exercice du programme, consentement.
- [ ] Je sais expliquer le message d'erreur unique « Le serveur ne répond pas… » et ses causes.
- [ ] Je sais ce que contient C7 (4 comptes, 2 liens, 2 programmes) et qui le consomme.
- [ ] Je peux dire pourquoi l'admin ne voit que des statistiques et pourquoi « Kiné 1 ».
- [ ] Je connais les chiffres : 12 fichiers de tests, 165 tests exécutés, 39,4 % de couverture, 33 captures.
- [ ] Je sais expliquer `isEmail` sans regex et le problème des retours arrière signalé par SonarQube.
- [ ] Je peux citer trois difficultés avec leur date et leur solution.
- [ ] Je peux dire clairement que le test utilisateur n'est pas documenté, sans inventer.
- [ ] Je connais les limites : vidéo annotée, silhouettes schématiques, comptes admin, ajout de patient, pas de CSP.

# 15. Faits chiffrés vérifiés

| Fait | Valeur | Source |
|---|---|---|
| GitHub de M5 | `Othmanno` | `.github/CODEOWNERS` |
| Fichiers de tests Vitest | 12 | `find frontend/src -name '*.test.ts'` |
| Lignes `it(`/`it.each(` littérales | 105 | `grep` par fichier |
| Tests exécutés (21 déc. 2026) | 165 réussis, 12/12 fichiers, 483 ms | `npx vitest run` |
| Tests annoncés (20 déc.) | 147 | `docs/journal/M5.md`, M5.20 |
| Couverture des lignes | 39,4 % (1 510 lignes) ; rapport local 599/1 514 = 39,6 % | journal M5.20 ; `coverage/lcov.info` |
| Objectif Quality Gate | 80 % sur le nouveau code (> 20 lignes) | journal M5.20 |
| Fichiers source | 55 `.tsx`, 32 `.ts` hors tests (dont `contracts.ts`, 423 lignes) ; ≈ 7 760 lignes hors types, tests compris | `find`, `wc -l` |
| Versions installées | Next.js 16.4.6, React 19.3.1, Tailwind 4.3.3, TypeScript 5.9.3, Vitest 5.1.0, ESLint 9.39.5 | `frontend/node_modules/*/package.json` |
| Intervalle de polling | 5 000 ms | `POLL_INTERVAL_MS`, `lib/results.ts:27` |
| Délai des requêtes JSON | 20 000 ms | `REQUEST_TIMEOUT_MS`, `lib/api-http.ts:8` |
| Requêtes simultanées de résumés | 3 | `MAX_CONCURRENT`, `lib/video-details.ts:14` |
| Limites de vidéo | ≤ 60 s, ≤ 50 Mo (50 × 1024 × 1024 octets), `.mp4`/`.mov` | `lib/constants.ts` |
| Limite Vercel citée | 4,5 Mo par requête | décision 0005, `deploiement-vercel.md` |
| Bornes du programme | séries 1–10, répétitions 1–50, fréquence 1–14 | `sync-contracts.mjs`, `program.test.ts`, captures |
| Commentaire | 1 à 2000 caractères | `contract-limits.ts` |
| C7 | 4 comptes, 2 liens, 2 programmes | `contracts/examples/seed.json` |
| Captures | 33 PNG : 11 `kine-`, 2 `patient-programme-`, 6 `reel-`, 14 `refonte-` | `ls frontend/docs/captures` |
| Obstacles documentés | 42 numérotés + tableau de décisions | `obstacles-et-decisions.md` |
| Vérifications du journal | 36/36 (réel M5.11), 49/49 (démo refonte), 12/12 (réel refonte), 20/20 (`smoke-api.mjs`) | `docs/journal/M5.md` |
| Équivalence de `isEmail` | mêmes réponses sur 349 525 chaînes ; 1,3 s contre 0,01 ms sur 40 000 caractères | journal du 20 déc. |
| Commits touchant `frontend/` | 22 (dont M5.3 à M5.12, refonte, M5.20, e-mail) | `git log -- frontend` |
| URL de production | `https://coach-kine.vercel.app` ; API `https://coach-kine.francecentral.cloudapp.azure.com` | `docs/CONTEXT.md`, `deploiement-vercel.md` |
| Vidéo annotée côté API | `annotated_video_url=None` | `backend/app/routers/videos.py:146` |

**Points non confirmés dans le dépôt** : (1) tout test utilisateur réalisé (protocole, participants, résultats) ; (2) la confirmation par M5 des vérifications en ligne après la bascule du 14 décembre ; (3) l'ajout de `npm run lint` au job frontend de la CI ; (4) le mode (démo ou réel) actuel de la production Vercel au jour de la soutenance ; (5) la présence d'une capture de la version en ligne (`vercel-*.png` annoncées, absentes) ; (6) l'application du contrat C7 comme PR « contrat » dédiée (le journal ne mentionne que la revue du 6 novembre).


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
