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
| M3.9 — Vidéos réelles du bras (calibration et test) | `real_videos.py`, `data/ground_truth/arm_abduction.csv` | — | voir ci-dessous |
| M3.10 — Random Forest du bras | `model.py`, `ai/exercises/arm_abduction.py` | [M3.10_random_forest_bras.ipynb](notebooks/M3.10_random_forest_bras.ipynb) | voir ci-dessous |
| M3.11 — Modèle dans le registre MLflow (alias `production`) | `model.py` | — | voir ci-dessous |
| M3.12 — Modèle branché dans le module du bras | `ai/exercises/arm_abduction.py`, `model.py` | — | voir ci-dessous |
| Sprint 3 — Réglage des seuils sur la calibration (p1) | `model.py` (`--calibration`) | — | voir ci-dessous |
| Sprint 4 — Évaluation finale (vidéo de test p2) | `final_evaluation.py` | — | voir ci-dessous |
| M3.15 — Candidats et porte champion / challenger | `model.py` (`--model`), `promotion.py` | — | voir ci-dessous |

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

## M3.9 — Vidéos réelles du bras (calibration et test)

Vidéos libres de droits trouvées en ligne (Pexels), en attendant celles de l'équipe (décision 0011) : jamais pour
l'entraînement, une seule personne en calibration (réglage des seuils au Sprint 3), les autres en test (évaluation
finale au Sprint 4).

- Rangement, hors du dépôt : vidéos d'origine dans `datasets/videos_test/sources/` (`pexels_<numéro>.mp4`), extraits
  dans `datasets/videos_test/bras/<groupe>/<personne>/`.
- Vérité terrain : `data/ground_truth/arm_abduction.csv`, une ligne par vidéo (`video`, `person`, `group`,
  `repetitions`, `error`, `source`, `clip`, `note`) ; les répétitions sont comptées image par image, et l'extrait
  (`clip`, en secondes) commence et finit bras au repos. Un test contrôle chaque ligne ; noms de fichier simples,
  aucun chemin hors de `datasets/videos_test/`.
- Commandes, depuis la racine du dépôt :

  ```
  python -m ai.training.arm_abduction.real_videos --prepare   # coupe les extraits qui manquent
  python -m ai.training.arm_abduction.real_videos             # contrôle de qualité de chaque vidéo
  ```

- Contrôle de qualité, seuils fixés avant de voir les vidéos : règles d'`analyze()` (personne, points visibles),
  points utiles dans le cadre sur au moins 95 % des images, angle de vue entre −10° et 60° (caméra de face ou du
  côté du bras droit, consigne de M3.7), bras au repos au début et à la fin, bras qui bouge d'au moins 30°. Une
  vidéo qui échoue est écartée, pas corrigée.
- Le résultat du module (répétitions, erreurs) ne s'affiche que pour la calibration ; celui des vidéos de test
  attend l'évaluation finale.
- Angle de vue signé (`signed_view_angle`, positif quand la caméra est du côté du bras droit) vérifié sur REHAB26 :
  bon côté sur 100 % des blocs de biais (20 à 70°), écart médian de 5,7° avec l'angle réel.
- Premier jeu : 3 vidéos de 2 personnes (p1 en calibration, 2 vidéos, 12 répétitions ; p2 en test, 1 vidéo, 3
  répétitions), toutes des élévations latérales avec haltères arrêtées vers l'horizontale (`LOW_ABDUCTION`). Il mesure
  le comptage et cette erreur ; les autres erreurs restent mesurées sur REHAB26. Écartée par le contrôle :
  `pexels_32239227` (caméra du côté gauche de la personne, −18°).
- Contrôle (16/11) : les 3 vidéos exploitables (personne, points visibles et cadre à 100 %, vue de +2 à +5°) ;
  calibration : 12 répétitions comptées sur 12, `LOW_ABDUCTION` sur les 12. Résultats du test non regardés.

