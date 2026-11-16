# 0006 — Plan de déploiement : plateformes gratuites

**Statut :** Remplacée en partie par [0010](0010-machine-virtuelle-azure.md) (API, base, vidéos) · **Date :** 2026-11-02 · **Auteur :** M1 · **Blocs concernés :** tous

## Contexte

Le cours de Déploiement attend une mise en ligne. Contraintes : budget nul, pas de carte bancaire,
offre Azure for Students non disponible, **pas de serveur fourni par l'école**. Une VM (DigitalOcean,
Hetzner, Oracle, Google Cloud) demande une carte ou un moyen de paiement.

## Décision

Déployer sur des plateformes gratuites. Organisation détaillée : [infra/README.md](../../infra/README.md).

| Élément | Plateforme | Responsable du contenu |
|---|---|---|
| Next.js | Vercel | M5 |
| FastAPI + IA | Space Hugging Face Docker existant d'un membre (renommé `coach-kine-api`) | M4, M2, M3 |
| PostgreSQL + vidéos | Supabase (région Europe) | M4 |
| MLflow | DagsHub | M2, M3 |
| Déploiement continu | GitHub Actions | M1 |

M1 crée les comptes, configure les secrets et le déploiement continu.

## Pourquoi un Space existant

Hugging Face exige désormais l'offre PRO (9 $/mois, carte bancaire uniquement) pour créer un Space Docker
(documentation officielle, vérifiée le 2026-11-02). Un membre possède un Space Docker gratuit créé avant ce
changement (CPU basic : 2 vCPU, 16 Go de RAM) : il est réutilisé et renommé au premier déploiement.

## Conséquences

- Développement inchangé : tout en local jusqu'à J18 ; premier déploiement à J18 (stubs), vrai modèle au Sprint 3.
- Vidéos limitées à **50 Mo** (limite par fichier de Supabase Free) : contrat C1 mis à jour.
- Upload direct du navigateur vers le Space (Vercel limite les requêtes à 4,5 Mo) ; CORS par `ALLOWED_ORIGINS`.
- Services gratuits en veille (Space après 48 h, Supabase après 1 semaine) : les réveiller avant chaque démo.
- Le Space ne peut joindre l'extérieur que sur les ports 80, 443 et 8080 : M1 teste la connexion PostgreSQL à
  Supabase au Sprint 1 ; si elle est bloquée, M4 passe par l'API REST de Supabase en production.
- Données de démonstration uniquement (vidéos de santé réparties chez plusieurs fournisseurs).
- `docker compose up` en local reste le plan B le jour de la soutenance.

## Options écartées

- **VM (Docker Compose + Caddy)** : simple, mais aucun serveur gratuit sans carte.
- **PC d'un membre + Cloudflare Tunnel** : gratuit, mais PC allumé en permanence et adresse temporaire.
- **Hébergeurs gratuits à 512 Mo de RAM** (Render, Koyeb) : trop justes pour MediaPipe ; Koyeb demande une carte.

## Résultat du test de faisabilité (Sprint 1)

Non réalisé : l'API, la base et les vidéos passent sur une machine virtuelle Azure ; test et résultats dans la décision [0010](0010-machine-virtuelle-azure.md).
