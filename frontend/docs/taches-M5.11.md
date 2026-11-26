# Tâche M5.11 — Bascule du mode mock vers l'API réelle ; `npm run typecheck` au vert (Sprint 2)

| | |
|---|---|
| Branche | `m5/M5.11-bascule-api-reelle` |
| Dépend de | M5.8, M4.9, M4.10 (et M4.11, fusionnées) |
| Débloque | M5.12 (déploiement Vercel) |
| Périmètre | toute l'interface existante sur la vraie API locale, sans casser le mode démo ; aucun déploiement |

Détail : [bascule-api-reelle.md](bascule-api-reelle.md) (lancement, tableau route par route, erreurs, dépannage,
valeurs Vercel). Obstacles : n° 26 à 32 de [obstacles-et-decisions.md](obstacles-et-decisions.md).

## Fait

- **Comparaison route par route** du client avec l'API réelle (`openapi.json`, appels directs, navigateur) :
  conforme à C2 sauf les écarts listés (409 hors programme, 422 pour un identifiant mal formé, vidéo annotée
  `null`, `/admin/usage` absent, route de lecture du programme hors contrat).
- **Client** : délai de 20 s sur les requêtes JSON (`TIMEOUT`) ; un seul message pour API injoignable, endormie ou
  derrière une passerelle 502 / 503 / 504 (« Le serveur ne répond pas ; il est peut-être en train de démarrer… ») ;
  adresse de l'API vérifiée (http/https complète).
- **Configuration** : `configProblem()` et bandeau « Configuration incomplète » en mode réel sans adresse valide ;
  `frontend/.env.example` documente les trois configurations (démo, API locale, Vercel).
- **Envoi** : seuls les exercices du programme sont proposés (`GET /me/program`), l'unique exercice prescrit est
  choisi d'office, envoi bloqué sans programme ; 409 `EXERCISE_NOT_IN_PROGRAM` traduit ; même règle dans le mock.
- **Affichage** : vidéo introuvable pour 404 et 422 ; connexion : 422 = « E-mail ou mot de passe incorrect. » ;
  page admin avec message « statistiques pas encore disponibles » et « Réessayer ».
- **Session expirée** (bogue visible seulement en mode réel) : retour à `/login?expired=1` avec le message, sans
  boucle (`clearSession("expired")`, `loginPath()`).
- **Script** `scripts/smoke-api.mjs` (lecture seule, sans dépendance, hors CI) : 20 contrôles sur l'API locale.
- **Tests** : 130 (112 avant) : configuration, messages, exercices autorisés, 409 du mock, session expirée.

## Critères vérifiés

| Critère | Résultat |
|---|---|
| `npm run gen:types` sans différence ; `typecheck`, `lint` | au vert |
| `npm test` | 130 tests |
| `npm run build` en mode démo (`NEXT_PUBLIC_MOCK=1`) et en mode réel (`NEXT_PUBLIC_MOCK=0`, `NEXT_PUBLIC_API_URL=http://localhost:8000`) | au vert ; aucun mot de passe de démo dans le build réel |
| `node scripts/smoke-api.mjs http://localhost:8000` | 20 / 20 |
| Parcours en mode réel (Chromium, build de production, API locale `AI_MODE=stub`) : patient 1 → programme → envoi d'une vraie vidéo MP4 → statut `pending` → « Analyse terminée » sans recharger → résultat (C5) ; refus .txt, 51 Mo (frontend) et fichier illisible (415 de l'API) ; kiné → patients → vidéo envoyée → commentaire → programme ; patient 1 voit commentaire et programme ; patient 2 : vidéo de patient 1 introuvable ; admin renvoyé ; 401 ; API coupée et 503 ; 360 px | 36 / 36 |
| Mode démo après la bascule : parcours M5.10 et audit de 9 pages à 5 largeurs | 44 / 44, aucun problème |
| Seuls `frontend/` et `docs/journal/M5.md` modifiés ; dépendances inchangées ; aucun `.env`, `openapi.json` ni vidéo versionnés | OK |

## Fichiers principaux

`src/lib/{api-error,api-http,config,results,usePolledData,auth,session,my-program,video-checks,comments,program}.ts`,
`src/lib/real-api.test.ts`, `src/components/layout/ConfigBanner.tsx`, `src/components/auth/{AuthProvider,RoleGuard}.tsx`,
`src/components/upload/{UploadForm,ExercisePicker}.tsx`, `src/components/video/VideoDetailView.tsx`,
`src/components/patient/MyProgram.tsx`, `src/app/admin/page.tsx`, `src/app/layout.tsx`, `src/lib/mock/api-mock.ts`,
`scripts/smoke-api.mjs`, `.env.example`, `docs/bascule-api-reelle.md`, `docs/captures/reel-*.png`.

## Reste pour la suite

- Rejouer le parcours avec l'API **dans Docker** quand l'image du backend contiendra `ai/` et `data/catalogs/` (M1).
- Brancher `getPatientProgram` sur `GET /kine/patients/{id}/program` après la PR « contrat » C2 v1.1.
- Lire la vidéo annotée quand l'API la servira (URL signée attendue).
- Page admin réelle quand `GET /admin/usage` sera livré.
- M5.12 : variables Vercel (`NEXT_PUBLIC_MOCK=0`, `NEXT_PUBLIC_API_URL=https://<API_DOMAIN>`), avec M1.
