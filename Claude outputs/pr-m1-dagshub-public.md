## Quoi et pourquoi

Le dépôt DagsHub `BADIAMOHAMEDAYMANE/coach-kine` est passé en **public** le 1er décembre : en privé, le plan gratuit
n'accepte que 2 personnes, propriétaire compris (M1 et M2), et M3 doit pouvoir publier le modèle du bras (M3.11).
Cette PR met la documentation à jour et note la revue de la #78 dans le journal de M1.

## Ce qui a changé

- **`infra/README.md`**, section DagsHub : dépôt public depuis le 2026-12-01 et pourquoi ; accès (invitation en
  Write pour M2 et M3, lecture sans compte ni jeton) ; nouvelle ligne « Visibilité » (essais, artefacts, dont les
  tableaux par personne, et modèles lisibles par tous ; licence de REHAB26 à vérifier). Tableau « Limites à
  connaître » : les deux régimes du plan gratuit (privé, public).
- **`docs/journal/M1.md`** : entrée du 2026-12-01 (revue de la #78, registre DagsHub sans modèle du bras,
  passage en public).

## Pour l'équipe

- **M3** : accepter l'invitation DagsHub (Write), puis M3.11 après la fusion de la #79 :
  `python -m ai.training.arm_abduction.model --publish`.
- **M2, M3** : tout ce qui part sur DagsHub (essais, artefacts, modèles) est lisible par tous.
- **Tous** : pour MLflow dans un terminal, ne pas charger le `.env` (`http://mlflow:5000` ne fonctionne que dans
  Docker Compose) ; suivre `infra/README.md` § DagsHub.

## Vérifications

- [x] Je n'ai modifié que mes propres dossiers (`infra/`, `docs/journal/M1.md`)
- [x] J'ai ajouté une entrée dans `docs/journal/M1.md`
- [x] Tests et `ruff check .` : sans objet, documentation seulement (aucun fichier de code)
- [ ] Aucune nouvelle alerte SonarQube Cloud sur la PR (à vérifier sur la PR)
- [x] Contrat modifié ? Non
- [x] Décision structurante ? Non : réglage de plateforme, décrit dans `infra/README.md`

🤖 Generated with [Claude Code](https://claude.com/claude-code)
