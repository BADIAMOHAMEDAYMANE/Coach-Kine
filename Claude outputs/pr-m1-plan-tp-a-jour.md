Titre : M1.39 — Expériences de la partie 11 terminées (2, 7, 8) ; plan du TP à jour

## Quoi et pourquoi

Documentation seule. Le tableau des résultats (`docs/sprints/experiences-tp-partie-11.md`) reçoit les trois
expériences qui manquaient, toutes conformes :

- **2, mise en forme** ([run](https://github.com/BADIAMOHAMEDAYMANE/Coach-Kine/actions/runs/51175701485)) : après
  M1.36 (#110), seul `Qualité (Ruff)` échoue, sur `ruff format --check`. Avant la fusion, la même faute passait
  (runs 51165604950 et 51169867114) : la comparaison montre ce que M1.36 apporte ;
- **7, API arrêtée** : l'alerte « API indisponible » passe en *Firing* dans Grafana, puis `/health` répond de nouveau ;
- **8, analyses en ligne** : 2 analyses de source `model` sur 24 h dans le tableau de bord, durée P95 d'environ 4,9 s.

Les expériences 1 à 8 sont faites ; la 9 (Grafana en local) reste facultative. Le plan du TP coche M4.24 (#101),
M5.20 (#105) et M1.39. Nouvelle entrée du journal de M1 (2026-12-22), avec deux points pour l'équipe : `git merge main`
puis `ruff format .` sur les branches en cours, et l'arrêt de la VM à 01:01 UTC chaque nuit.

## Vérifications

- [x] Je n'ai modifié que mes propres dossiers (voir `.github/CODEOWNERS`) : `docs/` seulement
- [x] J'ai ajouté une entrée dans `docs/journal/Mx.md` : `docs/journal/M1.md`, 2026-12-22
- [x] Les tests passent en local (`pytest`), `ruff check .` ne signale rien et `ruff format --check .` non plus :
      aucun code modifié ; `ruff check` et `ruff format --check` propres sur les fichiers du dépôt
- [ ] Job `sonarqube` vert : Quality Gate respectée (nouveau code testé), aucune nouvelle alerte ou alerte acceptée
  avec un commentaire (décision 0009)
- [x] Contrat modifié ? Non
- [x] Décision structurante ? Non
