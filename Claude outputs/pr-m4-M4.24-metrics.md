Titre : M4.24 — GET /metrics pour Prometheus (préparée par M1, relecture M4)

## Quoi et pourquoi

Première brique de la surveillance du TP intégrateur (décision 0016) : l'API expose `GET /metrics`, que Prometheus
lira sur la VM. Métriques : requêtes par route et temps de réponse (`prometheus-fastapi-instrumentator` 8.1.1),
mémoire du processus, et deux métriques propres : `coach_analyses_total{exercise, status, source}` (source `model`,
`rules` ou `none`) et `coach_analysis_duration_seconds{exercise}`. La source `rules` rend visible le retour silencieux
aux règles vu à M1.19 ; une alerte de Grafana s'appuie dessus.

**À fusionner avant la PR `m1/tp-integrateur`** : sans `/metrics`, l'alerte « API indisponible » se déclencherait.

## Vérifications

- [ ] Je n'ai modifié que mes propres dossiers (voir `.github/CODEOWNERS`) : `backend/` (M4), plus
      `infra/backend-requirements.lock` (M1), régénéré par la commande de son en-tête
- [x] J'ai ajouté une entrée dans `docs/journal/Mx.md` : `docs/journal/M4.md`, 2026-12-20
- [x] Les tests passent en local (`pytest`) et `ruff check .` ne signale rien : 229 tests du backend (10 nouveaux
      dans `tests/test_metrics.py`) ; « All checks passed! »
- [ ] Aucune nouvelle alerte SonarQube Cloud sur la PR (ou alerte acceptée avec un commentaire, décision 0009)
- [x] Contrat modifié ? Non : `/metrics` est hors OpenAPI (`include_in_schema=False`), C2 ne change pas
- [x] Décision structurante ? Oui, déjà écrite : 0016 (dans la PR `m1/tp-integrateur`)

## À relire par M4

- `app/metrics.py` : un registre par application (`ApiMetrics`), parce que les tests créent une application par test.
- `AnalysisRunner.run` : durée mesurée autour de `_analyze`, puis `record_analysis`.
- Fichier verrouillé : 2 paquets ajoutés, aucune autre version changée.
