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
| M2.8 — Comptage et baseline par règles | `ai/exercises/squat.py`, `counting.py` | [M2.8_comptage.ipynb](notebooks/M2.8_comptage.ipynb) | voir ci-dessous |
| M2.9 — Vidéos réelles du squat | `real_videos.py`, `ai/core/real_videos.py` | — (ligne de commande) | voir ci-dessous, décision 0012 |
| M2.11 — Random Forest du squat | `train.py` | [M2.11_random_forest_squat.ipynb](notebooks/M2.11_random_forest_squat.ipynb) | voir ci-dessous |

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

## Décisions de M2.8 (comptage et baseline par règles)

Mesures sur REHAB26, toujours sur une personne que le réglage n'a pas vue (5 tours) ; unité du comptage : un bloc
personne × orientation × caméra (≈ 10 répétitions, ≈ 30 s), proche d'une vidéo patient.

1. **Compter sur la hauteur des hanches dans l'image** (`hip_y_image`), angle du genou en secours : erreur moyenne
   0,04 répétition par bloc (genou seul : 0,19, et 0,64 de face), le mélange des deux fait moins bien (0,07).
2. Profondeur relative à la vidéo (centiles 5 et 95) ; machine à états à deux seuils `DEPTH_HIGH = 0,30`,
   `DEPTH_LOW = 0,15` (plateau : 0,25 et 0,30 donnent la même erreur). Répétition < 1 s ignorée, > 6 s signalée.
3. **Critère du Sprint 1 atteint** : tous les blocs à ± 1 répétition, erreur moyenne 0,05, à tous les angles de vue.
4. Enregistrements de 10 minutes : écart jusqu'à 9 répétitions (une amplitude unique ne convient plus) ; sans objet
   pour des vidéos de 60 s au plus (C1).
5. Étiquette sans modèle : une règle par code C5 (`RULES`), au plus 2 % de fausses alertes par règle au réglage.
   Exactitude correct / incorrect 0,76, rappel des incorrects 0,67, fausses alertes 0,14, F1 macro 0,38 : point de
   comparaison du Random Forest (Sprint 2).
6. De profil (> 60°, angle estimé sur le squelette), pas de règle pour `KNEES_INSIDE` ni `TORSO_TO_SIDE` (invisibles :
   rappel nul et 11 % de fausses alertes).
7. `TORSO_TO_SIDE` sur l'écart absolu des épaules (`shoulder_tilt_maxdev`) : dans REHAB26, tout le monde penche du
   même côté.
8. Vidéo lancée pendant la descente : posture de référence prise en fin de répétition.

Relancer la mesure : `python -m ai.training.squat.counting` (≈ 25 s).

## M2.9 — Vidéos réelles du squat (calibration et test)

Vidéos libres de droits trouvées en ligne (Pexels), en attendant celles de l'équipe (décision 0012, même règle que
0011 pour le bras) : jamais pour l'entraînement, une seule personne en calibration (réglage des seuils au Sprint 3),
les autres en test (évaluation finale au Sprint 4).

- Rangement, hors du dépôt : vidéos d'origine en 720p dans `datasets/videos_test/sources/` (`pexels_<numéro>.mp4`,
  version HD 720p de la page Pexels), extraits dans `datasets/videos_test/squat/<groupe>/<personne>/`.
- Vérité terrain : `data/ground_truth/squat.csv`, une ligne par vidéo, même format que le bras ; squats comptés en
  regardant la vidéo image par image (jamais avec le module) ; l'extrait (`clip`) commence et finit debout.
- Code commun au squat et au bras : `ai/core/real_videos.py` ; contrôles propres au squat : `real_videos.py`.
- Commandes, depuis la racine du dépôt :

  ```
  python -m ai.training.squat.real_videos --prepare   # coupe les extraits qui manquent
  python -m ai.training.squat.real_videos             # contrôle de qualité de chaque vidéo
  ```

