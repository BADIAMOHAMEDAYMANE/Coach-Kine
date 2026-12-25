Titre : M1 — TP intégrateur MLOps : modèles, performance, couverture et SonarQube dans la CI ; Prometheus et Grafana

## Quoi et pourquoi

Application du TP intégrateur « Déploiement automatisé d'un système intelligent sur Azure » au projet (plan :
`docs/sprints/plan-tp-integrateur.md`). Un commit par tâche :

| Tâche | Contenu |
|---|---|
| Plan | `docs/sprints/plan-tp-integrateur.md` : correspondance avec le TP, tâches, ordre |
| M1.35 | Job `model` : modèles `@production` chargés depuis DagsHub et `f1_macro` au-dessus d'un plancher (0,40, provisoire) ; même contrôle après le déploiement si `AI_MODE=local` |
| M1.34 | Job `performance` : JMeter dans la CI (5 patients, 1 kiné, 60 s), seuils vérifiés par `check_results.py` (≤ 1 % d'erreurs, P95 ≤ 500 ms) ; sur `main`, ou sur une PR avec l'étiquette `performance` |
| M1.37 | Couverture des tests : `pytest-cov` (backend, IA), Vitest du frontend, rapports en artefacts |
| M1.38 | SonarQube par la CI (job `sonarqube`, `sonar-project.properties`), Quality Gate attendue avant le déploiement ; décision 0009 révisée |
| M1.31 | Décision 0016 : Prometheus et Grafana sur la VM, `/metrics` jamais public |
| M1.32 | Services `prometheus` et `grafana` (VM et profil local `monitoring`), `/metrics` refusé par Caddy, `check.sh` complété |
| M1.33 | Tableau de bord (14 panneaux) et 4 alertes, chargés depuis des fichiers versionnés |
| M1.39 | Procédure des expériences de la partie 11 (à faire après les fusions) |

`deploy` dépend maintenant de `frontend`, `backend`, `ai`, `model`, `performance` et `sonarqube`.

## Avant de fusionner (M1)

1. **PR M4.24 fusionnée d'abord** (`/metrics`).
2. GitHub, Settings → Secrets and variables → Actions : variable `MLFLOW_TRACKING_URI` (onglet *Variables*) ; secret
   `SONAR_TOKEN`.
3. SonarQube Cloud : Analysis Method → analyse automatique **désactivée** ; New Code → **Previous version**.
4. Étiquette `performance` : `gh label create performance`.
5. VM : `GRAFANA_ADMIN_PASSWORD` dans `/opt/coach-kine/.env` (sinon le déploiement échoue).

## Vérifications

- [x] Je n'ai modifié que mes propres dossiers (voir `.github/CODEOWNERS`) : `.github/`, `infra/`, `docs/`,
      `docker-compose.yml`, `.env.example`, `sonar-project.properties`, `.gitignore`, `.dockerignore`
- [x] J'ai ajouté une entrée dans `docs/journal/Mx.md` : `docs/journal/M1.md`, 2026-12-20
- [x] Les tests passent en local (`pytest`) et `ruff check .` ne signale rien : `infra/tests` 16 ; backend 218
      (couverture 97 %) ; IA 287 (couverture 97 %) ; frontend 147 ; test de charge local : 0 erreur, P95 ≤ 16 ms ;
      `check_models.py` sur le registre DagsHub : 2 modèles « ok »
- [ ] Aucune nouvelle alerte SonarQube Cloud sur la PR (ou alerte acceptée avec un commentaire, décision 0009)
- [x] Contrat modifié ? Non
- [x] Décision structurante ? Oui : 0016 (nouvelle) et 0009 (révisée)

## Essai de la surveillance (Docker, en local, avec M4.24)

- Cible `coach-kine-api` UP dans Prometheus ; Grafana 13.3.3 charge la source, le tableau de bord et les 4 alertes.
- 2 vidéos envoyées : `coach_analyses_total{exercise="squat", source="model", status="done"} 2`.
- API arrêtée : « API indisponible » *Pending* à 1 min, *Firing* à 2 min ; *Normal* 1 min après la relance.
- Requête de `check.sh` et sonde de Prometheus réussies ; Compose de la VM valide, refusé sans
  `GRAFANA_ADMIN_PASSWORD` (message clair).
- Les 4 branches (M4.24, celle-ci, M5.20, M1.36) se fusionnent sans conflit ; ensuite, `ruff check` et
  `ruff format --check` ne signalent rien.
