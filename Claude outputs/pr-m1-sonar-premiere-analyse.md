Titre : M1 — Note sur la première analyse SonarQube de main (couverture du frontend) ; documentation seulement

## Quoi et pourquoi

La CI de `main` a échoué après la fusion de la PR #102 : la Quality Gate de SonarQube refuse la couverture du nouveau
code (65,1 % pour 80 % exigés), parce que tout le dépôt comptait comme nouveau code à la première analyse et que le
frontend n'a pas encore de rapport de couverture (M5.20). `deploy` n'est donc pas parti.

Cette PR ne contient que de la documentation (décision 0009, journal M1) : aucune ligne à couvrir. L'analyse de `main`
qui suit ne juge que ce changement, la Quality Gate passe et le déploiement (Prometheus, Grafana, blocage de
`/metrics` par Caddy) se fait. Rien n'est contourné : ni la Quality Gate, ni le seuil.

## Vérifications

- [x] Je n'ai modifié que mes propres dossiers (voir `.github/CODEOWNERS`) : `docs/` (M1)
- [x] J'ai ajouté une entrée dans `docs/journal/Mx.md` : `docs/journal/M1.md`, 2026-12-20
- [x] Les tests passent en local : sans objet (documentation)
- [x] Contrat modifié ? Non
- [x] Décision structurante ? Mise à jour de la décision 0009 (note sur la première analyse)
