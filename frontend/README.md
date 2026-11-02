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
```

Installation complète du poste : [docs/INSTALLATION.md](../docs/INSTALLATION.md).

## Structure

```
frontend/
├── src/app/              pages : connexion (/), /patient, /kine, /admin
├── src/lib/api.ts        client de l'API ; mode mock = exemples des contrats
├── src/lib/config.ts     NEXT_PUBLIC_API_URL, NEXT_PUBLIC_MOCK
├── src/types/contracts.ts  types générés depuis contracts/schemas (ne pas modifier)
├── src/mocks/            copie de contracts/examples (générée, hors Git)
└── scripts/sync-contracts.mjs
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

## Déploiement (plan à choisir à J10)

| Plan | Hébergement du frontend | NEXT_PUBLIC_API_URL |
|---|---|---|
| Plan 1 — VM | Conteneur Next.js (`output: "standalone"`) dans le même Docker Compose, derrière Caddy | `/api` (même domaine) |
| Plan 2 — Plateformes gratuites | Vercel (déploiement à chaque push) | URL publique du Space Hugging Face du backend |
