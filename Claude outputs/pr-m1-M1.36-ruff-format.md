Titre : M1.36 — Mise en forme du code Python par ruff format (formatage seul)

## Quoi et pourquoi

Le TP intégrateur vérifie la mise en forme du code (Black). On utilise le formateur de Ruff, déjà installé et fixé
dans la CI, qui suit Black. `ruff format .` sur tout le dépôt : 56 fichiers réécrits (ai : 45, backend : 4,
contracts : 4, infra : 3), **sans autre changement**. Les carnets Jupyter sont exclus. Le job `lint` vérifie ensuite
`ruff format --check --diff .`.

Accord de M2, M3 et M4 obtenu avant la poussée. Branche remise à jour sur `main` (après la PR #109) : le code arrivé
depuis était déjà formaté.

## Vérifications

- [ ] Je n'ai modifié que mes propres dossiers (voir `.github/CODEOWNERS`) : non, mise en forme de tous les dossiers
      Python ; relecture de chaque propriétaire demandée
- [x] J'ai ajouté une entrée dans `docs/journal/Mx.md` : `docs/journal/M1.md`, 2026-12-20 (M1.36)
- [x] Les tests passent en local (`pytest`) et `ruff check .` ne signale rien : contrats et infra 37, backend 229,
      IA 287 (2 sautés, xgboost absent) ; `ruff format --check .` : tous les fichiers déjà formatés
- [ ] Aucune nouvelle alerte SonarQube Cloud sur la PR (ou alerte acceptée avec un commentaire, décision 0009)
- [x] Contrat modifié ? **Mise en forme seule** de 4 fichiers de `contracts/` : schéma JSON régénéré identique, types
      du frontend inchangés
- [x] Décision structurante ? Non (prévue au plan du TP)

## Après la fusion, pour chacun

Sur chaque branche en cours : `git merge main`, puis `ruff format .` si Git signale des conflits de mise en forme.
Ensuite, `ruff format .` avant chaque commit.
