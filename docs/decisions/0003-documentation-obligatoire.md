# 0003 — Journal obligatoire et contexte pour les assistants IA

**Statut :** Proposée · **Date :** 2026-11-02 · **Auteur :** M1 · **Blocs concernés :** tous

## Contexte

Les membres travaillent en parallèle, sans réunion quotidienne, et utilisent des assistants IA différents.
Sans trace écrite, on perd le fil de ce que font les autres, et chaque assistant repart de zéro.

## Décision

- Chaque membre tient `docs/journal/Mx.md` : une entrée par séance de travail, au format commun.
- `docs/CONTEXT.md` résume le projet ; `AGENTS.md` (et `CLAUDE.md`) donne les règles aux assistants IA.
- La CI refuse une pull request qui modifie du code sans mettre à jour un journal.

## Alternatives écartées

- **Messagerie seule (WhatsApp, Discord)** : l'information se perd et n'est pas lisible par un assistant IA.

## Conséquences

- Quelques minutes d'écriture par séance ; en échange, le rapport final se rédige à partir des journaux.
- Toute part de travail générée par un assistant IA est signalée et relue par le membre.
