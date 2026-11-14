# Tâches M5.3 à M5.8 (Sprint 1)

Une tâche = une branche = une pull request, empilées : chaque branche part de la précédente
(M5.3 → M5.4 → M5.5 → M5.6 → M5.7 → M5.8). Plan du sprint : [docs/sprints/sprint-1.md](../../docs/sprints/sprint-1.md).

## M5.3 — Squelette Next.js en mode mock

| | |
|---|---|
| Branche | `m5/M5.3-squelette-mock` (base : `main`) |
| Critère | `npm run dev` affiche l'application sur mock ; `typecheck`, `lint` et `build` au vert |

**État de départ :** le squelette existait déjà (M1.1, M5.2, M5.19) : pages `/`, `/patient`, `/kine`, `/admin`,
Tailwind 4, `sync-contracts.mjs`, `typecheck` et `build` au vert. Manquaient : la route `/login`, le bandeau démo,
le script `lint`, et une adresse d'API écrite en dur restait dans `config.ts`.

**Fait :**
- `/` redirige vers `/login` (composant serveur, `redirect`) ; la connexion passe de `/` à `src/app/login/page.tsx`.
- `layout.tsx` : bandeau « Mode démo (données fictives) » (`components/layout/DemoBanner.tsx`), en-tête et zone de
  contenu responsives (`px-4` sur téléphone, `sm:px-6`), `viewport` mobile, `lang="fr"`.
- `config.ts` : plus d'adresse par défaut ; en mode réel sans `NEXT_PUBLIC_API_URL`, le client renvoie `CONFIG_ERROR`.
- `.env.example` commenté (`NEXT_PUBLIC_MOCK=1` par défaut).
- ESLint 9 + `eslint-config-next` (Core Web Vitals + TypeScript), script `npm run lint`, `engines.node >= 22`.
- Session lue avec `useSyncExternalStore` (la règle React 19 `set-state-in-effect` refusait l'ancien `useSession`).

**Vérifier :** `npm ci && cp .env.example .env.local && npm run dev` → http://localhost:3000 redirige vers
`/login`, bandeau démo visible ; `npm run lint && npm run typecheck && npm run build`.

**Reste :** CI — ajouter `npm run lint` au job frontend (fichier de M1, voir obstacles).
