# Instructions pour les assistants IA

Ce fichier s'adresse à tout assistant IA qui travaille dans ce dépôt. Les membres de l'équipe le fournissent aussi en début de conversation.

## Avant de coder

1. Lire [docs/CONTEXT.md](docs/CONTEXT.md) : projet, architecture, rôles, contrats.
2. Lire le ou les contrats concernés dans [docs/contrats/](docs/contrats/README.md)
   et les modèles correspondants dans `contracts/coach_contracts/`.
3. Lire les dernières entrées du journal du membre dans `docs/journal/Mx.md`.

## Règles

- **Ne modifier que les dossiers du membre** qui vous sollicite (voir `.github/CODEOWNERS`).
- **Ne jamais modifier `contracts/` ni `data/catalogs/` sans le signaler explicitement** :
  c'est un changement de contrat, qui exige une pull request validée par les consommateurs.
- Importer les formats depuis `coach_contracts` ; ne jamais redéfinir localement un schéma partagé.
- Tant qu'un composant n'est pas livré, utiliser son stub (`ai/stub.py`, `contracts/examples/`).
- Code en anglais, commentaires et documentation en français ; Python vérifié par `ruff check .` et mis en forme par
  `ruff format .` (M1.36), frontend par `npm run typecheck`.
- SonarQube Cloud analyse `main` et les pull requests (décision 0009) : ne pas introduire de nouvelle alerte.
  Une alerte dans `contracts/` ou `data/catalogs/` se signale ; elle ne se corrige pas sans PR « contrat ».
- Frontend : utiliser les types de `frontend/src/types/contracts.ts` (générés, ne jamais les modifier à la main).
- Aucune adresse ni secret dans le code : toujours une variable d'environnement. Le même code tourne en local
  (Docker Compose) et en ligne (VM Azure, Vercel, DagsHub : voir infra/README.md, décision 0010).
- En ligne, seuls les volumes Docker de la VM survivent à une mise à jour (`pgdata` pour la base, `videos` pour
  les vidéos) : l'API écrit les vidéos uniquement par l'interface de stockage (`STORAGE_DIR`), jamais ailleurs.
- Ajouter ou mettre à jour les tests du bloc modifié.

## En fin de session (obligatoire)

Proposer au membre une entrée pour `docs/journal/Mx.md`, au format du modèle de
[docs/journal/README.md](docs/journal/README.md) : ce qui a été fait, décisions, contrats touchés,
ce que les autres doivent savoir, prochaine étape, part générée par l'assistant.
