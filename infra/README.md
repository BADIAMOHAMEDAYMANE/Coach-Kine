# Infrastructure et déploiement (propriétaire : M1)

> **Le plan de déploiement n'est pas encore arrêté.** Deux options sont à discuter ; la décision est prise
> à la démo interne de J10 (docs/decisions/0006). Le développement n'en dépend pas : jusqu'à J18, tout tourne
> en local avec `docker-compose.yml`, qui reste aussi le plan B le jour de la démonstration.

## Dockerfiles (Sprint 2, communs aux deux plans)

```
infra/
├── backend.Dockerfile    Python 3.11 + backend + ai + contracts (l'IA tourne dans le backend)
└── frontend.Dockerfile   Node 22 + build Next.js standalone (Plan 1 ; Vercel construit lui-même en Plan 2)
```

## Plan 1 — Une VM, tout dans Docker Compose

```
Internet ─HTTPS─► Caddy ─┬─ /api/* ─► FastAPI + IA
                         └─ /*     ─► Next.js
                 réseau interne : PostgreSQL · volume vidéos · MLflow · n8n (non exposés)
```

- VM Ubuntu, 2 vCPU, 4 Go de RAM, région Europe (serveur de l'école, ou hébergeur payant ~5 €/mois).
- Fichiers à ajouter : `docker-compose.prod.yml` (Caddy, volumes persistants, aucun port interne exposé), `Caddyfile`.
- Variante gratuite : le même Compose sur le PC d'un membre, exposé par Cloudflare Tunnel.

## Plan 2 — Plateformes gratuites, sans carte bancaire

| Composant | Plateforme |
|---|---|
| Frontend Next.js | Vercel |
| FastAPI + IA (MediaPipe, modèles) | Hugging Face Space (Docker, CPU gratuit) |
| PostgreSQL + stockage des vidéos | Supabase (région Europe) |
| MLflow | DagsHub (MLflow hébergé) |
| n8n | Second Space Hugging Face, workflows enregistrés dans Supabase |

Points d'attention : upload direct vers l'API (Vercel limite la taille des requêtes), CORS, Space public
(secrets dans les « Secrets » du Space), mise en veille des services gratuits à réveiller avant chaque démo.
