# Obstacles rencontrés et décisions (frontend, M5)

Chaque entrée : le problème, sa cause, la solution retenue. Les points qui demandent l'avis de l'équipe sont
regroupés à la fin.

## Obstacles

### 1. Pas de script `lint` (M5.3)

**Cause :** Next.js 16 a supprimé `next lint` ; le squelette n'avait pas d'ESLint.
**Solution :** ajout de `eslint@9` et `eslint-config-next@16.4.3` (configuration « flat », `eslint.config.mjs`,
recommandée par la documentation de Next.js 16). ESLint 10 est écarté : certains plugins de `eslint-config-next`
ne le déclarent pas encore, et `npm ci` pourrait échouer sur les dépendances « peer ».

### 2. `react-hooks/set-state-in-effect` sur `useSession` (M5.3)

**Cause :** la nouvelle règle de React 19 refuse un `setState` appelé directement dans un `useEffect`.
**Solution :** la session devient un petit store externe (`subscribeSession`, `readSession`) lu avec
`useSyncExternalStore`. Côté serveur et pendant l'hydratation, la session vaut `undefined` (inconnue) :
pas d'écart d'hydratation, et pas de redirection avant d'avoir lu le stockage du navigateur.

### 3. Alerte `npm audit` modérée apportée par ESLint (M5.3)

**Cause :** `typescript-eslint` 8.72.2 (dernière version au 2026-11-14), dépendance de `eslint-config-next`,
utilise une version de `minimatch` concernée par GHSA-g3hv-75wg-m249 (déni de service par motif de fichier).
**Solution :** acceptée pour l'instant : dépendance de développement seulement (absente du build), motifs fixés
par notre configuration. `npm audit --omit=dev` : 0 vulnérabilité. À revoir à la prochaine version de
`typescript-eslint` ; SonarQube peut la signaler dans « Dependency risks » (M1, décision 0009).

### 4. Adresse de l'API écrite en dur (M5.3)

**Cause :** `config.ts` utilisait `http://localhost:8000` comme valeur par défaut, contraire à la règle « aucune
adresse dans le code ».
**Solution :** aucune valeur par défaut ; en mode réel sans variable, erreur `CONFIG_ERROR` explicite.

## Décisions

| Sujet | Décision | Pourquoi |
|---|---|---|
| Copie des exemples des contrats | Garder `scripts/sync-contracts.mjs` → `src/mocks/` (hors Git), lancé avant `dev`, `build`, `typecheck` | Déjà en place (M5.2) ; Turbopack n'importe pas de fichier hors du projet de façon fiable ; la copie est toujours à jour |
| Nom des branches | `m5/M5.x-description` | Format des autres membres (`m2/M2.8-comptage`) |

## Points pour l'équipe

- **M1** — ajouter `npm run lint` au job « Frontend » de `.github/workflows/ci.yml` (je ne modifie pas `.github/`).
- **M1** — Docker (`infra/frontend.Dockerfile`, Sprint 2) : le build lance `npm run sync`, qui lit
  `../contracts/` ; le contexte de build doit donc être la racine du dépôt. Sur Vercel, garder l'option
  « Include files outside the Root Directory » activée (valeur par défaut) pour la même raison.
