# Entraînement — squat (propriétaire : M2)

Notebooks et scripts d'entraînement du modèle squat. Chaque entraînement est enregistré dans
l'expérience MLflow `squat-classifier` en respectant `coach_contracts.mlflow_conventions`
(métriques et tags obligatoires, découpage par participant).

Les notebooks appellent le code du dépôt (ils ne recopient aucune logique) et sont enregistrés exécutés :
on les lit sur GitHub sans rien relancer. Outils locaux : `pip install -r ai/requirements-dev.txt`.

| Étape | Code | Notebook | Décisions clés |
|---|---|---|---|
| M2.6 — Données du squat | `data_check.py` | [M2.6_donnees_squat.ipynb](notebooks/M2.6_donnees_squat.ipynb) | voir ci-dessous |
| M2.7 — Variables du squat | `ai/exercises/squat.py`, `dataset.py` | [M2.7_variables_squat.ipynb](notebooks/M2.7_variables_squat.ipynb) | voir ci-dessous |

## Décisions de M2.6 (données REHAB26, exercice 6)

1. Classes équilibrées (276 répétitions correctes, 55 ou 56 par erreur) : pas de rééquilibrage.
2. Toutes les séquences sont gardées : 0,33 % d'images sans personne (au plus 2,32 % : Terka, caméra 1).
3. Annotations alignées sur le mouvement (décalage ≤ 0,33 s sur les 15 séquences) : aucune correction.
4. **De face, l'angle du genou est moins fiable** (creux net pour 94,6 % des répétitions, contre 100 % en oblique
   et de profil) : le comptage (M2.8) utilisera aussi la descente des hanches et un seuil relatif.
5. ~~Filmer le squat de trois quarts (environ 45°)~~ — **révisée en M2.7** : de trois quarts, les erreurs latérales
   (`KNEES_INSIDE`, `TORSO_TO_SIDE`) se voient mal. Voir la décision 5 de M2.7.
6. L'angle du genou ne distingue que `SHALLOW_SQUAT` (135° contre 109° pour un squat correct) : une variable dédiée
   par autre erreur en M2.7.
7. Talons : points les moins visibles (0,87 à 0,93) — variables de `LIFTED_HEELS` à surveiller.
8. Une répétition dure de 1 à 6 s (médiane 2,4 s) : bornes du comptage (M2.8).
9. `clean()` est appliqué avant tout calcul de variable.

Relancer le contrôle : `python -m ai.training.squat.data_check` (jeu dans `KINE_DATASETS` ou `../datasets`).

## Décisions de M2.7 (variables du squat)

Pouvoir de séparation mesuré par l'AUC (0,5 = aucun, 1 = parfait) entre squats corrects et chaque erreur.

1. Variables calculées dans un **repère du corps** (axe des hanches, verticale, avant talon → pointe), en longueurs
   de tronc : indépendantes de la position de la caméra (testé) et de la taille de la personne.
2. 11 variables par image (`squat_features`), résumées en 5 valeurs par répétition (`repetition_features`) : au plus
   bas, minimum, maximum, changement depuis le départ (`delta`), plus grand écart au départ (`maxdev`).
3. Variable de référence par erreur (`dataset.KEY_VARIABLES`), pour la baseline par règles du Sprint 2 :
   `SHALLOW_SQUAT` fermeture de la hanche (AUC 0,97), `KNEES_FORWARD` avancée du genou au-delà du pied (0,96),
   `LIFTED_HEELS` hauteur du talon (0,93), `KNEES_INSIDE` rapprochement des genoux (0,76), `TORSO_TO_SIDE`
   inclinaison des épaules (0,72).
4. Les erreurs se recoupent (l'avancée du genou réagit aussi aux talons levés) : nommer l'erreur demande un modèle
   qui combine les variables (Random Forest).
5. **Consigne de cadrage : filmer le squat de face, légèrement de biais (10 à 30°).** Comptage fiable (98 % de creux
   nets) et les cinq erreurs visibles ; de trois quarts ou de profil, `KNEES_INSIDE` tombe à 0,67 puis 0,53.
   À valider en équipe (vidéos M2.9, interface patient M5).
6. Valeurs manquantes gardées (au plus 7 %) : le Random Forest de scikit-learn les accepte.