## Décisions de M3.10 (Random Forest, REHAB26 exercice 1)

1. Une étiquette par répétition : « correcte » ou l'une des 5 erreurs du catalogue (REHAB26 n'en annote qu'une).
   Random Forest de 300 arbres, classes équilibrées, graine fixée ; les valeurs manquantes sont gérées par les arbres.
2. Entrées (`MODEL_FEATURES` du module du bras, que M3.12 calculera de la même façon) : les 35 variables résumées de
   la répétition et l'angle de vue signé **estimé** sur le squelette de toute la vidéo (`signed_view_angle` : écart
   médian de 6,5° avec l'angle réel, bon côté sur 100 % des vues de biais). Jamais l'angle réel de la caméra.
3. Deux variables par image ajoutées : `shoulder_tilt` (épaule droite plus haute que la gauche, dans l'image) et
   `head_offset` (nez décalé vers le bras, en largeurs d'épaules). Elles séparent l'épaule qui remonte de la tête qui
   penche, qui rapprochent toutes deux l'oreille de l'épaule : F1 moyen de 0,40 à 0,44 à réglages fixes ; ce sont les
   deux variables les plus utilisées par le modèle.
4. **Écartées : les variables relatives aux autres répétitions de la vidéo.** Dans REHAB26, chaque bloc contient les
   six cas : comparées à la médiane de leur bloc, les répétitions donnent un F1 moyen de 0,61. Mais une vidéo de
   patient peut ne contenir qu'un cas (les vidéos de calibration de M3.9 : 12 répétitions, toutes
   `LOW_ABDUCTION`) ; cette médiane serait alors elle-même une erreur.
5. Évaluation par participant, imbriquée (C8, `participant_split`) : pour chaque personne, réglages choisis parmi 6
   (taille des feuilles 1, 3 ou 5 ; part des variables : racine ou moitié) sur les quatre autres, avec des forêts de
   100 arbres, puis modèle de 300 arbres jugé sur elle. Modèle livré : réglages choisis de la même façon sur les cinq
   personnes (`min_samples_leaf` 3, `max_features` 0,5), puis entraîné sur toutes.
6. Résultats, personne non vue :

   | Mesure | Règles (M3.8) | Random Forest |
   |---|---|---|
   | F1 moyen des 5 erreurs | 0,31 | **0,44** |
   | F1 moyen, cadrage conseillé (10 à 60°) | 0,41 | **0,55** |
   | Répétitions incorrectes repérées | 43 % | **72 %** |
   | Répétitions correctes signalées à tort | 15 % | 31 % |
   | F1 `LOW_ABDUCTION` / `ARM_FORWARD` / `BENT_ARM` | 0,43 / 0,41 / 0,05 | 0,47 / 0,49 / 0,48 |
   | F1 `ELEVATED_SHOULDER` / `HEAD_TO_SIDE` | 0,21 / 0,44 | 0,27 / 0,51 |
   | Erreur de comptage (`rep_count_mae`) | 0,014 | 0,014 (comptage inchangé) |

7. **L'objectif F1 > 0,80 n'est pas atteint** : les erreurs se recoupent, le style change beaucoup d'une personne à
   l'autre (F1 moyen de 0,26 à 0,61 selon la personne jugée) et REHAB26 n'a que cinq personnes. À dire dans le
   rapport. Pistes : plus de personnes (vidéos de l'équipe) ; réglage du Sprint 3 sur la personne de calibration,
   jamais sur les vidéos de test.
8. Commandes : `python -m ai.training.arm_abduction.model` (évaluation, comparée aux règles) ; `--mlflow` enregistre
   l'essai dans l'expérience `arm-abduction-classifier` du serveur de `MLFLOW_TRACKING_URI` (tags `owner`, `dataset`,
   `split`, métriques `f1_macro`, `recall_incorrect`, `rep_count_mae`, `f1_<CODE>` et leurs versions « cadrage
   conseillé ») ; `--calibration` applique le modèle livré aux vidéos de calibration, jamais aux vidéos de test. La
   publication du modèle dans le registre est M3.11.
9. Vérification sur les vidéos de calibration de M3.9 (p1, 18/11) : 12 répétitions comptées sur 12, toutes
   étiquetées `LOW_ABDUCTION`, comme la vérité terrain ; le modèle ne s'appuie donc pas sur un mélange des cas dans
   la vidéo.
10. Environnement des chiffres ci-dessus (demande de la revue de M1, 22/11) : Python 3.11, numpy 2.4.6, pandas
    3.1.1 et scikit-learn 1.9.1, les versions de `infra/ai-requirements.lock` (celles de la CI) ; mêmes chiffres sur
    le PC de M3 avec pandas 2.2.3. Avec Python 3.12 et numpy 2.5.5 (revue de M1), les réglages choisis changent pour
    deux personnes et le F1 moyen passe à 0,434.

## Décisions de M3.11 (modèle dans le registre MLflow)

1. `--mlflow` enregistre l'essai et le modèle livré ; `--publish` le publie aussi : nouvelle version du modèle
   enregistré `arm-abduction-classifier`, qui prenait l'alias `production` (C8), celui que chargera `analyze()`
   (depuis M3.15 : alias `challenger`, la porte décide de la production, voir plus bas). Chaque
   publication crée une version et l'alias passe à la dernière ; les anciennes restent (retour possible en déplaçant
   l'alias).
2. Même format et même base locale que le squat (M2.11) : modèle au format skops (types de confiance `TRUSTED_TYPES`
   de M2), avec un exemple d'entrée qui donne les noms des variables ; sans `MLFLOW_TRACKING_URI`, base SQLite locale
   `mlruns/mlflow.db` (hors Git), artefacts à côté.
3. Le serveur vient de l'environnement, jamais du code : `MLFLOW_TRACKING_URI` (Compose local : `http://localhost:5000`
   ; DagsHub : l'adresse `.mlflow` du dépôt DagsHub), plus `MLFLOW_TRACKING_USERNAME` et `MLFLOW_TRACKING_PASSWORD`
   pour DagsHub (donnés par M1, jamais commités). Publication : `python -m ai.training.arm_abduction.model --publish`.
4. Chaque essai garde de quoi refaire les chiffres (revue de M1, 22/11) : versions de Python, numpy, pandas et
   scikit-learn (tags) et réglages retenus pour chaque personne (`reglages_par_personne.csv`).
5. Essai réel dans la copie de travail (base temporaire) : modèle livré publié en 19 s (16,5 Mo), relu par l'alias en
   0,3 s, mêmes prédictions que le modèle en mémoire.
6. DagsHub (M1.12) : publié le 01/12 depuis `main` sur le PC de M3 (`python -m ai.training.arm_abduction.model
   --publish`, jeton DagsHub de M3 dans les variables du terminal) : `arm-abduction-classifier@1`, alias
   `production`, essai `ab77aedcd8d6406096b2d3c3838ae50b` (expérience 2 du dépôt DagsHub
   `BADIAMOHAMEDAYMANE/coach-kine`), mêmes chiffres que M3.10. Le serveur MLflow de DagsHub accepte `log_model` du
   client MLflow 3.18 (envoi du modèle en moins de 3 min).
7. Relu par `analyze()` depuis DagsHub (vidéo de calibration p1, 01/12) : 5 répétitions sur 5 `LOW_ABDUCTION`,
   `model_version` `arm-abduction-classifier@1`, modèle chargé en 17,5 s (17 s de vidéo analysées en 32 s). Avec le
   délai de 10 s par requête choisi en M3.12, plusieurs requêtes de DagsHub l'ont dépassé et l'analyse est passée aux
   règles. D'où deux changements dans `analyze.py` : délai porté à 60 s (`MLFLOW_HTTP_DEFAULTS`, toujours réglable
   par l'environnement) ; un échec de chargement n'est plus gardé jusqu'au redémarrage du backend, mais retenté au
   plus tôt 5 min plus tard (`RETRY_AFTER_S`), sans faire attendre les vidéos entre-temps.

## Décisions de M3.12 (modèle branché dans le module du bras)

1. Même forme que le squat (M2.13) : `analyze_arm_abduction(world, image, fps, model)` étiquette chaque répétition
   avec le modèle quand `analyze()` le lui passe (`classify`), avec les règles de M3.8 sinon ; le comptage est le
   même dans les deux cas. Le module ne lit jamais MLflow : `analyze()` chargera le modèle (Sprint 3).
2. Entrées : `repetition_summaries` calcule `MODEL_FEATURES` comme à l'entraînement (résumé de chaque répétition et
   angle de vue signé de toute la vidéo) ; le modèle les reçoit dans l'ordre où il les a apprises
   (`feature_names_in_`). `model.py --calibration` passe maintenant par le module, comme le fera `analyze()`.
3. Seuil de confiance `CONFIDENCE_THRESHOLD = 0` : classe la plus probable, celle évaluée en M3.10 (chiffres
   inchangés). Il se règle au Sprint 3 sur les seules vidéos de calibration (p1).
4. De profil (angle de vue estimé au-delà de 60°), aucune erreur de côté (`ELEVATED_SHOULDER`, `HEAD_TO_SIDE`) n'est
   annoncée, comme pour les règles. Mesure sur REHAB26 (personne non vue, réglages du modèle livré) : de profil, le
   modèle annonçait 20 erreurs de côté, dont 6 justes ; les retirer change 20 étiquettes sur 1 668 (F1 moyen 0,448
   → 0,445, fausses alertes 30,7 % → 30,3 %, répétitions incorrectes repérées 71,7 % → 70,6 %).
5. Vérification sur les vidéos de calibration (p1, 27/11), modèle livré passé au module : 12 répétitions comptées
   sur 12, toutes étiquetées `LOW_ABDUCTION`, comme la vérité terrain.

## Réglage des seuils sur la calibration (Sprint 3, p1)

1. `python -m ai.training.arm_abduction.model --calibration` règle les seuils en deux temps. Sur REHAB26 : effet du
   seuil de confiance du module (`classify`), chaque personne jugée par un modèle entraîné sans elle, avec les
   réglages retenus pour elle et les erreurs de côté retirées de profil, comme dans le module
   (`person_out_probabilities`, `threshold_tradeoff`). Sur les vidéos de calibration (p1) : chaque répétition, avec
   son angle maximal bras / tronc, sa marge à la règle `LOW_ABDUCTION`, les probabilités de `CORRECT` et du type
   attendu, les types annoncés par le modèle et par les règles, puis le plus haut seuil qui les garde toutes
   (`highest_threshold`). Les vidéos de test (p2) ne sont jamais lues : elles servent à l'évaluation finale du
   Sprint 4.
2. Les vidéos de calibration (12 répétitions, une seule personne, toutes `LOW_ABDUCTION`) disent si une erreur est
   bien annoncée, pas combien de répétitions correctes le seraient à tort : les fausses alertes se mesurent sur
   REHAB26.
3. REHAB26, personne non vue (mêmes chiffres dans l'environnement de la CI et sur le PC de M3). Seuil 0 : chiffres de
   M3.10 avec les erreurs de côté retirées de profil (M3.12), d'où 71 % au lieu de 72 %.

   | Seuil | F1 moyen | F1, cadrage conseillé | Incorrectes repérées | Correctes signalées à tort | F1 `LOW_ABDUCTION` |
   |---|---|---|---|---|---|
   | **0** | **0,442** | **0,545** | **71 %** | 31 % | 0,464 |
   | 0,30 | 0,442 | 0,544 | 67 % | 27 % | 0,462 |
   | 0,35 | 0,439 | 0,540 | 61 % | 23 % | 0,476 |
   | 0,40 | 0,423 | 0,515 | 54 % | 19 % | 0,494 |
   | 0,45 | 0,406 | 0,483 | 46 % | 14 % | 0,513 |
   | 0,50 | 0,371 | 0,454 | 37 % | 11 % | 0,534 |
   | 0,60 | 0,280 | 0,322 | 25 % | 9 % | 0,528 |

4. Calibration p1 (PC de M3, 30/11) : 12 répétitions comptées sur 12 (5 et 7), toutes annoncées `LOW_ABDUCTION` par
   le modèle comme par les règles ; aucune autre règle déclenchée. Angle maximal de 102,2 à 113,1°, soit 2,0 à 13,0°
   sous la règle (115,149°) ; probabilité de `CORRECT` de 0,07 à 0,13, celle de `LOW_ABDUCTION` de 0,33 à 0,52.
5. **Seuil de confiance gardé à 0** (`CONFIDENCE_THRESHOLD`) : meilleur F1 moyen et meilleur rappel sur REHAB26, comme
   le demande la fiche de rôle (« rappel prioritaire ») ; à 0,35, au moins une vraie erreur de p1 ne serait déjà plus
   annoncée (0,30 les garde toutes). **Règle `LOW_ABDUCTION` gardée à 115,149°** : elle annonce les 12 répétitions de p1 (plus petite marge
   2,0°) ; sans répétition correcte dans p1, rien ne justifie de la déplacer (réglée sur REHAB26 pour qu'au plus 2 %
   des répétitions correctes la déclenchent). Les autres règles restent aussi inchangées.
6. Limite à dire dans le rapport : 31 % des répétitions correctes signalées à tort. Au point de fonctionnement des
   règles (seuil 0,45 : 46 % repérées et 14 % à tort ; règles : 43 % et 15 %), le modèle a un F1 moyen de 0,41 contre
   0,31. Pistes : seuil 0,30 (même F1, 27 % à tort, 12 sur 12 sur p1) si le test utilisateur (M5) montre que les
   fausses alertes gênent ; ou un seuil sur la probabilité de `CORRECT` plutôt que sur la meilleure erreur : sur p1,
   `CORRECT` ne dépasse pas 0,13 alors que la meilleure erreur n'a que 0,33 à 0,52 (la probabilité se partage entre
   les erreurs). La règle de décision est commune avec le squat (M2.13) : à voir avec M2.

## Évaluation finale (Sprint 4, vidéo de test p2)

1. `python -m ai.training.arm_abduction.final_evaluation` passe chaque vidéo de test (une personne jamais vue, qui
   n'a servi à aucun réglage) par `analyze()`, comme dans l'application : contrôle de la vidéo, squelette MediaPipe,
   modèle publié (`arm-abduction-classifier@1`, lu sur DagsHub sans jeton depuis que le dépôt est public), module du
   bras ; puis la compare à la vérité terrain. `--group calibration` mesure les vidéos de p1 de la même façon, pour
   comparaison. Lancée le 01/12 sur le PC de M3, une fois les seuils figés (#79) : la vidéo de test n'avait encore
   jamais été analysée.
2. Résultats :

   | Vidéos | Comptées / attendues | Signalées incorrectes | Type attendu | Durée de l'analyse |
   |---|---|---|---|---|
   | Test, p2 (1 vidéo, 9,9 s) | 3 / 3 | 3 / 3 | 2 / 3 (la 3e : `ELEVATED_SHOULDER`) | 49,9 s, dont 36,4 s de chargement du modèle |
   | Calibration, p1 (2 vidéos, 17,1 et 24,4 s) | 12 / 12 | 12 / 12 | 12 / 12 | 38,0 s (dont 18,9 s de chargement) et 23,5 s |

3. Comptage juste sur les trois vidéos réelles (écart 0 ; objectif : 1 au plus). Sur la personne jamais vue, toutes
   les répétitions sont signalées incorrectes, mais une sur trois avec un autre type que celui attendu : une épaule
   qui remonte au lieu d'un bras pas assez haut. `ELEVATED_SHOULDER` est l'erreur la moins bien reconnue sur REHAB26
   (F1 0,27).
4. Limites, à dire dans le rapport : une seule vidéo de test (3 répétitions, une personne) et aucune répétition
   correcte parmi les vidéos réelles, donc aucune mesure des fausses alertes hors de REHAB26 ; des vidéos en ligne
   (décision 0011), pas des patients. Ces chiffres illustrent le fonctionnement ; ils ne mesurent pas une précision.
5. Temps : sans le chargement du modèle, l'analyse va à peu près à la vitesse de la vidéo (23,5 s pour 24,4 s) ; le
   premier chargement depuis DagsHub ajoute 18 à 36 s, une seule fois par processus (le backend garde ensuite le
   modèle).

## M3.15 — Candidats du bras et porte champion / challenger

Même organisation que le squat (#90, M2), décidée avec M1 et M2 (fiche 0015 pour le seuil).

1. **Candidats** (`model.py --model`) : `random_forest`, le Random Forest de M3.10 (version 1), et
   `gradient_boosting` (`HistGradientBoostingClassifier` : classes équilibrées, 200 itérations sans arrêt anticipé,
   20 répétitions au moins par feuille, `l2_regularization` 1 ; réglages essayés : taux d'apprentissage 0,05 ou 0,1,
   7 ou 15 feuilles). Chaque candidat est jugé comme le module décide : chaque personne par un modèle entraîné sans
   elle, erreurs de côté retirées de profil, classe annoncée par `classify` avec le seuil du modèle.
2. **Seuil rangé avec le modèle** : attribut `confidence_threshold_`, lu par le module (`model_threshold`) ;
   `CONFIDENCE_THRESHOLD` (0) reste le secours des modèles qui n'en ont pas, comme la version 1. Random Forest : 0.
   Gradient boosting : choisi sans la personne jugée parmi 0 ; 0,05 ; … ; 0,7 : le meilleur F1 moyen des erreurs
   dont les fausses alertes ne dépassent pas celles du Random Forest de la version 1 de plus de 0,02 (le plafond de
   la porte). Revenir à une ancienne version remet aussi son seuil.
3. **Un essai MLflow par candidat** (tags `candidate`, `run_kind` = `training`, `task` = `M3.15`), avec les mesures
   de chaque personne (`per_person.csv`), le seuil (paramètre `confidence_threshold`) et la taille du modèle
   (`model_size_mb`), que lit la porte.
4. **Publication** : `--publish` crée une version avec l'alias `challenger`, jamais `production`. Seule la porte
   (`promotion.py`) la met en production, si elle réussit ses quatre contrôles : mesures REHAB26 (F1 moyen au moins
   +0,02, fausses alertes au plus +0,02), personnes (au plus une en net recul de plus de 0,05), calibration p1 (pas
   plus d'erreurs manquées et pas moins de codes justes que le champion), compatibilité (relue comme `analyze()`,
   seuil lisible, 100 Mo au plus). Décision et contrôles notés sur la version ; ancien champion en `previous`.
5. **Dans Docker, comme en production** (condition de M1) : MediaPipe ne donne pas tout à fait le même squelette
   selon la machine. Sur p1, la version 1 annonce 1 `ELEVATED_SHOULDER` sur 5 répétitions dans l'image du backend
   chez M1, aucune sur macOS ni sur Windows, ni dans la même image sur le PC de M3 (porte à blanc du 17/12). Les
   essais et la porte tournent donc dans l'image du backend, la plus proche de la production ; la porte y juge les
   deux modèles sur le même squelette. Code d'entraînement, vérité terrain et jeux sont montés en lecture seule. Sans
   `.env`, `docker run` plutôt que `docker compose`. PowerShell, depuis la racine du dépôt (jeton DagsHub dans les
   variables du terminal seulement, jamais dans un fichier, un message ni une commande tapée, qui resterait dans
   l'historique de PowerShell) :

   ```powershell
   docker build -f infra/backend.Dockerfile -t coach-kine-backend .
   $env:MLFLOW_TRACKING_URI = "https://dagshub.com/BADIAMOHAMEDAYMANE/coach-kine.mlflow"
   $env:MLFLOW_TRACKING_USERNAME = "<identifiant DagsHub>"
   # jeton lu dans le presse-papiers, en une seule ligne : elle attend qu'il soit copié sur DagsHub (une quarantaine
   # de caractères) ; ne rien coller quand elle attend, seulement Entrée
   $null = Read-Host "Copie le jeton sur DagsHub, reviens ici et appuie sur Entrée" -AsSecureString; $env:MLFLOW_TRACKING_PASSWORD = (Get-Clipboard -Raw).Trim(); Set-Clipboard -Value " "; "Longueur du jeton : $($env:MLFLOW_TRACKING_PASSWORD.Length)"
   $docker = @("run", "--rm", "-v", "${PWD}\ai\training:/app/ai/training:ro",
               "-v", "${PWD}\data\ground_truth:/app/data/ground_truth:ro", "-v", "C:\dev\datasets:/datasets:ro",
               "-e", "KINE_DATASETS=/datasets", "-e", "MLFLOW_TRACKING_URI", "-e", "MLFLOW_TRACKING_USERNAME",
               "-e", "MLFLOW_TRACKING_PASSWORD", "coach-kine-backend")
   docker @docker python -m ai.training.arm_abduction.model --model random_forest --mlflow      # référence du champion
   docker @docker python -m ai.training.arm_abduction.model --model gradient_boosting --publish # challenger
   docker @docker python -m ai.training.arm_abduction.promotion <version> --champion-run <essai> --dry-run
   docker @docker python -m ai.training.arm_abduction.promotion <version> --champion-run <essai>
   ```

   Durées sur un PC portable (17/12) : 4 min pour le Random Forest, 18 min pour le gradient boosting (environ 130
   apprentissages ; rien ne s'affiche avant la fin de la validation croisée), 2 min pour la porte. Les avertissements
   « Bad git executable » de MLflow viennent de l'image, qui n'a pas Git : sans effet sur l'essai.

6. **Règles d'équipe avant la soutenance** (M1) : M3.15 seulement après M3.13 ; plus de changement de l'alias
   `production` après le samedi 19 décembre au soir (chaque fusion sur `main` redémarre le backend) ; si la version 2
   passe, l'évaluation finale (vidéo de test p2) est refaite une seule fois et publiée telle quelle.

## Résultats du bras (pour le rapport)

| Mesure | Résultat | Source |
|---|---|---|
| F1 moyen des 5 erreurs, personne non vue | 0,44 (règles : 0,31) ; objectif 0,80 non atteint | REHAB26, M3.10 |
| Répétitions incorrectes repérées / correctes signalées à tort | 71 % / 31 % (règles : 43 % / 15 %) | REHAB26, réglage des seuils |
| Erreur de comptage | 0,014 répétition par bloc (REHAB26) ; 0 sur les 3 vidéos réelles | M3.8, évaluation finale |
| Vidéo de test (p2, jamais vue) | 3 / 3 comptées, 3 / 3 signalées, type attendu 2 / 3 | évaluation finale |
| Vidéos de calibration (p1) | 12 / 12 comptées, 12 / 12 `LOW_ABDUCTION` | réglage des seuils, évaluation finale |
| Temps d'analyse d'une vidéo de 30 s, 2 cœurs | 46,6 s (objectif : moins de 2 min) ; 18 à 36 s de plus au premier chargement du modèle | temps d'analyse, évaluation finale |
