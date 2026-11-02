# Documentation d'équipe

Ce dossier sert à **communiquer entre membres** et à **donner du contexte à chaque assistant IA**
(ChatGPT, Claude, Copilot…). Ce n'est pas la documentation des cours (cahier des charges,
présentations) : celle-ci est rangée hors du dépôt, dans `../documentation/`.

## Ce qu'on y trouve

| Dossier / fichier | Contenu | Qui écrit |
|---|---|---|
| [CONTEXT.md](CONTEXT.md) | Résumé du projet à donner à tout assistant IA en début de session | M1 (mis à jour à chaque sprint) |
| [INSTALLATION.md](INSTALLATION.md) | Technologies du projet et guide d'installation par rôle | M1 |
| [contrats/](contrats/README.md) | Guide lisible des contrats C1–C8 | Propriétaire de chaque contrat |
| [journal/](journal/README.md) | Un journal par membre : ce qui a été fait, décidé, à savoir | Chaque membre, le sien |
| [decisions/](decisions/README.md) | Fiches de décision (pourquoi on a choisi X plutôt que Y) | Celui qui prend la décision |
| [sprints/](sprints/README.md) | Calendrier, objectifs et cases à cocher de chaque sprint | M1 |

## Règles obligatoires

1. **Chaque séance de travail se termine par une entrée dans `journal/Mx.md`.**
   La CI refuse une pull request qui modifie du code sans mettre à jour un journal.
2. **Toute décision qui touche plus d'un bloc** donne une fiche dans `decisions/`.
3. **Avant de demander de l'aide à un assistant IA**, lui fournir `CONTEXT.md`, le ou les contrats
   concernés et les dernières entrées de son journal (voir `../AGENTS.md`).
4. **Ce qui est généré par un assistant IA est relu** par le membre, qui en reste responsable,
   et signalé dans l'entrée du journal.
5. On écrit en **français**, de façon courte et concrète : quelqu'un d'autre doit pouvoir reprendre le travail.
