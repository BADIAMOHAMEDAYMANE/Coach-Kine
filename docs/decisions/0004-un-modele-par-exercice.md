# 0004 — Un modèle par exercice, une boîte à outils commune

**Statut :** Proposée · **Date :** 2026-11-02 · **Auteur :** M2, M3 · **Blocs concernés :** ai

## Contexte

M2 (squat) et M3 (abduction du bras) partent du même jeu de données (REHAB26), mais les variables utiles,
les erreurs à reconnaître et la logique de comptage diffèrent complètement d'un exercice à l'autre.

## Décision

- **Un modèle par exercice**, chacun dans son module (`ai/exercises/`), enregistré dans `analyze()` par `@register`.
- **Ce qui est commun est écrit une seule fois**, ensemble, au Sprint 0, dans `ai/core/toolkit.py` (contrat C8) :
  chargement des données, nettoyage, normalisation, calcul d'angle, découpage par participant, conventions MLflow.

## Alternatives écartées

- **Un modèle unique pour les deux exercices** : classes à prédire sans rapport entre elles ; obligerait
  M2 et M3 à se coordonner à chaque entraînement.
- **Chacun réécrit ses outils** : deux versions divergentes, résultats squat et bras non comparables.

## Conséquences

- M2 et M3 avancent en parallèle sans fichier commun à modifier après J2.
- Les deux modèles sont préparés et évalués de la même façon, donc comparables dans le rapport.
