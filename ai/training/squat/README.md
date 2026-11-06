# Entraînement — squat (propriétaire : M2)

Notebooks et scripts d'entraînement du modèle squat. Chaque entraînement est enregistré dans
l'expérience MLflow `squat-classifier` en respectant `coach_contracts.mlflow_conventions`
(métriques et tags obligatoires, découpage par participant).

Les notebooks appellent le code du dépôt (ils ne recopient aucune logique) et sont enregistrés exécutés :
on les lit sur GitHub sans rien relancer. Outils locaux : `pip install -r ai/requirements-dev.txt`.

| Étape | Code | Notebook | Décisions clés |
|---|---|---|---|
| M2.6 — Données du squat | `data_check.py` | [M2.6_donnees_squat.ipynb](notebooks/M2.6_donnees_squat.ipynb) | voir ci-dessous |

## Décisions de M2.6 (données REHAB26, exercice 6)

1. Classes équilibrées (276 répétitions correctes, 55 ou 56 par erreur) : pas de rééquilibrage.
2. Toutes les séquences sont gardées : 0,33 % d'images sans personne (au plus 2,32 % : Terka, caméra 1).
3. Annotations alignées sur le mouvement (décalage ≤ 0,33 s sur les 15 séquences) : aucune correction.
4. **De face, l'angle du genou est moins fiable** (creux net pour 94,6 % des répétitions, contre 100 % en oblique
   et de profil) : le comptage (M2.8) utilisera aussi la descente des hanches et un seuil relatif.
5. **Consigne de cadrage proposée : filmer le squat de trois quarts (environ 45°)** — meilleur compromis entre
   netteté du mouvement et visibilité des genoux, chevilles et talons. À valider en équipe (M2.9, interface M5).
6. L'angle du genou ne distingue que `SHALLOW_SQUAT` (135° contre 109° pour un squat correct) : une variable dédiée
   par autre erreur en M2.7.
7. Talons : points les moins visibles (0,87 à 0,93) — variables de `LIFTED_HEELS` à surveiller.
8. Une répétition dure de 1 à 6 s (médiane 2,4 s) : bornes du comptage (M2.8).
9. `clean()` est appliqué avant tout calcul de variable.

Relancer le contrôle : `python -m ai.training.squat.data_check` (jeu dans `KINE_DATASETS` ou `../datasets`).
