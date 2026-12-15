# Documentation du frontend (M5)

Interface Next.js du Coach de kinésithérapie à domicile : 3 espaces (patient, kiné, admin) et une page de connexion.
Présentation générale et règles : [../README.md](../README.md). Contexte du projet : [docs/CONTEXT.md](../../docs/CONTEXT.md).

## Sommaire

| Document | Contenu |
|---|---|
| [architecture.md](architecture.md) | Arborescence de `src/`, routes par rôle, flux de données |
| [api-client-et-mock.md](api-client-et-mock.md) | Client `src/lib/api.ts`, types générés, mode mock, erreurs `ApiError` |
| [authentification.md](authentification.md) | Connexion, session, garde d'accès, redirections, stockage du jeton |
| [espace-patient.md](espace-patient.md) | Envoi de vidéo (contrôles, consentement, cadrage), liste, détail du résultat |
| [espace-kine.md](espace-kine.md) | Espace kiné : patients, vidéos, résultats, nouvelles vidéos, résumés, commentaires, programme |
| [mobile-et-qualite.md](mobile-et-qualite.md) | Responsive, accessibilité, commandes de qualité |
| [taches-M5.3-M5.8.md](taches-M5.3-M5.8.md) | Suivi des tâches du Sprint 1 : fait, fichiers, vérification, PR |
| [taches-M5.9.md](taches-M5.9.md) | Suivi de la tâche M5.9 (Sprint 2) |
| [taches-M5.10.md](taches-M5.10.md) | Suivi de la tâche M5.10 : commentaires et programme (Sprint 2) |
| [bascule-api-reelle.md](bascule-api-reelle.md) | Lancer l'interface sur l'API réelle, comparaison route par route, erreurs, dépannage, valeurs Vercel |
| [taches-M5.11.md](taches-M5.11.md) | Suivi de la tâche M5.11 : bascule du mode mock vers l'API réelle |
| [deploiement-vercel.md](deploiement-vercel.md) | Déploiement sur Vercel : réglages, variables, respect des contrats en production, vérifications, dépannage |
| [taches-M5.12.md](taches-M5.12.md) | Suivi de la tâche M5.12 : déploiement sur Vercel branché sur l'API HTTPS de la VM |
| [refonte-interface.md](refonte-interface.md) | Refonte v0.2 : direction visuelle, composants, pages, respect des contrats, éléments non repris |
| [taches-refonte.md](taches-refonte.md) | Suivi de la refonte de l'interface |
| [captures/](captures/) | Captures de l'espace kiné et de « Mon programme » (ordinateur, tablette, téléphone) |
| [obstacles-et-decisions.md](obstacles-et-decisions.md) | Obstacles rencontrés, solutions, points à trancher en équipe |
| [comptes-demo.md](comptes-demo.md) | Comptes et données de démonstration (C7, M5.2) |

Certains documents n'existent qu'à partir de la tâche qui les introduit (pile de PR M5.3 → M5.8).

## Démarrage rapide (mode démo, sans backend)

Prérequis : Node.js 22 (ou 24), npm.

```bash
cd frontend
npm ci                              # installe exactement les versions de package-lock.json
cp .env.example .env.local          # Windows : copy .env.example .env.local
npm run dev                         # http://localhost:3000
```

`npm run dev` lance d'abord `npm run sync` : copie des exemples des contrats dans `src/mocks/` et régénération
des types (`src/types/contracts.ts`). Avec `NEXT_PUBLIC_MOCK=1`, un bandeau « Mode démo (données fictives) »
s'affiche et les comptes de démo de `contracts/examples/seed.json` sont utilisés (voir [comptes-demo.md](comptes-demo.md)).

## Passer sur la vraie API

Dans `.env.local` :

```bash
NEXT_PUBLIC_MOCK=0
NEXT_PUBLIC_API_URL=http://localhost:8000   # adresse du backend FastAPI (M4)
```

Puis relancer `npm run dev` (les variables `NEXT_PUBLIC_*` sont figées au démarrage et au build).
Le backend doit autoriser l'origine du frontend dans `ALLOWED_ORIGINS` (CORS, M4.7). Détail, lancement de l'API et
dépannage : [bascule-api-reelle.md](bascule-api-reelle.md) ; vérification rapide de l'API :
`node --env-file=.env.local scripts/smoke-api.mjs`.

## Commandes

| Commande | Rôle |
|---|---|
| `npm run dev` | Serveur de développement (après `sync`) |
| `npm run build` / `npm start` | Build de production (`output: "standalone"`) et démarrage |
| `npm run typecheck` | TypeScript strict (`tsc --noEmit`), après `sync` |
| `npm run lint` | ESLint (règles Next.js, React Hooks, TypeScript) |
| `npm test` | Tests unitaires (Vitest), après `sync` |
| `npm run gen:types` | Régénère `src/types/contracts.ts` depuis `contracts/schemas/` |
| `npm run sync` | Copie les exemples des contrats, convertit les catalogues, extrait les bornes du schéma, régénère les types |
