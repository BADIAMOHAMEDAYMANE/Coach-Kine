Titre : M5.20 — Couverture des tests du frontend (préparée par M1, relecture M5)

## Quoi et pourquoi

Le TP intégrateur demande la couverture des tests, lue par SonarQube. `@vitest/coverage-v8` 5.1.0 (même version que
Vitest) et un bloc `coverage` dans `vitest.config.mts` : `npm test -- --coverage` écrit `coverage/lcov.info`, que le
job `frontend` de la CI envoie à SonarQube (PR `m1/tp-integrateur`, M1.37 et M1.38). `coverage/` ignoré par git et
ESLint.

## Vérifications

- [x] Je n'ai modifié que mes propres dossiers (voir `.github/CODEOWNERS`) : `frontend/`, plus le journal de M5
- [x] J'ai ajouté une entrée dans `docs/journal/Mx.md` : `docs/journal/M5.md`, 2026-12-20
- [x] Les tests passent en local : 12 fichiers, 147 tests ; `npm run typecheck` et `npm run lint` sans alerte ;
      couverture actuelle : 39,4 % des lignes
- [ ] Aucune nouvelle alerte SonarQube Cloud sur la PR (ou alerte acceptée avec un commentaire, décision 0009)
- [x] Contrat modifié ? Non
- [x] Décision structurante ? Non

## À savoir

- `npm audit` signale `cross-spawn` et `minimatch` (par `typescript-eslint`) : ils étaient là avant ce changement.
- La Quality Gate demandera 80 % de couverture sur le nouveau code : un nouveau module de logique vient avec son test.
