# 0001 — Architecture en monolithe modulaire

**Statut :** Proposée · **Date :** 2026-11-02 · **Auteur :** M1 · **Blocs concernés :** tous

## Contexte

Projet de 30 jours, 5 rôles, démonstration locale. Il faut que chacun travaille sans gêner les autres,
sans payer le coût d'exploitation de plusieurs services.

## Décision

Un seul backend FastAPI contient toute la logique métier **et l'analyse IA**, appelée comme une fonction
Python (`analyze()`) en tâche de fond. Le code est découpé en blocs aux frontières nettes (`ai/`, `backend/`,
`frontend/`, `contracts/`), un propriétaire par bloc. Frontend, PostgreSQL, MLflow et n8n tournent à côté
dans Docker Compose.

## Alternatives écartées

- **Microservices** (un service par domaine, appels réseau, une base par service) : trop coûteux à déployer
  et à surveiller pour un mois ; aucun bénéfice visible en démo.

## Conséquences

- Un seul déploiement applicatif, une seule base : simple à démarrer (`docker compose up`).
- L'analyse IA occupe le processeur du backend : avec plusieurs analyses simultanées, l'API peut ralentir.
  Parade : exécuter l'analyse dans un processus séparé (`ProcessPoolExecutor`).
- **Évolution prévue** : grâce au contrat C4, l'IA peut devenir un service à part (`POST /analyze`)
  sans changer le format échangé ; utile pour l'orchestration (cours de Déploiement).
