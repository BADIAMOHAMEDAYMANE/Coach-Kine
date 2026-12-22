## Quoi et pourquoi

<!-- Une ou deux phrases. -->

## Vérifications

- [ ] Je n'ai modifié que mes propres dossiers (voir `.github/CODEOWNERS`)
- [ ] J'ai ajouté une entrée dans `docs/journal/Mx.md`
- [ ] Les tests passent en local (`pytest`), `ruff check .` ne signale rien et `ruff format --check .` non plus
- [ ] Job `sonarqube` vert : Quality Gate respectée (nouveau code testé), aucune nouvelle alerte ou alerte acceptée
  avec un commentaire (décision 0009)
- [ ] Contrat modifié ? Si oui : version augmentée, exemples et tests mis à jour, consommateurs prévenus
- [ ] Décision structurante ? Si oui : nouvelle fiche dans `docs/decisions/`
