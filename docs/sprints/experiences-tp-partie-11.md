# Expériences de la partie 11 du TP intégrateur (M1.39)

Propriétaire : M1. Plan : [plan-tp-integrateur.md](plan-tp-integrateur.md).

Chaque expérience introduit une seule faute. On regarde quel job de la CI l'arrête, ou quelle alerte de Grafana
se déclenche, puis on note le lien du run et une capture dans le tableau du bas.

**Quand :** après la fusion sur `main` de M4.24, `m1/tp-integrateur`, M5.20 et M1.36, et après les réglages de
SonarQube Cloud (décision 0009, « Révision »). Les jobs essayés doivent exister sur `main`.

## Préparer la PR d'essai (une fois)

Une PR brouillon, **jamais fusionnée**. Le job `deploy` ne tourne jamais sur une PR : le blocage se lit dans les jobs
en échec, et les jobs qui en dépendent sont marqués « skipped ». Le job `journal` échoue aussi (code sans entrée de
journal) : c'est attendu, il ne bloque rien.

```bash
git switch main && git pull
git switch -c exp/tp-partie-11
git commit --allow-empty -m "Expériences de la partie 11 (M1.39) : PR d'essai, ne pas fusionner"
git push -u origin exp/tp-partie-11
gh pr create --draft --title "Expériences TP partie 11 — ne pas fusionner" --body "M1.39 : une faute par push."
```

**Une faute par push.** Avant la faute suivante, annuler la précédente sans pousser : `git revert --no-edit HEAD`.
Le push suivant envoie l'annulation et la nouvelle faute ensemble, en un seul run.

Chaque run coûte des minutes d'Actions (2 000 par mois pour le dépôt privé) : environ 15 minutes par run complet,
plus 10 minutes avec `performance`. Le run se lit dans l'onglet **Checks** de la PR, ou par `gh pr checks --watch`.

## Expériences dans la CI

Les fichiers de faute sont dans [experiences-tp/](experiences-tp/), avec l'extension `.txt` : ils ne sont ni
analysés ni exécutés tant qu'on ne les copie pas.

| # | Faute | Commandes (depuis la racine du dépôt) | Job qui doit échouer |
|---|---|---|---|
| 1 | Import inutilisé | `cp docs/sprints/experiences-tp/1-import-inutilise.py.txt backend/app/experience.py` | `lint` (`ruff check`, F401) ; tous les autres jobs sautés |
| 2 | Mise en forme seule | `cp docs/sprints/experiences-tp/2-mal-forme.py.txt backend/app/experience.py` | `lint` (`ruff format --check`) ; `ruff check` passe |
| 3 | Test faux | `cp docs/sprints/experiences-tp/3-test-faux.py.txt backend/tests/test_experience.py` | `backend` ; `sonarqube` et `performance` sautés |
| 4 | Code sans tests | `cp docs/sprints/experiences-tp/4-code-sans-tests.py.txt backend/app/experience.py` | `sonarqube` : Quality Gate refusée (couverture du nouveau code sous 80 %) |
| 5 | Plancher F1 impossible | `sed -i.bak 's/0.40/0.99/g' infra/ci/check_models.py && rm infra/ci/check_models.py.bak` | `model` (« ÉCHEC  squat : squat-classifier@1 : f1_macro 0.429 sous le plancher 0.99 ») |
| 6 | Seuil de latence impossible | `sed -i.bak 's/--max-p95-ms 500/--max-p95-ms 1/' .github/workflows/ci.yml && rm .github/workflows/ci.yml.bak`, puis `gh pr edit --add-label performance` | `performance` (P95 au-dessus de 1 ms) ; rapport JMeter dans les artefacts |

Pour chaque ligne : la commande, puis `git add -A && git commit -m "Expérience n : …" && git push`. Ensuite, lire
le résultat, faire une capture, puis `git revert --no-edit HEAD` avant l'expérience suivante.

- L'étiquette `performance` doit exister : `gh label create performance` (une fois). Le job `performance` ne tourne
  sur une PR qu'avec elle.
- Expérience 4 : l'analyse de la PR par SonarQube Cloud doit être active (secret `SONAR_TOKEN`, analyse automatique
  coupée). La page de la PR dans SonarQube montre la condition en échec.
- Expérience 5 : ne touche pas aux modèles en production ; seul le plancher du contrôle change.

**À la fin :** fermer la PR sans la fusionner (`gh pr close --delete-branch`), puis montrer la chaîne complète sur
`main` : le dernier run de `main` passe par `deploy` et les vérifications en ligne (santé, modèles chargés).

## Expériences en ligne (Grafana, sur la VM)

Hors démonstration : l'API est coupée pendant l'expérience 7. Grafana s'ouvre par le tunnel SSH
(`infra/README.md`, « Surveillance »), puis **Alerting → Alert rules**, dossier Coach-Kine.

| # | Action | Résultat attendu |
|---|---|---|
| 7 | Sur la VM, dans `/opt/coach-kine` : `docker compose -f infra/docker-compose.prod.yml --env-file .env stop backend` ; attendre 2 à 3 minutes ; puis `… start backend` | Alerte « API indisponible » : *Pending*, puis *Firing* au bout d'1 minute ; *Normal* après le redémarrage. Panneau « Disponibilité » à DOWN, puis UP |
| 8 | Envoyer 2 ou 3 vidéos depuis Vercel (compte de démo patient) | Tableau de bord : « Analyses (24 h) » augmente, source `model` ; requêtes par route et temps de réponse qui bougent |
| 9 | En local, facultatif : `.env` avec `AI_MODE=local` et `MLFLOW_TRACKING_URI=http://registre-absent:5000`, puis `docker compose --profile monitoring up -d --build --wait` et une vidéo envoyée depuis le frontend local | Analyse faite par les règles ; alerte « Modèle non chargé » *Firing* dans le Grafana local (`http://localhost:3001`). Remettre le `.env` ensuite |

La ligne « Nouveaux hyperparamètres » du tableau du plan n'est faite que si l'équipe décide une nouvelle
promotion : la porte champion / challenger de M2 et M3 décide alors, et l'alias `production` ne change pas sans
cette décision.

## Résultats

| # | Date | Run ou capture | Job en échec ou alerte observée | Conforme ? |
|---|---|---|---|---|
| 1 | | | | |
| 2 | | | | |
| 3 | | | | |
| 4 | | | | |
| 5 | | | | |
| 6 | | | | |
| 7 | | | | |
| 8 | | | | |
| 9 | | | | |
| Fin | | Run de `main` jusqu'à `deploy` | | |
