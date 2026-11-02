# 0007 — n8n en réserve

**Statut :** Acceptée · **Date :** 2026-11-02 · **Auteur :** M1 · **Blocs concernés :** M1, M4

## Contexte

n8n devait servir à deux automatisations : W1 (notifier le kiné après une analyse) et W2 (rapport d'usage
hebdomadaire). Il n'est pas indispensable au parcours de l'application et ne peut pas être hébergé
gratuitement sur Hugging Face (création d'un Space Docker payante).

## Décision

n8n n'est **pas utilisé** tant que le professeur ne le demande pas dans le cours.

## Conséquences

- Le service n8n est retiré du `docker-compose.yml` (bloc conservé en commentaire) et n'est pas déployé.
- Le contrat **C6** (webhook) reste écrit mais **en réserve** : il n'est pas figé au Sprint 0.
- M4 n'envoie un webhook que si `N8N_WEBHOOK_URL` est renseignée ; vide par défaut, aucun appel.
- Si le professeur demande n8n : réactiver le service dans Compose, figer C6, M1 crée W1 et W2 (environ 2 jours).
