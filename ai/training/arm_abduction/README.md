# Entraînement — abduction du bras (propriétaire : M3)

Notebooks et scripts d'entraînement du modèle bras. Chaque entraînement est enregistré dans
l'expérience MLflow `arm-abduction-classifier` en respectant `coach_contracts.mlflow_conventions`
(métriques et tags obligatoires, découpage par participant).

Les notebooks appellent le code du dépôt (ils ne recopient aucune logique) et sont enregistrés exécutés :
on les lit sur GitHub sans rien relancer. Outils locaux : `pip install -r ai/requirements-dev.txt`.

| Étape | Code | Notebook | Décisions clés |
|---|---|---|---|
| M3.7 — Variables du bras | `ai/exercises/arm_abduction.py`, `dataset.py` | [M3.7_variables_bras.ipynb](notebooks/M3.7_variables_bras.ipynb) | voir ci-dessous |
| M3.8 — Comptage et baseline par règles | `ai/exercises/arm_abduction.py`, `counting.py` | [M3.8_comptage_bras.ipynb](notebooks/M3.8_comptage_bras.ipynb) | voir ci-dessous |

## Décisions de M3.7 (variables du bras, REHAB26 exercice 1)

1. Variables calculées dans un repère du corps (axe du tronc, axe des hanches, axe avant du côté du nez) ; celles de
   l'espace « world » sont des angles : indépendantes de la caméra et de la taille.
2. 5 variables par image (angle bras / tronc, coude, déviation vers l'avant, écart oreille / épaule, inclinaison de
   la tête), résumées en 5 valeurs par répétition : au sommet (angle bras / tronc maximal), min, max, `delta`,
   `maxdev`.
3. Une variable de référence par erreur (`KEY_VARIABLES`, AUC toutes vues confondues) : `LOW_ABDUCTION` sommet de
   l'angle bras / tronc (0,96), `ARM_FORWARD` déviation maximale vers l'avant (0,78), `BENT_ARM` angle minimal du
   coude (0,84), `ELEVATED_SHOULDER` écart minimal oreille / épaule (0,76), `HEAD_TO_SIDE` inclinaison de la tête au
   sommet (0,83).
4. L'épaule qui remonte se mesure dans l'image (`ear_shoulder_gap`) : en 3D, sa hauteur ne voit presque rien (AUC
   0,65 au mieux).
5. Les erreurs se recoupent : nommer l'erreur demandera un modèle qui combine les variables (Random Forest, Sprint 2).
6. **Cadrage du bras :** légèrement de biais, caméra du côté du bras qui bouge (environ 10 à 45° : toutes les erreurs
   à 0,88 ou plus) ; à défaut de face (`ARM_FORWARD` à 0,68) ; jamais du côté opposé (bras caché derrière le corps,
   LOW_VISIBILITY) ni de profil.
7. Valeurs manquantes gardées ; les règles utilisent les variables de référence, qui ne demandent pas la position de
   départ.
8. Aucun seuil réglé ici : ils viendront de REHAB26 (validation croisée par personne), jamais de nos vidéos de test.

## Décisions de M3.8 (comptage et règles, REHAB26 exercice 1)

1. Comptage : un pic de l'angle bras / tronc par répétition, sur le niveau du bras (amplitude propre à la vidéo,
   centiles 5 et 95) ; deux pics sans redescente d'au moins 35 % de l'amplitude font une seule répétition.
2. Réglages : hauteur 0,40 (marge sous l'abduction insuffisante la plus basse, à 50 % de l'amplitude), proéminence
   0,35, bornes au repos (15 %), répétitions de 1 à 8 s.
3. Erreur de comptage, une personne de côté : 0,014 répétition par bloc, tous les blocs analysables à ± 1 (0,050
   avec la machine à deux seuils du squat). Bornes à 0,2–0,3 s des annotations (médiane).
4. Bras caché (vue du côté du bras gauche) : comptage impossible, mais `analyze()` renvoie LOW_VISIBILITY.
5. Baseline par règles, seuils à 2 % de fausses alertes par règle (comme le squat) : F1 moyen 0,31 (0,41 avec le
   cadrage conseillé) ; point de comparaison du Random Forest du Sprint 2 (objectif F1 > 0,80).
6. Erreurs de côté (tête, épaule) non cherchées au-delà de 60° d'angle de vue estimé (écart médian de 6,5° avec
   l'angle réel).
