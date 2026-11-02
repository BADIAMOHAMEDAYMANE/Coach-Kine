# 0006 — Plan de déploiement : deux options à discuter

**Statut :** En discussion — décision à la démo interne de **J10** · **Date :** 2026-11-02 · **Auteur :** M1 · **Blocs concernés :** tous

## Contexte

Le cours de Déploiement attend un déploiement dans le cloud. Contraintes : budget nul, pas de carte bancaire,
offre Azure for Students non disponible pour l'équipe. Le développement (Sprints 0 à 2) n'en dépend pas :
tout tourne en local avec Docker Compose jusqu'au premier déploiement prévu à J18.

## Option 1 — Une VM, tout dans Docker Compose

```
Internet ─HTTPS─► Caddy ─┬─ /api/* ─► FastAPI + IA
                         └─ /*     ─► Next.js
                 interne : PostgreSQL · vidéos · MLflow · n8n
```

- **Pour :** une seule machine et un seul Compose, identique au local ; pas de CORS ; pas de mise en veille ; données persistantes.
- **Contre :** il faut une VM : serveur de l'école (à demander) ou hébergeur payant (~5 €/mois, carte bancaire).
  Variante gratuite : PC d'un membre + Cloudflare Tunnel (moins « cloud »).

## Option 2 — Plateformes gratuites, sans carte bancaire

| Composant | Plateforme |
|---|---|
| Next.js | Vercel |
| FastAPI + IA | Hugging Face Space (Docker, CPU gratuit) |
| PostgreSQL + vidéos | Supabase (région Europe) |
| MLflow | DagsHub |
| n8n | Second Space Hugging Face (workflows enregistrés dans Supabase) |

- **Pour :** gratuit, sans carte, réellement dans le cloud, déploiement automatique (Vercel, GitHub Actions → Hugging Face).
- **Contre :** 5 comptes à gérer ; CORS ; Space public (secrets dans les « Secrets » du Space) ; mise en veille des
  services gratuits à réveiller avant chaque démo ; vidéos de santé chez plusieurs prestataires (démo uniquement).

## Ce qui est commun aux deux options

- Configuration entièrement par variables d'environnement ; stockage des vidéos derrière une interface ;
  `AI_MODE` ; upload direct vers l'API ; CORS par `ALLOWED_ORIGINS`.
- Premier déploiement à **J18** (version sur stubs), mises à jour au Sprint 3, démo en ligne au Sprint 4.
- `docker compose up` en local reste le plan B le jour de la soutenance.

## Décision

À prendre à J10. M1 demande dès le Sprint 0 si l'école fournit un serveur : si oui, l'option 1 est privilégiée.
