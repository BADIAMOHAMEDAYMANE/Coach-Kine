# 0002 — Contrats figés à J2 dans un package partagé

**Statut :** Proposée · **Date :** 2026-11-02 · **Auteur :** M1 · **Blocs concernés :** tous

## Contexte

Pour que personne n'attende personne jusqu'à J18, chaque bloc doit pouvoir avancer contre une interface
stable, avec une version factice des autres blocs.

## Décision

Les formats partagés (C1–C8) sont des modèles Pydantic dans `contracts/` (package installable, même dépôt),
avec un exemple valide par format et des tests exécutés en CI. Ils sont figés en version 1.0 à J2.
Toute modification passe par une PR validée par les consommateurs (`CODEOWNERS`).

## Alternatives écartées

- **Document Word ou wiki seul** : finit par diverger du code ; aucune vérification automatique.
- **Dépôt séparé pour les contrats** : publication et synchronisation de versions inutiles sur un mois.

## Conséquences

- Les exemples servent de stubs : le frontend tourne en mode mock, le backend sur `ai/stub.py`.
- Un changement de format non concerté fait échouer la CI au lieu d'apparaître en démo.
- Le Sprint 0 doit produire des contrats précis : c'est le seul travail collectif du projet.
