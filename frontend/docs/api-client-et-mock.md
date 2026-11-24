# Client de l'API et mode mock

## Principe

Les pages et composants n'appellent **que** l'objet `api` de [`src/lib/api.ts`](../src/lib/api.ts) : jamais `fetch`,
jamais d'import de JSON, jamais d'URL. `api` délègue à l'une des deux implémentations de l'interface
`ApiBackend` ([`src/lib/api-backend.ts`](../src/lib/api-backend.ts)), choisie par `NEXT_PUBLIC_MOCK` :

| `NEXT_PUBLIC_MOCK` | Implémentation | Source des données |
|---|---|---|
| `0` | [`api-http.ts`](../src/lib/api-http.ts) | API FastAPI à `NEXT_PUBLIC_API_URL` |
| `1` | [`mock/api-mock.ts`](../src/lib/mock/api-mock.ts) | exemples officiels des contrats (`src/mocks/`) |

Le mock est chargé par **import dynamique**, et `process.env.NEXT_PUBLIC_MOCK` est lu directement à cet endroit :
Next.js remplace la variable par sa valeur au build, si bien qu'en mode réel le code du mock et les mots de passe
de démo **ne figurent pas dans le build** (vérifié : aucun chunk ne contient `INVALID_CREDENTIALS`).

## Fonctions exposées (contrat C2)

| Fonction | Route | Réponse |
|---|---|---|
| `api.login({ email, password })` | `POST /auth/login` | `TokenResponse` |
| `api.getMe(token?)` | `GET /me` | `UserOut` |
| `api.uploadVideo(file, exercise, { onProgress, signal, durationS })` | `POST /videos` (multipart) | `VideoOut` (`pending`) |
| `api.listVideos()` | `GET /videos` | `VideoOut[]` |
| `api.getVideo(id)` | `GET /videos/{id}` | `VideoDetail` |
| `api.listPatients()` | `GET /kine/patients` | `UserOut[]` (kiné, M5.9) |
| `api.addComment(videoId, { text })` | `POST /videos/{id}/comments` | `CommentOut` (Sprint 2) |
| `api.getUsage()` | `GET /admin/usage` | `UsageStats` (Sprint 2) |

Le jeton est lu dans la session ([`session.ts`](../src/lib/session.ts)) et envoyé en `Authorization: Bearer <jwt>`.
`getMe(token)` accepte un jeton explicite : il sert juste après la connexion, avant l'enregistrement de la session.
Les autres routes kiné / admin (`POST /kine/patients`, programmes, `/admin/users`) seront ajoutées avec leurs tâches :
C2 ne fixe pas encore le type de toutes leurs réponses, on ne les devine pas.

### Envoi de vidéo

`uploadVideo` part **directement du navigateur vers l'API** (`FormData`, champs `file` et `exercise`), jamais par
une route Next.js (Vercel limite les requêtes à 4,5 Mo). Il utilise `XMLHttpRequest`, seul moyen de suivre
l'avancement (`upload.onprogress`) ; `signal` permet d'annuler (erreur `ABORTED`).
Les noms `file` et `exercise` ne sont pas écrits dans C2 : **à confirmer par M4**.

## Types

Tous les types viennent de [`src/types/contracts.ts`](../src/types/contracts.ts), généré par `npm run gen:types`
depuis `contracts/schemas/coach_contracts.schema.json`. Ce fichier ne se modifie jamais à la main ; la CI échoue
s'il diffère du schéma. Quelques noms générés sont peu parlants : `Status2` = statut d'une vidéo
(`pending | processing | done | failed`), `Status1` = statut d'un `AnalysisResult` (`done | failed`).

## Erreurs

Toute erreur est une `ApiRequestError` ([`api-error.ts`](../src/lib/api-error.ts)) : `code` et `detail` du format
`ApiError` de C2, plus `status` (statut HTTP, `0` sans réponse).

