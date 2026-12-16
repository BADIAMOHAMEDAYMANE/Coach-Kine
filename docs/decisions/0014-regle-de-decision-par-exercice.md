# 0014 — Règle de décision de `classify` : une par exercice

**Statut :** Proposée
**Date :** 2026-12-16 · **Auteur :** M3, M2 · **Blocs concernés :** ai
**Précise :** tâche M3.14 de [sprint-3.md](../sprints/sprint-3.md) (« règle commune aux deux exercices »)

## Contexte

Chaque module d'exercice transforme les probabilités du modèle en étiquette avec sa propre fonction `classify`
(décision 0008). Les deux modules suivent la même règle : l'erreur la plus probable est annoncée si sa probabilité
dépasse `CONFIDENCE_THRESHOLD` et celle de `CORRECT`. Le Sprint 3 demandait de choisir une règle commune entre
celle-ci et un seuil sur P(`CORRECT`) : la répétition est incorrecte si P(`CORRECT`) passe sous le seuil, puis
l'erreur la plus probable est annoncée.

Comparaison sur REHAB26, chaque personne jugée par un modèle entraîné sans elle :

| Exercice | Règle actuelle | Seuil sur P(`CORRECT`) |
|---|---|---|
| Bras (M3, modèle de M3.10) | seuil 0 : F1 moyen des erreurs 0,44 ; 71 % des erreurs repérées ; 31 % de fausses alertes | jamais meilleur : à 29 % de fausses alertes, 69 % des erreurs repérées et F1 0,40 |
| Squat (M2, modèle de M2.11) | sans seuil : 37 % de fausses alertes, 86 % repérées (F1 0,43) ; seuil 0,5 : 17 % de fausses alertes, 54 % repérées | sans seuil : identique ; seuil 0,10 : 13 % de fausses alertes, 62 % repérées (F1 0,38 dans les deux cas) ; vers 6 % de fausses alertes : 49 % repérées contre 37 % |

## Décision

Chaque exercice garde la règle qui lui convient le mieux. **Bras** : règle actuelle, seuil 0 (choisi au Sprint 3
sur la calibration p1). **Squat** : seuil sur P(`CORRECT`), réglé sur sa calibration p1 en M2.15. Chaque module a
déjà son `classify` : rien de commun à changer, contrat C4 inchangé.

## Alternatives écartées

- **Règle actuelle pour les deux** : le squat garde plus de fausses alertes pour autant d'erreurs repérées.
- **Seuil sur P(`CORRECT`) pour les deux** : le bras repère moins d'erreurs à fausses alertes comparables (69 %
  contre 71 %) et son F1 tombe de 0,44 à 0,40.

## Conséquences

- IA : `classify` reste propre à chaque module ; le seuil du squat change en M2.15, celui du bras reste 0.
- Rapport et soutenance : les chiffres de chaque exercice sont donnés avec sa propre règle.
- Inconvénient assumé : deux règles à expliquer au lieu d'une.
