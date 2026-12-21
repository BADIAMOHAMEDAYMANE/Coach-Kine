# 0016 — Surveillance de l'API en ligne avec Prometheus et Grafana, sur la VM

**Statut :** Proposée
**Date :** 2026-12-20 · **Auteur :** M1 · **Blocs concernés :** infra, backend
**Tâches :** M1.31 (cette fiche), M4.24 (`/metrics`), M1.32 (Prometheus, Grafana), M1.33 (tableau de bord, alertes) ;
plan : [plan-tp-integrateur.md](../sprints/plan-tp-integrateur.md)

## Contexte

Une fois en ligne, rien ne dit si l'API répond, si elle ralentit, ni si l'IA retombe sur ses règles. Le retour
silencieux aux règles a été découvert par hasard le 2026-12-20 (M1.19). Le TP intégrateur du module demande une
surveillance continue avec Prometheus, qui collecte, et Grafana, qui affiche et alerte.

Contraintes :
- budget nul ;
- une seule VM de 8 Go, partagée par l'API, l'IA et PostgreSQL (décision 0010) ;
- disque de 30 Go ;
- seuls les ports 22, 80 et 443 sont ouverts, et seul Caddy est exposé.

## Décision

**Prometheus et Grafana tournent sur la VM**, dans `infra/docker-compose.prod.yml`.

| Élément | Choix |
|---|---|
| Collecte | Prometheus lit `backend:8000/metrics` toutes les 15 s, par le réseau interne de Docker |
| `/metrics` | Exposé par l'API (M4.24), **refusé par Caddy** (404) : jamais public |
| Accès | Ports liés à `127.0.0.1` de la VM (9090 Prometheus, 3001 Grafana : le 3000 est celui du frontend en local), ouverts par un tunnel SSH : `ssh -i ~/.ssh/coach-kine-vm_key.pem -N -L 3001:localhost:3001 azureuser@<VM>`, puis `http://localhost:3001` sur le poste |
| Grafana | Mot de passe admin dans le `.env` de la VM (`GRAFANA_ADMIN_PASSWORD`) ; source de données, tableau de bord et alertes décrits par des fichiers versionnés (`infra/monitoring/grafana/`), rien à cliquer |
| Conservation | Prometheus garde 15 jours et 2 Go au plus (volume `prometheus_data`) |
| Mémoire | Prometheus 512 Mo au plus, Grafana 1 Go (`mem_limit`). Mesure du 2026-12-21 (M1.20), VM de 7,9 Go : API 473 Mo, Prometheus 169 Mo, Grafana 268 Mo au repos. Mais Grafana 13 dépassait 512 Mo à son démarrage : il s'est arrêté, puis n'était pas prêt au bout de 13 minutes ; à 1 Go il remonte. `init: true` et `GF_PLUGINS_PREINSTALL_DISABLED` complètent le réglage |
| Alertes | Visibles dans Grafana (Alerting → Alert rules) ; aucune notification envoyée (pas de serveur de messagerie) |

Métriques de l'API (M4.24) :
- `http_requests_total` et `http_request_duration_seconds`, par route : `prometheus-fastapi-instrumentator` ;
- `process_resident_memory_bytes` : mémoire du processus, IA comprise ;
- `coach_analyses_total{exercise, status, source}` : `source` vaut `model` (vrai modèle), `rules` (règles) ou `none`
  (analyse en échec) ;
- `coach_analysis_duration_seconds{exercise}` : durée d'une analyse.

## Alternatives écartées

- **Prometheus et Grafana sur un poste, comme dans le TP** : `/metrics` devrait être public, et la surveillance
  s'arrêterait avec le poste.
- **Azure Monitor / Application Insights** : facturé sur le crédit étudiant, propre à Azure, et le TP demande
  Prometheus et Grafana.
- **Grafana Cloud (offre gratuite)** : un compte et un jeton de plus, et les métriques de l'API sortent de la VM.
- **Ouvrir le port de Grafana** : une page de connexion de plus exposée sur Internet, pour un usage d'équipe
  ponctuel.

## Conséquences

- **M4** : `/metrics` dans l'API (M4.24), avec un registre propre à chaque application (les tests en créent
  plusieurs).
- **M1** :
  - services `prometheus` et `grafana` (M1.32) ;
  - `GRAFANA_ADMIN_PASSWORD` à ajouter au `.env` de la VM **avant** la fusion, sinon le déploiement échoue ;
  - `check.sh` vérifie les deux services.
- **Ordre de fusion** : M4.24 avant M1.32. Sans `/metrics`, Prometheus verrait l'API indisponible, et l'alerte se
  déclencherait à tort.
- **En local** : les mêmes services, avec le profil `monitoring` de `docker-compose.yml` :
  `docker compose --profile monitoring up -d`, puis Grafana sur `http://localhost:3001`.
- **Limites assumées** :
  - les compteurs repartent de zéro à chaque redémarrage de l'API ;
  - une VM arrêtée la nuit ne surveille rien ;
  - pas de notification par message.
