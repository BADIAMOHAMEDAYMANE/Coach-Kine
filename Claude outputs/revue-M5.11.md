# Revue de M5.11 — Bascule sur l'API réelle

| | |
|---|---|
| Branche | `m5/M5.11-bascule-api-reelle` (commit `3a0fb58`) |
| Relecteur | M1 |
| Date | 2026-11-26 |
| Environnement | macOS, API locale (`uvicorn`, SQLite, `DEMO_MODE=1`, `AI_MODE=stub`, `ALLOWED_ORIGINS=http://localhost:3000`), frontend `npm run dev` avec `NEXT_PUBLIC_MOCK=0` |

## Tests effectués

| Test | Résultat |
|---|---|
| `npm test` | ✅ 130 réussis (112 avant M5.11) |
| `npm run typecheck`, `npm run lint` | ✅ aucune erreur |
| `git status` après `npm run sync` (types régénérés) | ✅ aucun changement |
| `node scripts/smoke-api.mjs http://localhost:8000` | ✅ santé, connexions, `/me`, listes par rôle, droits (403), vidéo d'un autre patient (404) |
| Envoi `patient1` : exercices limités au programme, exercice unique présélectionné (`/patient/upload?exercise=squat`) | ✅ `POST /videos` 201, résultat affiché sans recharger |
| Session expirée (API relancée avec un nouveau `JWT_SECRET`) | ✅ retour à `/login?expired=1`, sans boucle |
| Page admin (`GET /admin/usage` absent, 404) | ✅ message « statistiques pas encore disponibles » et « Réessayer » |
| `/patient/videos/abc` (422 de l'API) | ✅ « vidéo introuvable » |
| `NEXT_PUBLIC_API_URL` sans `http://` | ✅ bandeau « Configuration incomplète » |
| API coupée pendant la navigation | ✅ « Le serveur ne répond pas ; il est peut-être en train de démarrer… » et « Réessayer » |
| Programme vide pour `patient2` (`PUT /kine/patients/{id}/program` avec `[]`) → envoi bloqué | ⏳ à confirmer à l'écran |

## Remarques

Aucune ne bloque la fusion.

1. **Message « serveur injoignable » affiché deux fois.** Sur `/patient`, la carte « Mon programme » et la liste « Mes vidéos » échouent chacune et affichent le même message. Proposition : un seul bandeau en haut de la page quand l'API ne répond pas, avec un seul bouton « Réessayer ».

2. **Programme du patient non relu côté kiné.** `getPatientProgram` (`src/lib/api-http.ts`) ne garde que le dernier enregistrement de l'onglet : après un rechargement, l'éditeur est vide. Le message orange (« le programme actuel du patient ne peut pas être affiché ; l'enregistrement remplacera son programme ») évite un écrasement à l'aveugle, mais le kiné ne voit pas ce qu'il remplace. M4.11 fournit déjà `GET /kine/patients/{id}/program` : à brancher dès que la PR « contrat » C2 v1.1 est acceptée (NOT_FOUND → « pas encore de programme »).

3. **Programme vide depuis l'interface.** Après un rechargement, l'éditeur ne connaît pas le programme : il n'y a rien à retirer et « Mettre à jour » reste grisé. Pour vider un programme, le kiné doit d'abord enregistrer un exercice, puis le retirer. Se règle avec la remarque 2.

## Suites hors M5

- **M1** : image Docker du backend avec `COPY ai/ ai/` et `COPY data/catalogs/ data/catalogs/`, pour rejouer ce parcours dans Docker (prévu dans « Reste pour la suite » de `taches-M5.11.md`).
- **M4 / M5** : PR « contrat » C2 v1.1 pour `GET /kine/patients/{id}/program`.

## Verdict

✅ Bonne à fusionner, après confirmation du blocage de l'envoi avec un programme vide.
