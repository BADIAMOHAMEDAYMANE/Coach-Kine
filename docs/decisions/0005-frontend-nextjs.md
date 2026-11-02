# 0005 — Frontend en Next.js au lieu de Streamlit

**Statut :** Acceptée · **Date :** 2026-11-02 · **Auteur :** M1 · **Blocs concernés :** frontend, contracts, infra

## Contexte

Le cours de Développement attend Streamlit, mais une application multi-rôles (patient, kiné, admin) avec upload
de vidéo depuis un smartphone est plus naturelle dans un vrai framework web. Le professeur a approuvé le remplacement.

## Décision

- Frontend en **Next.js (App Router), TypeScript, Tailwind CSS**, propriété de M5.
- Le **backend reste en Python** (FastAPI + IA) : grâce à l'architecture « tout passe par l'API », rien ne change côté serveur.
- Les contrats restent la source unique : `python -m coach_contracts.export_schema` exporte un schéma JSON,
  dont le frontend génère ses types TypeScript (`npm run gen:types`). La CI vérifie que les types sont à jour.
- Le mode mock du frontend lit les exemples officiels de `contracts/examples/`.

## Alternatives écartées

- **Streamlit** : rapide, mais gestion des rôles bricolée, interface peu adaptée au mobile.
- **Deux frontends** (Streamlit pour l'admin, Next.js pour le reste) : double maintenance.

## Conséquences

- Plus de code côté frontend (formulaires, session, état) : M5 démarre dès J3 sur le mode mock.
- Deux langages dans le dépôt (Python, TypeScript) : les types partagés sont générés, jamais réécrits à la main.
- Upload envoyé directement du navigateur à l'API (indispensable en ligne : Vercel limite les requêtes à 4,5 Mo, voir 0006).