| Situation | `code` | `status` |
|---|---|---|
| Réponse `ApiError` de l'API | celui de l'API (`FORBIDDEN`, `NOT_FOUND`…) | statut HTTP |
| Réponse d'erreur au format FastAPI par défaut (`{ detail }`) | déduit du statut (`VALIDATION_ERROR` pour 422…) | statut HTTP |
| Réseau coupé, API éteinte, CORS refusé | `NETWORK_ERROR` | 0 |
| `NEXT_PUBLIC_API_URL` absente en mode réel | `CONFIG_ERROR` | 0 |
| Envoi annulé | `ABORTED` | 0 |

**401 (session expirée) :** sur toute route sauf `/auth/login`, `api` appelle le gestionnaire enregistré par
`setUnauthorizedHandler` ; l'AuthProvider (M5.5) efface la session et renvoie vers `/login`.

## Données du mode mock

Source : `contracts/examples/*.json`, copiés dans `src/mocks/` par `scripts/sync-contracts.mjs` avant `dev`,
`build`, `typecheck` et `test` (dossier hors Git : la copie ne peut pas être périmée). Le même script convertit les
catalogues C5 (`data/catalogs/*.csv`) en `src/mocks/catalogs.json` : le mock y prend le `feedback`, comme le
backend.
[`mock/data.ts`](../src/lib/mock/data.ts) construit 9 vidéos (M5.9) ; chaque patient a plusieurs dates, un squat
terminé, une abduction terminée, un échec et une analyse en cours :

| Vidéo | Patient | Construite à partir de |
|---|---|---|
| `pending` squat, `processing` squat | Patient Un | `video_detail.json` : `id`, `status`, `uploaded_at` changés ; ni analyse, ni feedback, ni commentaire |
| `done` squat | Patient Un | `video_detail.json` tel quel (feedback et commentaire du kiné compris) |
| `failed` bras | Patient Un | `analysis_result_failed.json` (`NO_PERSON_DETECTED`) |
| `done` bras | Patient Un et Patient Deux | `analysis_result_done_arm_abduction.json` ; feedback tiré du catalogue du bras |
| `processing` bras | Patient Deux | sans analyse |
| `done` squat | Patient Deux | résultat construit : 4 répétitions, codes du catalogue du squat, `repetitions` et `correct` calculés |
| `failed` squat | Patient Deux | `LOW_VISIBILITY`, aucune répétition (règles C4) |

`data.test.ts` vérifie pour chaque vidéo les règles de C4 (cohérence des comptes, échec sans répétition) et de
C5 (codes du catalogue de l'exercice, message du feedback identique au catalogue).

Comportement du mock :
- **connexion** : e-mail et mot de passe comparés à `seed.json` ; jeton factice `mock-<id utilisateur>` ;
- **`GET /videos`** filtré et trié comme l'API (plus récentes d'abord) : un patient voit ses vidéos, le kiné celles
  de ses patients liés (`links`), l'admin reçoit `403 FORBIDDEN` ;
- **`GET /kine/patients`** : patients liés au kiné, par ordre alphabétique, sans mot de passe ; `403` pour les
  autres rôles ;
- **envoi** : avancement factice en 10 étapes (1,5 s), la vidéo est ajoutée au `sessionStorage` de l'onglet
  (sans le fichier) ; elle passe `pending` → `processing` après 6 s → `done` après 15 s, avec le résultat de
  l'exemple officiel de son exercice ;
- délai simulé de 250 ms par réponse ; chaque réponse est une copie (modifier une réponse ne change pas le mock).

**Mettre à jour les données :** modifier `contracts/examples/` (pull request « contrat », jamais dans `frontend/`),
puis `npm run sync`. Les tests `src/lib/mock/*.test.ts` vérifient que les variantes respectent C2 et C4.

## Tests

`npm test` (Vitest) : format des erreurs, comptes de démo, filtre par rôle, 4 états, progression d'un envoi,
annulation. Sous Windows, lancer depuis un terminal dont le chemin commence par `C:\` (voir obstacles).