- Contrôle de qualité, avec les seuils du module squat (rien n'est réglé sur ces vidéos) : règles d'`analyze()`
  (personne, points visibles), points utiles dans le cadre sur au moins 95 % des images, la personne descend vraiment
  (`depth_signal`), position debout (profondeur sous `DEPTH_LOW`) atteinte dans la première et la dernière seconde
  (`EDGE_S`). L'angle de vue est mesuré mais n'écarte pas de vidéo : le module juge un squat de profil, sans les
  erreurs latérales. Une vidéo qui échoue est écartée, pas corrigée.
- Premier jeu : 4 vidéos de 4 personnes, 17 squats, tous corrects. p1 en calibration (de face, 5 squats) ; p2 à p4 en
  test (12 squats : de face, de biais vers 60°, presque de profil). Il mesure le comptage et les fausses alertes ;
  la détection des erreurs reste mesurée sur REHAB26. Écartée par le contrôle : `pexels_8402111` (entre deux
  squats, la personne se redresse moins qu'au départ : profondeur 0,16 à 0,18, au-dessus de `DEPTH_LOW`).
- Contrôle (17/11) : les 4 vidéos exploitables (personne et cadre à 100 %, points visibles de 97 à 100 %, vue de
  +1° à +60°). Calibration : 5 squats comptés sur 5, mais `LIFTED_HEELS` sur les 5 alors que les talons restent au
  sol (vue de face) : à reprendre au Sprint 3. Résultats du test non regardés.

## Décisions de M2.11 (Random Forest du squat)

Évaluation C8 : une personne de côté, chacune à son tour (5 personnes), paramètres réglés sur les quatre autres
(validation imbriquée) ; mêmes métriques et même découpage que la baseline par règles.

1. Un seul Random Forest à 6 classes (`CORRECT` + les 5 codes C5 ; une erreur par répétition dans REHAB26), sur
   les 55 variables de la répétition (`squat.MODEL_FEATURES`), classes pondérées, valeurs manquantes acceptées.
2. Résultat sur une personne jamais vue : **F1 macro 0,43** (règles 0,38), rappel des incorrects 0,86 (règles 0,67),
   mais **37 % de fausses alertes** (règles 14 %). Meilleure erreur : `SHALLOW_SQUAT` (0,67).
3. **Objectif de 0,80 par erreur non atteint.** La limite vient des données : 0,75 sur une personne déjà vue, 0,43
   sur une inconnue ; gradient boosting et régression logistique plafonnent à 0,45. Écarts forts entre personnes
   (F1 de 0,26 à 0,60, fausses alertes de 5 % à 88 %).
4. `KNEES_FORWARD` est souvent prise pour `LIFTED_HEELS` (65 cas sur 165) : les deux erreurs vont ensemble.
5. Random Forest gardé (écart de +0,02 avec le gradient boosting, non significatif à 5 personnes) ; angle de vue non
   ajouté aux variables (aucun gain).
6. Modèle v1 sans seuil de confiance : un seuil réduit les fausses alertes (17 % au seuil 0,5) mais fait manquer la
   moitié des erreurs ; à fixer en M2.13 / Sprint 3 avec la vidéo de calibration.
7. Meilleur score de 10 à 30° (0,49), le moins bon de profil (0,33) : consigne de cadrage de M2.7 confirmée.
8. Vidéo de calibration p1 : 5 squats comptés sur 5, tous jugés corrects (les règles y signalaient 5 fois
   `LIFTED_HEELS`), avec une confiance faible (0,27 à 0,44).
9. MLflow : expérience `squat-classifier`, métriques et tags obligatoires C8, métriques des règles en `rules_*`,
   tableaux (confusion, par personne, par vue, importances) et modèle final (format skops de MLflow 3, arbres déclarés
   de confiance). `MLFLOW_TRACKING_URI` si renseignée, sinon base SQLite locale dans `mlruns/` (MLflow 3.18 refuse
   le simple dossier). Registre et alias `production` : M2.12 (plus bas).

Relancer : `python -m ai.training.squat.train` (≈ 3 min).

## Décisions de M2.13 (modèle branché dans le module squat)

1. `analyze_squat(world, image, fps, model)` : avec un modèle, chaque répétition comptée est étiquetée par le modèle ;
   sans modèle (`None`), par les règles. **Le comptage est le même dans les deux cas** (testé, y compris sur REHAB26).
2. Modèle attendu : un classifieur scikit-learn (`predict_proba`, `classes_` parmi `CLASSES` = `CORRECT` + 5 codes C5,
   variables `MODEL_FEATURES`), comme celui de M2.11. Les variables sont passées dans l'ordre que le modèle a appris
   (`feature_names_in_`). Le chargement depuis le registre (`squat-classifier@production`) est fait par `analyze()`
   (M3.12) ; aucun accès à MLflow ou DagsHub dans le module.
3. Seuil de confiance (remplacé en M2.15, plus bas) : constante `CONFIDENCE_THRESHOLD = 0.0` (classe la plus
   probable, comme évalué en M2.11), lue au moment de l'appel : le choix final, au Sprint 3 sur la vidéo de
   calibration, ne change qu'une valeur.
4. De profil (au-delà de 60°), les erreurs latérales (`KNEES_INSIDE`, `TORSO_TO_SIDE`) ne sont jamais annoncées,
   comme pour les règles.
5. Code partagé entre l'entraînement et le module : `repetition_summaries` (comptage et résumé des répétitions),
   `model_probabilities`, `classify` (dans `ai/exercises/squat.py`) ; `train.with_threshold` et
   `train.video_repetitions` les appellent : l'inférence n'importe jamais le code d'entraînement.
6. Vidéo de calibration p1 : 5 squats comptés, tous jugés corrects avec le modèle (vérité terrain), contre 5 fausses
   alertes `LIFTED_HEELS` avec les règles.

## Décisions de M2.12 (modèle publié dans le registre)

1. `python -m ai.training.squat.train --publish` : même entraînement et même essai que M2.11, puis le modèle final
   devient une **nouvelle version** du modèle enregistré `squat-classifier`, qui prend l'alias **`production`**
   (depuis le suivi des expériences, seulement si elle bat le modèle en production : voir plus bas).
   C'est cette version que charge `analyze()` (M3.12) et qu'il écrit dans `model_version` (`squat-classifier@<n>`).
   Sans `--publish`, rien n'entre dans le registre.
2. Serveur : `MLFLOW_TRACKING_URI` (DagsHub, avec `MLFLOW_TRACKING_USERNAME` et `MLFLOW_TRACKING_PASSWORD` dans les
   variables du terminal, voir `infra/README.md` § DagsHub), sinon la base locale `mlruns/`. Rien n'est écrit dans le
   code.
3. Chaque essai garde aussi (revue de M1, 22/11) : les versions de Python, numpy, pandas et scikit-learn (tags), la
   tâche (`M2.11` ou `M2.12`) et les réglages retenus pour chaque personne jugée (`reglages_par_personne.csv`).
4. Revenir à une version précédente : déplacer l'alias `production` sur elle dans l'interface MLflow de DagsHub, puis
   redémarrer le backend (le modèle est chargé une fois par processus).

## Suivi des expériences dans MLflow

**Règle : chaque expérience du squat laisse un essai dans MLflow** (DagsHub en équipe, sinon la base locale
`mlruns/`). Une expérience est une commande qui enregistre son essai, jamais une cellule de notebook ; le notebook relit
les résultats. Le point d'entrée commun est `tracking.py` (`experiment_run`).

1. **Où :** toutes dans l'expérience C8 `squat-classifier`. Le tag `run_kind` dit ce que fait l'essai :

   | `run_kind` | Commande | Ce que l'essai contient |
   |---|---|---|
   | `training` | `python -m ai.training.squat.train [--model …] [--cap …] [--publish] [--force]` | un modèle : mesures C8, tableaux, modèle final ; seul essai qui enregistre (et peut publier) un modèle |
   | `model_comparison` | `python -m ai.training.squat.compare_models [--candidates …] [--cap …]` | aucun entraînement : relit le dernier essai `training` de chaque modèle et en fait la synthèse (tableau, graphique, meilleur modèle, ids des essais cités) |
   | `rule_comparison` | `python -m ai.training.squat.compare_rules [--model …] [--cap …] [--video …]` | courbes des deux règles de décision (M3.14), seuil choisi sous le plafond de fausses alertes, vérification sur la calibration p1 (M2.15) |

   Dans l'interface MLflow de DagsHub, filtrer avec `tags.run_kind = "training"` (par exemple) : chaque modèle a ses
   essais d'entraînement, qui se comparent aussi côte à côte (bouton « Compare »).
2. **Chaque essai** porte les tags C8 (`owner`, `dataset`, `split`), `run_kind`, la tâche, les versions de Python,
   numpy, pandas et scikit-learn, et l'état du code : `git_commit`, et `git_dirty` = `true` s'il y avait des
   changements non commités (le commit seul ne suffit alors pas à refaire l'essai). Un essai `training` porte aussi
   `candidate`, `model_type`, `publishable`, la règle de décision et le seuil du modèle (paramètres `decision_rule`,
   `threshold`, `false_alarm_cap`, `threshold_under_cap`), la mesure `model_size_mb` et les probabilités « une
   personne de côté » (`probabilities.csv`).
3. **Un essai d'entraînement par modèle** (`candidates.py`, `--model`) : `random_forest` (par défaut),
   `gradient_boosting` (`HistGradientBoostingClassifier`), `logistic_regression` et `xgboost` (s'il est installé :
   `pip install xgboost`, pour l'essai seulement, pas dans `ai/requirements.txt`). Même procédure pour tous : grille de
   réglages choisis par validation imbriquée, jugement une personne de côté avec la règle de décision du module
   (`squat.classify`) au seuil propre au modèle, choisi sous le plafond de fausses alertes (`train.own_threshold`) et
   posé sur le modèle final : les modèles sont comparés tels qu'ils serviraient.
4. **La comparaison se construit à partir de ces essais** : `compare_models` prend, pour chaque modèle, son dernier
   essai `training` et met de côté (tag `set_aside`) ceux qui ne sont pas comparables (autre jeu de données, autre
   règle de décision, autre plafond de fausses alertes, autres variables) ; la synthèse donne le seuil de chacun. Le
   tag `same_commit` dit si tous les essais cités viennent du même code.
5. **Porte champion / challenger** (`promotion.py`) : le **champion** est la version qui porte l'alias `production`
   (celle que charge `analyze()`). Avec `--publish`, la nouvelle version devient le **challenger** (alias
   `challenger`) et ne prend la place du champion que si elle réussit quatre contrôles. Les deux premiers sont communs
   aux exercices (`ai/training/gate.py` : `Check`, `check_metrics`, `check_people`, repris par la porte du bras,
   M3.15) ; les deux autres sont propres au squat :

   | Contrôle | Réussi si |
   |---|---|
   | `metrics` (REHAB26, une personne de côté ; chaque modèle à son propre seuil) | F1 macro **au moins +0,02**, fausses alertes **au plus +0,02** |
   | `people` (F1 macro de chaque personne) | au plus **une** personne où le F1 recule de plus de 0,05 |
   | `calibration` (vidéo p1, squats corrects) | pas plus de fausses alertes que le champion |
   | `compatibility` | modèle publiable, relu comme `analyze()` le relit, classes et variables du module, seuil valide, au plus 100 Mo |

   Avec cinq personnes, un écart plus petit n'est pas significatif : à égalité, le champion reste. Un contrôle
   impossible sur le poste (vidéo ou modèle MediaPipe absent) compte comme un échec. Les vidéos de test ne servent
   jamais ici. La décision et chaque contrôle sont notés sur la version (tags `gate` : `accepted`, `refused` ou
   `forced` ; `gate_reason` ; `check_<nom>`). `--force` passe outre les trois premiers, **jamais la compatibilité**.
   Après une promotion, l'ancien champion prend l'alias `previous` (retour en arrière : remettre `production` sur
   lui, puis redémarrer le backend) et l'alias `challenger` est retiré.
   **Champion rejugé (M2.15)** : la règle de décision est dans le code du module, le seuil sur le modèle. Les
   contrôles `metrics` et `people` relisent donc les probabilités « une personne de côté » de l'essai du champion et
   le rejugent avec la règle actuelle, à son propre seuil (`promotion.champion_judged`) : les deux modèles sont
   comparés tels qu'ils serviraient. Un champion publié avant M2.15 n'a pas ces probabilités : ces deux contrôles sont
   alors impossibles, et il faut **une fois** republier le modèle en production avec `train --publish --force`
   (décision notée `forced`) pour en faire la référence.
6. **XGBoost ne se publie pas** (`--publish` refusé) : il faudrait sa bibliothèque dans l'image du backend (M4, M1),
   et ses classes sont numérotées (`candidates.EncodedXGBoost` les traduit pour l'essai seulement). Les autres modèles
   sont des modèles scikit-learn que le module lit tels quels ; en publier un autre que le Random Forest reste une
   décision de l'équipe.
7. Les autres membres ne voient que l'alias `production` : ni les essais, ni le challenger ne changent ce que charge
   `analyze()`.

## Décisions de M2.15 (règle de décision et seuil de confiance du squat)

Choix fait par `python -m ai.training.squat.compare_rules` (essai `rule_comparison`, tâche `M2.15`) ; notebook de
lecture : `notebooks/M2.15_seuil_squat.ipynb`.

1. **Règle `p_correct`** (M3.14, avec M3 : chaque exercice garde sa propre règle) : une répétition est annoncée
   incorrecte, avec l'erreur la plus probable, dès que P(`CORRECT`) passe sous le seuil ; sinon `CORRECT`
   (`squat.classify`, `DECISION_RULE = "p_correct"`). L'ancienne règle (la classe la plus probable) reste mesurée sous
   le nom `plus_probable` pour la comparaison. À fausses alertes égales, `p_correct` repère au moins autant d'erreurs
   (tableau `a_fausses_alertes_egales.csv`).
2. **Critère : au plus 15 % de fausses alertes** (`FALSE_ALARM_CAP`, `--cap`), et le plus d'erreurs repérées sous
   ce plafond. Plafond de départ, à ajuster selon les retours (calibration, tests réels).
3. **Seuil du Random Forest : 0,10** (aussi `CONFIDENCE_THRESHOLD`, voir 6). Sur une personne jamais vue
   (REHAB26) : **13,4 % de fausses alertes** (37 % avant), **61,9 % des erreurs repérées** (86 % avant), F1 macro
   0,379 (0,429 avant). On repère moins d'erreurs, mais un squat correct n'est presque plus jamais signalé à tort.
4. **Calibration p1** (squats corrects) : 5 squats comptés, **aucune fausse alerte** avec la nouvelle règle (aucune
   non plus avec l'ancienne). Vidéos de test jamais utilisées.
5. **Le seuil dépend du modèle** : chacun place P(`CORRECT`) à sa façon. Au seuil 0,10, le gradient boosting donne
   22,6 % de fausses alertes. À son propre seuil sous le plafond (**0,01**, bas de la grille) : 13,4 % de fausses
   alertes, 54,7 % des erreurs repérées, F1 macro 0,375, aucune fausse alerte sur p1 : **moins bon que le Random
   Forest à fausses alertes égales**. Le Random Forest reste le champion.
6. **Le seuil voyage avec le modèle** (proposition de M3, fiche M3.14) : chaque entraînement choisit le seuil de son
   modèle sous le plafond (`train.own_threshold`, même choix que `compare_rules`), le mesure à ce seuil et le pose
   sur le modèle final (attribut `confidence_threshold_`, décision 0015, conservé par le format skops de MLflow ;
   paramètre `threshold` de l'essai). Le module le relit (`squat.model_threshold`) ; `CONFIDENCE_THRESHOLD` (0,10) ne sert
   qu'à un modèle qui n'en porte pas (la version 1). Promouvoir un autre modèle ne demande donc aucune PR, et un
   retour à `previous` remet aussi son seuil. Aucun seuil sous le plafond : `CONFIDENCE_THRESHOLD`, et le paramètre
   `threshold_under_cap` = `false` le signale (l'essai `compare_rules` porte alors le tag `chosen_threshold` =
   `aucun`).
7. **Champion rejugé** (voir « Suivi des expériences », point 5) : la porte relit les probabilités de l'essai du
   champion et le rejuge avec la règle actuelle, à son propre seuil. Le modèle en production (v1) a été publié avant
   M2.15, sans ces probabilités ni seuil : **une republication unique** du Random Forest (`train --publish --force`,
   notée `forced`) en fait la référence.
8. **Contrôles communs** : `Check`, `check_metrics`, `check_people`, `per_person_table` et les constantes
   `CHALLENGER_ALIAS`, `PREVIOUS_ALIAS`, `MAX_MODEL_MB` sont dans `ai/training/gate.py`, pour la porte du bras
   (M3.15) ; ils restent importables depuis `promotion.py`. Calibration et compatibilité restent propres à chaque
   exercice. Le seuil se lit comme pour le bras : même attribut, et une valeur hors de [0, 1) est refusée
   (`ValueError`, donc contrôle de compatibilité en échec).
9. Rien ne change pour les autres membres : `analyze()` charge toujours `squat-classifier@production` et appelle
   `analyze_squat` ; la règle et la lecture du seuil sont dans le module squat (M2). Contrat C8 inchangé.

## Entraînement continu (CT) — branche isolée `m2/ct-squat`

La chaîne `retrain.py` réentraîne le modèle et le fait passer par la porte **sans commande à la main**. Elle vit sur
la branche `m2/ct-squat`, jamais fusionnée dans `main` sans décision de l'équipe : la production (alias `production`
sur DagsHub, lu par la VM) n'est jamais touchée.

| Pièce | Rôle |
|---|---|
| `retrain.py` | déclencheur (code du modèle modifié depuis le commit du champion ?), entraînement, porte, rapport |
| `train.train_on` | l'entraînement de `train.py`, partagé par la commande et par la chaîne |
| `promotion.promote(dry_run=True)` | essai à blanc : contrôles et décision notés (`gate_mode` = `dry_run`), aucun alias déplacé |
| `synthetic.py` | table et calibration fabriquées, pour la CI (chiffres sans valeur, chaîne réelle) |
| `.github/workflows/ct-squat.yml` | lance la chaîne à chaque push sur `m2/ct-squat` qui touche le code du modèle |

1. **Déclencheur** : `git diff` entre le commit du champion (tag `git_commit` de son essai) et le code actuel, sur
   `ai/exercises/squat.py`, `ai/core/toolkit.py`, `ai/training/gate.py` et `ai/training/squat/`. Rien n'a changé :
   la chaîne s'arrête. Pas de champion, commit inconnu ou code non commité : elle réentraîne (rien ne prouve que le
   code n'a pas changé). Pas d'horaire fixe : les mêmes données et le même code redonnent le même modèle.
2. **Porte** : la même qu'à la main (quatre contrôles). La chaîne n'a aucun droit de plus que `train --publish`.
3. **Registre** : `MLFLOW_TRACKING_URI`, sinon `mlruns/`. Sur un registre distant, essai à blanc imposé, sauf
   `CT_ALLOW_REMOTE_PROMOTION=true` (décision d'équipe). `--synthetic` est refusé hors d'un registre local.
4. **CI isolée** : push sur `m2/ct-squat` seulement, aucun secret lu (DagsHub inaccessible), registre SQLite propre
   au workflow et gardé d'une exécution à l'autre dans le cache d'Actions. Le rapport (déclencheur, contrôles,
   décision, champion avant et après) s'affiche dans le résumé du job.

```bash
python -m ai.training.squat.retrain                  # REHAB26, registre local : rien à faire, ou entraînement + porte
python -m ai.training.squat.retrain --synthetic      # données fabriquées (comme la CI)
python -m ai.training.squat.retrain --always         # réentraîner même sans changement
```
