# Frontend Next.js (propriétaire : M5)

Interface à 3 espaces (patient, kiné, admin), en **Next.js (App Router), TypeScript et Tailwind CSS**.
Next.js remplace Streamlit, avec l'accord du professeur de Développement (docs/decisions/0005).
Contrats produits : **C7** (données de démo). Contrats consommés : C2 (API), C4 (format du résultat).

```bash
cd frontend
npm install
cp .env.example .env.local          # Windows : copy ; NEXT_PUBLIC_MOCK=1 par défaut
npm run dev                         # http://localhost:3000, sans backend (comptes de seed.json)
npm run typecheck                   # vérification des types
npm run lint                        # ESLint
npm test                            # tests Vitest (src/**/*.test.ts)
npm test -- --coverage              # avec la couverture : résumé, puis coverage/lcov.info (lu par SonarQube en CI)
```

Documentation détaillée (architecture, client de l'API, mock, authentification, espace patient) :
[docs/README.md](docs/README.md).

Installation complète du poste : [docs/INSTALLATION.md](../docs/INSTALLATION.md).

## Structure

```
frontend/
├── src/app/              pages : / → /login, /patient, /kine, /admin
├── src/components/       composants réutilisables
├── src/lib/api.ts        client de l'API ; mode mock = exemples des contrats
├── src/lib/config.ts     NEXT_PUBLIC_API_URL, NEXT_PUBLIC_MOCK
├── src/types/contracts.ts  types générés depuis contracts/schemas (ne pas modifier)
├── src/mocks/            copie de contracts/examples (générée, hors Git)
├── scripts/sync-contracts.mjs
└── docs/                 documentation du frontend
```

## Lien avec les contrats

- `npm run sync` (lancé automatiquement avant dev, build et typecheck) recopie les exemples des contrats
  et régénère `src/types/contracts.ts` à partir de `contracts/schemas/coach_contracts.schema.json`.
- Si un contrat change, la CI échoue tant que les types ne sont pas régénérés : on ne peut pas diverger de l'API.

## Règles propres au frontend

- **Upload direct vers l'API** : le navigateur envoie la vidéo à `NEXT_PUBLIC_API_URL`, jamais via une route Next.js.
- **Aucune adresse en dur** : tout passe par `src/lib/config.ts`. Les variables `NEXT_PUBLIC_*` sont figées au build.
- **Les droits sont décidés par l'API** : l'interface n'affiche que ce que l'API renvoie.
- Code en anglais, commentaires et textes affichés en français.

## Déploiement

| Où | Hébergement du frontend | NEXT_PUBLIC_API_URL |
|---|---|---|
| En ligne (à partir de J18) | **Vercel**, déployé à chaque push sur `main` (projet créé par M1) | Adresse publique du Space Hugging Face de l'API |
| Démo complète en local (plan B) | Conteneur Next.js (`output: "standalone"`) dans Docker Compose | `http://localhost:8000` |

Vercel refuse les requêtes de plus de 4,5 Mo : la vidéo part toujours **directement du navigateur vers l'API**.
Détail des éléments et responsables : [infra/README.md](../infra/README.md).
