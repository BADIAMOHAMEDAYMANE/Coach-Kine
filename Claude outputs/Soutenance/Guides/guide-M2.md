# Le projet en une page (à connaître par cœur)

**Coach-Kine** est une application web de rééducation à domicile. Le **patient** envoie la vidéo d'un exercice ; une **IA de vision par ordinateur** compte les répétitions, classe chacune en correcte ou incorrecte avec le type d'erreur, et affiche un message de correction. Le **kinésithérapeute** suit ses patients, commente et prescrit un programme. L'**administrateur** ne voit que des statistiques d'usage, **jamais** les vidéos ni les résultats.

**Périmètre :** deux exercices (`squat`, `arm_abduction`), vidéos téléversées (pas de temps réel), pas de modèle de langage. Projet Capstone IA de 30 jours, équipe de six.

![Architecture globale](../images/architecture.png)
*Architecture globale : frontend sur Vercel, API et IA sur une VM Azure, modèles sur DagsHub.*

## Chiffres clés (vérifiés au 21 décembre 2026)

| Élément | Valeur |
|---|---|
| Période de développement | 2 novembre – 20 décembre 2026 (historique analysé) |
| Blocs | frontend, backend, IA, contrats, infrastructure/qualité |
| Contrats | 8 (C1 à C8), figés à J2, 7 actifs (C6 en réserve) |
| Fiches de décision | 16 |
| Jobs de la CI | 10, dont 6 conditionnent le déploiement |
| Tests | backend 229 (journal), IA environ 290, frontend 165, infra 17 |
| IA, F1 macro sur personne jamais vue | squat 0,43 ; bras 0,44 ; objectif de 0,80 **non atteint** |
| En ligne depuis | 14 décembre 2026 ; vrais modèles depuis le 20 décembre |

## Les six rôles

| Membre | Rôle | Votre phrase d'accroche |
|---|---|---|
| M1 — Aymane | Chef de projet et plateforme de livraison | « Je pilote l'équipe et je livre le code jusqu'en ligne. » |
| M2 — Adil-Bouhoum | IA du squat et extraction de pose | « Je transforme une vidéo en squelette et je juge chaque squat. » |
| M3 — AchrafAbderrazik | IA du bras et module d'analyse | « Mon `analyze()` relie tout et ne plante jamais. » |
| M4 — younesmach04v2 | Backend et base de données | « Mon API reste en ligne quoi qu'il arrive à l'IA. » |
| M5 — Othmanno | Frontend et test utilisateur | « Le site marche sur un mode démo puis sur l'API réelle, sans réécriture. » |
| M6 — Ilias | Qualité, validation et surveillance | « Une version défaillante ne part pas en ligne, et la production reste visible. » |

## Le chemin d'une vidéo (à pouvoir raconter en 30 secondes)

1. Le patient envoie la vidéo **directement à l'API** (jamais via Next.js). 2. L'API contrôle (rôle, extension, 50 Mo, 60 s), range le fichier, répond tout de suite « en attente ». 3. En tâche de fond, `analyze()` extrait le squelette (MediaPipe), vérifie qu'une personne est visible, compte les répétitions et classe chacune. 4. Le résultat (format C4, **codes d'erreur** seulement) est enregistré. 5. Le navigateur interroge l'API toutes les 5 s, puis affiche le résultat ; le texte vient du catalogue C5.

## Vocabulaire minimal

| Terme | Sens |
|---|---|
| **Contrat (C1–C8)** | Format d'échange entre blocs, écrit et figé à J2 ; modifié seulement par une PR « contrat » |
| **Stub** | Simulation d'un composant (`ai/stub.py` renvoie l'exemple officiel de C4) : personne n'attend personne |
| **C4** | Format de sortie de l'IA (`AnalysisResult`, `Repetition`) |
| **C5** | Catalogue des codes d'erreur et des messages |
| **`AI_MODE`** | `stub` ou `local`, lu par le backend ; la VM est en `local` depuis le 20/12 |
| **REHAB26** | Jeu de données public de gestes de rééducation (5 personnes) |
| **F1 macro** | Moyenne des F1 par type d'erreur |
| **Champion / challenger** | Un nouveau modèle ne devient `production` que s'il passe la porte (`gate.py`) |
| **Quality Gate** | Seuils de SonarQube (≥ 80 % de couverture et ≤ 3 % de duplication sur le nouveau code) |
| **P95** | Temps de réponse sous lequel se trouvent 95 % des requêtes |
| **NaN** | « Pas de valeur » : une image sans personne est en NaN, **jamais** en 0 |

> **Règle d'or devant le jury :** dire ce qui est fait, ce qui n'est pas fait, et ne jamais inventer. « C'est une limite connue, voici pourquoi et ce que nous ferions » est toujours meilleur qu'une réponse improvisée.


# Votre partie en détail

Les sections suivantes sont numérotées de 1 à 14. Elles sont tirées du code et des journaux du dépôt ; ce qui n'y est pas confirmé est signalé comme tel.


> Source unique : le dépôt `Coach-Kine` au 2026-12-21 (dernier commit du squat : `9d6c6c2`, 2026-12-20). Chaque chiffre porte sa source (journal, fiche, README, code). Ce qui n'est écrit nulle part est marqué « non confirmé dans le dépôt ». Aucun fichier du dépôt n'a été modifié.

# 1. Rôle et périmètre

**Qui.** M2 (GitHub : Adil-Bouhoum) est propriétaire de l'IA du squat et de l'extraction de pose (`docs/CONTEXT.md`, tableau des rôles).

**Ce que M2 possède seul :**
- `ai/core/pose.py` : vidéo vers points clés MediaPipe au format C8 ;
- `ai/exercises/squat.py` : module d'exercice « squat » (variables, comptage, règles, usage du modèle) ;
- `ai/overlay.py` : vidéo annotée ;
- `ai/training/squat/` : entraînement, évaluation, comparaison, suivi MLflow, porte champion / challenger, contrôle des vidéos réelles ;
- `data/catalogs/squat.csv` (contrat C5) et `data/ground_truth/squat.csv` (vérité terrain des vidéos réelles).

**Ce que M2 partage avec M3 :** `ai/core/toolkit.py` (boîte à outils C8), `ai/core/real_videos.py` (décision 0012), `ai/training/gate.py` (journal M2 du 2026-12-20).

**Contrats.** M2 produit C5 (squat) et C8 (`contracts/coach_contracts/keypoints.py`, `mlflow_conventions.py`, avec M3) ; il utilise C1 et C4 (journal M2, en-tête).

**Ce que M2 ne fait pas.** `analyze()` (`ai/core/analyze.py`) et le module du bras appartiennent à M3. `analyze()` est le chef d'orchestre : contrôle de la vidéo, `pose.extract()`, NO_PERSON_DETECTED et LOW_VISIBILITY, chargement de `squat-classifier@production`, appel de la fonction du squat, puis `overlay.render()`. Le backend (M4) traduit les codes avec le catalogue C5. M2 fournit les briques, M3 les enchaîne (décision 0008, contrat C4).

**En une phrase.** « Je transforme une vidéo en squelette, je compte les squats, et pour chacun je dis s'il est correct ou quelle erreur il contient, parmi cinq codes du catalogue. »

**Périmètre du projet** (`docs/CONTEXT.md`) : deux exercices, vidéos téléversées (pas de temps réel), pas de LLM. Le squat est un pipeline classique : vision par ordinateur et apprentissage supervisé.

# 2. Fichiers et composants

| Chemin | Rôle | Fonctions / classes clés |
|---|---|---|
| `ai/core/pose.py` | Vidéo vers points clés C8 (float32, (images, 33, 4), NaN sans personne), espaces « image » et « world » | `model_path`, `_landmarks_to_array`, `_to_arrays`, `extract` |
| `ai/exercises/squat.py` | Module squat : variables, comptage, règles, modèle, règle de décision | `REQUIRED_POINTS`, `FEATURES`, `MODEL_FEATURES`, `body_axes`, `squat_features`, `estimated_view_angle`, `repetition_features`, `depth_signal`, `count_repetitions`, `RULES`, `rule_errors`, `classify`, `model_threshold`, `repetition_summaries`, `model_probabilities`, `analyze_squat` (`@register(Exercise.SQUAT)`) |
| `ai/overlay.py` | Vidéo annotée H.264 : squelette vert / orange / gris, bandeau d'erreur | `SKELETON`, `ERROR_LABELS`, `active_repetition`, `label`, `draw`, `render` |
| `ai/core/toolkit.py` (M2 + M3) | Boîte à outils C8 | `load_rehab26`, `clean`, `normalize`, `joint_angle`, `participant_split` |
| `ai/core/real_videos.py` (M2 + M3) | Vérité terrain des vidéos réelles, extraits, contrôles communs, rapport | `load_ground_truth`, `prepare_clips`, `frame_checks`, `check_video`, `report` |
| `ai/training/gate.py` (M2 + M3) | Contrôles communs de la porte | `Check`, `check_metrics`, `check_people`, `per_person_table` |
| `ai/training/squat/data_check.py` | Contrôle des données REHAB26 (M2.6) | `camera_view_angle`, `with_views`, `inventory`, `annotation_shift` |
| `ai/training/squat/dataset.py` | Table d'entraînement et pouvoir de séparation (AUC) | `feature_table`, `KEY_VARIABLES`, `separation_table` |
| `ai/training/squat/counting.py` | Réglage et mesure du comptage et des règles, une personne de côté | `blocks`, `count_grid`, `leave_one_person_out`, `fit_rules`, `rules_summary` |
| `ai/training/squat/train.py` | Random Forest : évaluation par participant, seuil propre au modèle, essai MLflow, publication | `make_model`, `tune`, `cross_validate`, `choose_threshold`, `own_threshold`, `fit_final`, `log_run`, `main` |
| `ai/training/squat/candidates.py` | Modèles candidats | `Candidate`, `candidates`, `EncodedXGBoost` |
| `ai/training/squat/compare_models.py`, `compare_rules.py` | Comparaison de modèles (sans réentraîner) et de règles de décision | `latest_trainings`, `most_probable`, `curves`, `choose` |
| `ai/training/squat/promotion.py` | Porte du squat, quatre contrôles | `check_calibration`, `check_compatibility`, `champion_judged`, `promote` |
| `ai/training/squat/tracking.py` | Essais MLflow : serveur, tags communs, état Git | `default_tracking_uri`, `git_state`, `experiment_run`, `RUN_KINDS` |
| `ai/training/squat/real_videos.py` | Contrôles propres au squat sur les vidéos réelles (M2.9) | `quality_checks`, `check_video` |
| `ai/training/squat/notebooks/` | Notebooks exécutés (M2.6, M2.7, M2.8, M2.11, M2.15) | lus sans rien relancer |
| `contracts/coach_contracts/keypoints.py`, `mlflow_conventions.py` | Contrat C8 | `LANDMARKS`, `INDEX`, `validate_keypoints` ; `EXPERIMENT`, `REGISTERED_MODEL`, `PRODUCTION_ALIAS`, `model_version_string` |
| `data/catalogs/squat.csv` | Contrat C5 : cinq codes et messages | `SHALLOW_SQUAT`, `KNEES_INSIDE`, `KNEES_FORWARD`, `LIFTED_HEELS`, `TORSO_TO_SIDE` |

**Tests.** Commande `.venv/bin/python -m pytest ai/tests --collect-only -q`, lancée le 2026-12-21 : **289 tests collectés** dans `ai/tests` (collecte seulement, aucun test exécuté par moi). Propres à M2 : `test_pose` (8), `test_overlay` (8), `test_squat_counting` (12), `test_squat_data_check` (5), `test_squat_experiments` (18), `test_squat_features` (9), `test_squat_model` (9), `test_squat_real_videos` (9), `test_squat_train` (12), `test_toolkit` (12) : **102 tests**. Partagés avec M3 : `test_real_videos` (26), `test_catalog_rehab26` (2). Les autres fichiers (`test_analyze_*`, `test_arm_*`, `test_fake_pose`, `test_stub`) relèvent de M3.

# 3. Architecture et fonctionnement

## 3.1 Vue d'ensemble

```
 vidéo patient (.mp4 / .mov, <= 60 s, <= 50 Mo)
        |
        v
 [analyze() — M3]  contrôle de la vidéo (format, durée)
        |
        v
 [1] pose.extract()  -- MediaPipe PoseLandmarker (mode vidéo, 1 personne, modèle "full")
        |   image : float32 (images, 33, 4) = x, y, z, visibilité   (pour dessiner)
        |   world : float32 (images, 33, 4) en mètres, centré hanches (pour les angles)
        |   personne absente = NaN partout, jamais 0
        v
 [analyze() — M3]  NO_PERSON_DETECTED (> 50 % d'images sans personne)
                   LOW_VISIBILITY (< 50 % d'images avec tous les REQUIRED_POINTS visibles)
        |
        v
 [2] analyze_squat(world, image, fps, model=None)  — M2   (interface décision 0008)
        |-- toolkit.clean : visibilité < 0,5 -> NaN, trous <= 5 images comblés, lissage sur 5 images
        |-- squat_features : 11 variables par image, repère du corps, en longueurs de tronc
        |-- depth_signal -> count_repetitions : machine à états à deux seuils (0,30 / 0,15)
        |-- repetition_features : 5 statistiques x 11 variables = 55 variables par répétition
        |-- estimated_view_angle : de profil si > 60 degrés
        |   modèle disponible ?  oui -> model_probabilities -> classify (P(CORRECT) < seuil du modèle)
        |                        non -> rule_errors (RULES, une règle par code C5)
        v
 liste de Repetition (C4) : index, start_s, end_s, label, errors (codes C5), key_angle_deg
        |
        v
 [3] overlay.render() (appelé par analyze()) -> <nom>_annotee.mp4 (H.264)
        |
        v
 AnalysisResult (C4) -> backend (M4) traduit les codes avec data/catalogs/squat.csv (C5)
                     -> frontend (M5) : messages, conseils, vidéo annotée
```

Pipeline d'entraînement, hors production (`ai/training/squat/`) :

```
 REHAB26 ex. 6 --load_rehab26--> feature_table (1 662 lignes) --participant_split (une personne de côté)-->
 tune (réglage imbriqué) -> cross_validate -> own_threshold (sous 15 % de fausses alertes)
 -> fit_final (5 personnes) -> log_run (MLflow / DagsHub) -> promote (quatre contrôles) -> alias production
```

## 3.2 Étapes de l'inférence

1. **Extraction** (`pose.extract`). OpenCV lit les images, MediaPipe `PoseLandmarker` (API Tasks, `RunningMode.VIDEO`, `num_poses=1`) détecte le squelette. L'horodatage `round(len(results) * 1000 / fps)` est strictement croissant, exigé en mode vidéo. Le fichier de modèle `pose_landmarker_full.task` (≈ 9 Mo) reste hors du dépôt (`AI_POSE_MODEL`, journal M2.5).
2. **Format C8** (`_to_arrays`). Deux tableaux float32 `(images, 33, 4)` : `image` (x, y normalisés, pour dessiner) et `world` (mètres, origine aux hanches, pour les angles). Image sans personne : NaN, jamais 0 ; `validate_keypoints` refuse les zéros. Coordonnées « image » non bornées à [0, 1] : MediaPipe extrapole hors cadre (C8, M2.2).
3. **Contrôles de présence** (M3, décision 0008) : voir le schéma. Seuils fixés a priori, jamais réglés sur nos vidéos de test.
4. **Nettoyage** (`toolkit.clean`, lignes 73 à 89) : visibilité inférieure à 0,5 devient NaN, trous de 5 images au plus interpolés, moyenne glissante centrée sur 5 images.
5. **Variables par image** (`squat_features`). `normalize` centre sur les hanches et divise par la longueur médiane du tronc ; `body_axes` définit un repère du corps. Onze variables (`FEATURES`) : angles du genou (et gauche, droit), de la hanche, hauteur hanche au-dessus du genou, rapport genoux / chevilles, avancée du genou, hauteur du talon, inclinaisons du tronc et des épaules. Un test vérifie l'indépendance à la position de la caméra (30, 45, 90 degrés).
6. **Comptage** (`depth_signal`, `count_repetitions`). Profondeur relative = hauteur des hanches dans l'image ramenée à l'amplitude de la vidéo (centiles 5 et 95) ; angle du genou en secours seulement. Machine à états : DEBOUT vers BAS à `DEPTH_HIGH = 0,30`, BAS vers DEBOUT à `DEPTH_LOW = 0,15`. Moins de `MIN_REP_S = 1` s : ignorée ; plus de `MAX_REP_S = 6` s : gardée et signalée.
7. **Variables par répétition** (`repetition_features`). Par variable : `bottom` (au genou le plus fléchi), `min`, `max`, `delta` (bottom moins la valeur de départ), `maxdev` (plus grand écart au départ). 11 × 5 = 55 variables, `MODEL_FEATURES`. `delta` et `maxdev` effacent la posture propre à chaque personne.
8. **Angle de vue** (`estimated_view_angle`) : 0 degré de face, 90 de profil, écart médian de 6 degrés avec l'angle réel de REHAB26 (docstring). Au-delà de `PROFILE_VIEW_DEG = 60`, les erreurs latérales ne sont pas annoncées.
9. **Étiquetage.** Avec modèle : `model_probabilities` puis `classify`, qui annonce l'erreur la plus probable dès que P(`CORRECT`) est strictement sous le seuil du modèle (`model_threshold`, attribut `confidence_threshold_` ; secours `CONFIDENCE_THRESHOLD = 0,10`). Sans modèle : `rule_errors` applique `RULES` (par exemple `SHALLOW_SQUAT` si `hip_angle_delta > -39,502`). Le comptage est identique (test `test_counting_is_the_same_with_or_without_a_model`).
10. **Sortie C4.** `Repetition` : `index`, `start_s`, `end_s` (dixième de seconde), `label`, `errors`, `key_angle_deg` (genou au plus bas, borné à 0–180). Jamais de texte patient : le message vient du catalogue C5.
11. **Vidéo annotée** (`overlay.render`, M3.13). MP4 H.264 `yuv420p` `faststart`, même cadence et même nombre d'images, sans son. Un rendu qui échoue laisse `annotated_video` vide sans faire échouer l'analyse (`analyze._annotated_video`).

## 3.3 Interface avec `analyze()` (décision 0008)

- Le module expose `REQUIRED_POINTS` et `fn(world, image, fps, model=None) -> list[Repetition]`, enregistrée par `@register`.
- `world` et `image` sont les tableaux **bruts** de `pose.extract()` : le module les nettoie lui-même (pas de double nettoyage).
- `analyze()` charge `squat-classifier@production` **une fois par processus** (`functools.cache`) et le passe en `model`. Serveur injoignable, modèle non publié ou illisible : `(None, None)`, règles, `model_version` vide, nouvel essai après `RETRY_AFTER_S = 300` s. Modèle qui échoue sur une vidéo : `_repetitions` retombe sur `model=None`.
- Le module squat ne lit jamais MLflow (journal M2.13).


![Pipeline d'analyse : de la vidéo aux répétitions classées](../images/pipeline-ia.png)
*Pipeline d'analyse : de la vidéo aux répétitions classées*

![Place du module du squat dans analyze() (propriété de M3)](../images/analyze.png)
*Place du module du squat dans analyze() (propriété de M3)*

# 4. Technologies et justification des choix

Il existe des décisions écrites pour le modèle par exercice (0004), l'interface (0008), les vidéos réelles (0012) et la règle de décision (0015), mais **aucune fiche ne compare MediaPipe à un autre estimateur de pose**. Les raisons ci-dessous sont sourcées ou marquées « déduction ».

| Technologie | Rôle | Pourquoi (source) | Alternative écartée |
|---|---|---|---|
| **MediaPipe Pose** (1.2.2 dans C8 et `pose.py`, 1.2.3 dans les fichiers de verrouillage déployés ; API Tasks, modèle « full » ≈ 9 Mo) | 33 points du corps par image, espaces image et world | Angles 3D directs (`pose_world_landmarks`) ; REHAB26 est livré avec des points clés **MediaPipe** (C8), donc même format à l'entraînement et à l'inférence (déduction) ; installé sur la VM Azure (`plan-tp-integrateur.md`) | Autre estimateur : **non confirmé dans le dépôt**. L'ancienne API `mp.solutions.pose` n'existe plus en 1.2.2 (C8) |
| **OpenCV** | Lecture des images, fps | Déjà requis (`ai/requirements.txt`) | Non discuté |
| **NumPy + pandas** | Tableaux C8, variables, tables, mesures | NaN natif pour les points absents ; `.to_numpy()` après alerte Sonar (M2.23) | Boucles Python (déduction) |
| **scikit-learn, Random Forest** (300 arbres, `class_weight="balanced"`, graine 0) | 6 classes (`CORRECT` + 5 codes) sur 55 variables | Journal M2.11 : valeurs manquantes acceptées, importances lisibles, mesures qui parlent à un kiné | Gradient boosting 0,449, régression logistique 0,446, XGBoost 0,433 contre 0,429 (journal 2026-12-14) : écart non significatif à 5 personnes ; XGBoost jamais publié (absent de l'image du backend) |
| **Règles par seuils** (`RULES`) | Baseline et secours | Référence (F1 macro 0,38, M2.8) ; marche sans MLflow | — |
| **MLflow + DagsHub** | Essais, registre `squat-classifier`, alias | C8 ; DagsHub héberge MLflow dès le Sprint 2 (`CONTEXT.md`, 0010) ; chaque essai garde commit Git, `git_dirty`, versions de Python, numpy, pandas, scikit-learn (`tracking.py`) | Dossier local : refusé par MLflow 3.18, base SQLite `mlruns/` en repli (M2.11) |
| **skops** | Format du modèle sous MLflow 3 | Imposé par MLflow 3 ; arbres déclarés de confiance (`trusted_types`) | Non discuté |
| **imageio-ffmpeg + Pillow** (H.264, yuv420p, faststart) | Vidéo annotée | Même H.264 sous Windows et Docker Linux, ce que l'OpenCV de pip ne garantit pas (M2.14) | Écriture OpenCV ; polices système (non garanties dans Docker : libellés sans accents) |
| **Jeu REHAB26, exercice 6** | Seul jeu d'entraînement | 554 répétitions × 3 caméras = 1 662 lignes, 5 personnes (M2.6) ; codes identiques au catalogue C5 (M2.3) | Vidéos Pexels pour entraîner : exclues (0012) |
| **Validation par participant** (`GroupKFold`) | Une personne de côté, chacune à son tour | Règle C8 ; 0,75 sur personne vue contre 0,43 sur inconnue (M2.11) | Découpage aléatoire : écarté, il gonflerait les chiffres |

# 5. Explication du code

## Extrait 1 — `ai/core/pose.py:48-55` : « NaN, jamais 0 »

```python
    shape = (len(results), NUM_LANDMARKS, len(CHANNELS))
    image = np.full(shape, np.nan, dtype=np.float32)
    world = np.full(shape, np.nan, dtype=np.float32)
    for i, result in enumerate(results):
        if result.pose_landmarks and result.pose_world_landmarks:
            image[i] = _landmarks_to_array(result.pose_landmarks[0])
            world[i] = _landmarks_to_array(result.pose_world_landmarks[0])
    return image, world
```

- Ligne 48 : forme voulue = (images, 33 points, 4 canaux), prise dans le contrat C8.
- Lignes 49-50 : on **commence** par tout remplir de NaN en float32 : une image où personne n'est vu reste NaN sans rien faire de plus.
- Lignes 51-52 : on parcourt les résultats et on ne remplit que si MediaPipe a fourni une personne et ses coordonnées 3D.
- Lignes 53-54 : on garde la première personne et on convertit ses 33 points en tableau (33, 4).
- Ligne 55 : on rend les deux espaces, « image » pour dessiner, « world » pour les angles.
- Test : `test_arrays_follow_c8_and_missing_person_is_nan`.

## Extrait 2 — `ai/exercises/squat.py:235-245` : compter sans double comptage

```python
    cores, start, down = [], 0, False
    for i, value in enumerate(depth):
        if np.isnan(value):
            continue
        if not down and value >= high:
            down, start = True, i
            while start > 0 and depth[start - 1] > low:  # remonter jusqu'au franchissement de `low`
                start -= 1
        elif down and value <= low:
            down = False
            cores.append((start, i))
```

- Ligne 235 : `cores` recevra les répétitions ; `down` dit si la personne est en bas.
- Lignes 236-238 : lecture image par image ; une profondeur inconnue (NaN) est sautée.
- Lignes 239-240 : debout et profondeur à 0,30 ou plus : la répétition commence.
- Lignes 241-242 : on recule tant que la profondeur reste au-dessus de 0,15, pour placer le début là où le mouvement a vraiment commencé.
- Lignes 243-245 : en bas et profondeur repassée sous 0,15 : répétition terminée et enregistrée.
- Deux seuils parce qu'un seul laisserait le bruit créer de faux squats (test `test_noise_between_the_two_thresholds_does_not_add_repetitions`). Réglés une personne de côté sur REHAB26 (M2.8).

## Extrait 3 — `ai/exercises/squat.py:277-284` : la règle `p_correct`

```python
def classify(probabilities: pd.DataFrame, threshold: float | None = None) -> pd.Series:
    """Classe annoncée pour chaque répétition (une ligne de probabilités par répétition, colonnes CLASSES), règle
    DECISION_RULE : l'erreur la plus probable si la probabilité de CORRECT est strictement sous `threshold`, sinon
    CORRECT. Un seuil plus bas donne moins de fausses alertes mais laisse passer plus d'erreurs. None :
    CONFIDENCE_THRESHOLD, lu au moment de l'appel."""
    threshold = CONFIDENCE_THRESHOLD if threshold is None else threshold
    errors = probabilities.drop(columns=CORRECT)
    return errors.idxmax(axis=1).where(probabilities[CORRECT] < threshold, CORRECT)
```

- Ligne 277 : entrée = tableau de probabilités, une ligne par répétition, une colonne par classe.
- Lignes 278-281 (docstring) : une erreur n'est annoncée que si P(`CORRECT`) est **strictement** sous le seuil.
- Ligne 282 : sans seuil fourni, on prend celui de secours (0,10), lu à l'appel.
- Ligne 283 : on retire la colonne `CORRECT` ; restent les cinq erreurs.
- Ligne 284 : `idxmax` donne l'erreur la plus probable ; `where(..., CORRECT)` la garde seulement si P(`CORRECT`) est sous le seuil, sinon met `CORRECT`.
- Un seuil bas est prudent : peu de fausses alertes, quelques erreurs manquées. C'est la règle choisie pour le squat (fiche 0015).

## Extrait 4 — `ai/exercises/squat.py:342-347` : modèle ou règles, même comptage

```python
    bounds, summaries, profile = repetition_summaries(world, image, fps)
    if model is not None and len(summaries):
        labels = classify(model_probabilities(model, summaries, profile), model_threshold(model))
        all_errors = [[] if label == CORRECT else [label] for label in labels]
    else:
        all_errors = [rule_errors(summary, profile=profile) for summary in summaries.to_dict("records")]
```

- Ligne 342 : une seule fonction compte et résume les répétitions, pour l'inférence **et** l'entraînement (pas de doublon).
- Ligne 343 : modèle utilisé s'il existe et s'il y a au moins une répétition (test `test_no_repetition_means_no_call_to_the_model`).
- Ligne 344 : probabilités puis `classify` au seuil porté par ce modèle.
- Ligne 345 : correcte = aucun code ; incorrecte = un code (le modèle n'en annonce qu'un, comme REHAB26).
- Lignes 346-347 : sans modèle, les règles peuvent annoncer zéro, un ou plusieurs codes ; `profile` coupe les erreurs latérales de profil dans les deux branches.

## Extrait 5 — `ai/training/gate.py:42-51` : la porte, contrôle des mesures

```python
def check_metrics(challenger: dict[str, float], champion: dict[str, float] | None) -> Check:
    """Mesures une personne de côté (clés f1_macro et false_alarms) : au moins +GATE_MIN_F1_GAIN de F1 macro, au plus
    +GATE_MAX_FALSE_ALARM_RISE de fausses alertes. Sans champion (`None`) : réussi."""
    if champion is None:
        return Check("metrics", True, "aucun champion")
    gain = challenger["f1_macro"] - champion["f1_macro"]
    rise = challenger["false_alarms"] - champion["false_alarms"]
    passed = gain >= GATE_MIN_F1_GAIN - TOLERANCE and rise <= GATE_MAX_FALSE_ALARM_RISE + TOLERANCE
    return Check(
        "metrics",
        passed,
        f"F1 macro {gain:+.3f} (au moins +{GATE_MIN_F1_GAIN}), fausses alertes "
        f"{rise:+.3f} (au plus +{GATE_MAX_FALSE_ALARM_RISE})",
    )
```

- Ligne 42 : compare les mesures du challenger et du champion, toutes deux sur des personnes jamais vues.
- Lignes 45-46 : pas de champion, réussi d'office.
- Lignes 47-48 : `gain` = différence de F1 macro ; `rise` = hausse des fausses alertes.
- Ligne 49 : passe seulement si `gain >= 0,02` **et** `rise <= 0,02` ; `TOLERANCE` (1e-9) absorbe les arrondis.
- Lignes 50-51 : un `Check` avec une phrase en clair, notée ensuite sur la version MLflow.
- Marge de prudence : avec cinq personnes, un écart plus petit n'est pas significatif et « à égalité, le champion reste » (docstring de `gate.py`).

# 6. Scénarios concrets

Ces scénarios décrivent le comportement du code ; ce ne sont pas des résultats mesurés sur de vraies vidéos de test (elles restent cachées, décision 0012).

**1. Vidéo de face, squat trop peu profond.** `analyze()` valide la vidéo, `pose.extract()` rend les points, les contrôles passent. `analyze_squat` compte sur la hauteur des hanches (fiable de face ; l'angle du genou y est moins fiable : 94,6 % de creux nets contre 100 %, M2.6). La fermeture de la hanche (`hip_angle_delta`) est faible : la règle `SHALLOW_SQUAT` se déclenche (seuil -39,502), ou, avec le modèle, P(`CORRECT`) passe sous le seuil et `SHALLOW_SQUAT` est l'erreur la plus probable. La répétition sort `incorrect`, `errors = ["SHALLOW_SQUAT"]`. La vidéo annotée affiche le squelette orange et « Squat 2 / 5 : pas assez profond » ; le backend affiche « Le squat n'est pas assez profond. » avec le conseil du catalogue. Réserve : `SHALLOW_SQUAT` est la mieux reconnue (F1 0,67), pas infaillible.

**2. Vidéo sans personne.** Toutes les images sont NaN (test `test_real_extraction_of_an_empty_scene`). `analyze.check_person` voit plus de 50 % d'images sans personne et lève NO_PERSON_DETECTED : `status = failed`, message « Aucune personne détectée sur N % des images ». `analyze_squat` n'est jamais appelé (test `test_analyze_with_real_extraction_reports_no_person`). Personne présente mais corps caché sur plus de la moitié des images : LOW_VISIBILITY.

**3. Vidéo de profil.** `estimated_view_angle` dépasse 60 degrés : `profile = True`. `rule_errors` saute `KNEES_INSIDE` et `TORSO_TO_SIDE`, et `model_probabilities` met leur probabilité à 0. Raison (README M2.8) : de profil, elles sont invisibles dans REHAB26 (rappel nul, 11 % de fausses alertes). Comptage, `SHALLOW_SQUAT`, `KNEES_FORWARD`, `LIFTED_HEELS` restent jugés. Le F1 macro du modèle est le plus bas de profil (0,33 contre 0,49 entre 10 et 30 degrés, notebook M2.11), d'où la consigne « de face, légèrement de biais ». La vidéo `pexels_8837118` (p4, presque de profil) est acceptée : l'angle de vue n'écarte pas de vidéo (0012).

**4. Modèle indisponible, repli sur les règles.** `MLFLOW_TRACKING_URI` vide, DagsHub injoignable ou version illisible : `production_model` rend `(None, None)` et note l'échec ; les vidéos suivantes n'attendent pas, nouvel essai après 300 s. `analyze_squat(..., model=None)` compte pareil puis applique `RULES`. `model_version` reste vide. Prix connu : les règles font de fausses alertes `LIFTED_HEELS` de face sur la calibration p1 (5 sur 5, journaux M2.9 et M2.12) ; le modèle n'en fait aucune au seuil 0,10 (M2.15). Le repli est plus bruité, le service continue.

**5. Challenger refusé par la porte.** `train --model gradient_boosting --publish` entraîne, choisit le seuil propre du modèle sous 15 % de fausses alertes, publie une version avec l'alias `challenger`. Quatre contrôles : `metrics`, `people`, `calibration`, `compatibility`. Calcul à partir du journal, **pas une exécution de la porte après M2.15 (non confirmée dans le dépôt)** : gradient boosting à son seuil 0,01 = F1 macro 0,375 contre 0,379 pour le Random Forest, gain de -0,004, inférieur à +0,02 : `metrics` échouerait ; la version garderait `challenger`, avec `gate = refused` et `gate_reason`, et `production` ne bougerait pas. Fait réel antérieur (journal du 2026-12-14) : avant M2.15, le gradient boosting passait les quatre contrôles « de justesse » (+0,020 de F1, -6,4 points de fausses alertes), mais M2 a gardé le Random Forest : gain non significatif à cinq personnes. `--force` passe outre les contrôles 1 à 3, jamais la compatibilité.

# 7. Difficultés rencontrées et solutions

| Date / tâche | Difficulté | Solution |
|---|---|---|
| 2026-11-06, M2.2 | REHAB26 hors contrat : float64, 701 images sans personne codées 0 (sur 214 097), coordonnées « image » de -1,78 à 2,51 | Contrat inchangé ; `load_rehab26` convertit en float32 et remplace 0 par NaN ; coordonnées hors [0, 1] autorisées |
| 2026-11-06, M2.3 | MediaPipe 1.2.2 n'a plus `mp.solutions.pose` | API Tasks `PoseLandmarker` avec fichier `.task` |
| 2026-11-06, M2.6 | De face, l'angle du genou est moins fiable | Comptage sur la hauteur des hanches (erreur 0,04 contre 0,19 genou seul, 0,64 de face) |
| 2026-11-07, M2.7 | Consigne « trois quarts » de M2.6 contredite : `KNEES_INSIDE` tombe à 0,67 puis 0,53 d'AUC ; erreurs qui se recoupent | Consigne révisée : de face, légèrement de biais (10 à 30 degrés) ; Random Forest |
| 2026-11-10, M2.8 | Double comptage sur le bruit ; vidéo lancée pendant la descente ; erreurs latérales invisibles de profil | Deux seuils 0,30 / 0,15 ; référence prise en fin de répétition ; pas de règle latérale de profil ; critère Sprint 1 atteint (± 1 partout) |
| 2026-11-17, M2.9 | Pas de vidéos de l'équipe ; `LIFTED_HEELS` : 5 fausses alertes sur 5 de face ; `pexels_8402111` non conforme | Vidéos Pexels (0012), jamais pour entraîner ; vidéo écartée, pas corrigée ; `LIFTED_HEELS` renvoyé à M2.16 (non cochée) |
| 2026-11-19, M2.11 | Objectif F1 > 0,80 non atteint ; MLflow 3.18 refuse un dossier | Constat honnête (limite : 5 personnes) ; base SQLite locale ; format skops |
| 2026-11-22 à 26, revue de M1 | En 4K, 3 squats sur 5 jugés corrects au lieu de 5 (squat 2 en `LIFTED_HEELS`, 0,49) | Résolution de chaque fichier notée (colonne `note`) ; évaluation dans la résolution notée |
| 2026-11-24, M2.14 | Entrée M2.13 perdue à une fusion ; H.264 non reproductible | Entrée rétablie le 26 ; ffmpeg d'`imageio-ffmpeg` |
| 2026-12-14 | Expériences sans trace commune ; risque de promouvoir sur du bruit | Un essai MLflow par expérience (`run_kind`) ; porte à quatre contrôles |
| 2026-12-15, M2.15 | 37 % de fausses alertes | Règle `p_correct`, seuil 0,10 : 13,4 % de fausses alertes, 61,9 % d'erreurs repérées |
| 2026-12-20, M2.15 (suite) | Le seuil dépend du modèle | Seuil rangé avec le modèle (fiche 0015), `gate.py` commun, imports de la PR #97 rétablis |

# 8. Tests, validation et résultats

**Tests.** 289 collectés (voir section 2) ; journal du 2026-12-14 : « 274 tests réussis, `ruff check .` propre » ; journal du 2026-11-26 : 221 tests avec REHAB26, vidéos de test et modèle MediaPipe, 203 réussis et 18 ignorés sans eux. Les journaux citent des « sabotages volontaires » (on casse le code pour vérifier que le test le voit) : 7 en M2.11, 7 en M2.13, 9 en M2.14, 8 en M2.9, tous détectés. Tests de principe : `test_each_person_is_predicted_by_a_model_that_never_saw_them`, `test_tuning_never_sees_the_test_person`, `test_the_module_uses_the_threshold_carried_by_the_model`, `test_publication_passes_the_four_checks_or_stays_challenger`, `test_a_test_video_never_runs_the_squat_module`.

**Résultats REHAB26, une personne de côté, réglage imbriqué.**

| Mesure | Règles | Random Forest v1 | Random Forest, seuil 0,10 | Source |
|---|---|---|---|---|
| F1 macro (moyenne des 5 erreurs) | 0,38 | 0,43 | 0,379 | journal M2.8, M2.11, M2.15 |
| Rappel des incorrects | 0,67 | 0,86 | 61,9 % | idem |
| Fausses alertes | 14 % | 37 % | 13,4 % | idem |

- **Comptage** : tous les blocs à ± 1 répétition (165 blocs, personne non vue), erreur moyenne 0,05 (M2.8) ; 0,048 relevé en M2.12.
- **Par erreur** (notebook M2.11) : `SHALLOW_SQUAT` 0,67, `TORSO_TO_SIDE` 0,34 (règles 0,15), `KNEES_FORWARD` 0,33, `KNEES_INSIDE` 0,25 ; `KNEES_FORWARD` prise pour `LIFTED_HEELS` dans 65 cas sur 165.
- **Entre personnes** : F1 macro de 0,26 à 0,60, fausses alertes de 5 % à 88 %. **Angle de vue** : 0,49 à 10-30 degrés, 0,33 de profil ; l'ajouter comme variable ne change rien (0,43).
- **Autres modèles** (2026-12-14) : 0,429 Random Forest, 0,449 gradient boosting, 0,446 régression logistique, 0,433 XGBoost. Après M2.15, gradient boosting à son seuil 0,01 : 13,4 % de fausses alertes, 54,7 % repérées, F1 0,375 (README M2.15).
- **Vidéos réelles** (décision 0012) : 4 vidéos, 4 personnes, 17 squats tous corrects. Calibration p1 (720p) : 5 squats sur 5 ; règles : 5 fausses alertes `LIFTED_HEELS` ; modèle : 0 fausse alerte. En 4K : 3 sur 5 (journal du 2026-11-26). Ces vidéos mesurent le comptage et les fausses alertes, pas la détection des erreurs.
- **Vidéo annotée p1** : 495 images sur 495, 1,9 Mo contre 8,6 Mo, rendu en 6,2 s pour 16,5 s (M2.14). **Pose** : 8,5 s de vidéo (254 images), 100 % de personne détectée, ≈ 9 s de calcul (M2.5).

**Objectif non atteint.** Le cahier des charges demandait F1 supérieur à 0,80 par type d'erreur. Ce n'est **pas atteint** : meilleur F1 par erreur 0,67, F1 macro 0,43 puis 0,379 après seuil. Le dépôt l'explique par les données : 0,75 sur une personne déjà vue, 0,43 sur une inconnue, et deux autres familles de modèles à 0,45. M2 a demandé à M1 de le dire dans le rapport (M2.11). Le seuil est un choix produit : moins de fausses alertes, un quart d'erreurs repérées en moins (M2.15).

# 9. Limites et perspectives

**Limites (sourcées).**
- Cinq personnes dans REHAB26 : les erreurs se voient différemment chez chacun (M2.11).
- Erreurs latérales non jugées de profil ; il faut filmer de face ou légèrement de biais (M2.7, M2.8).
- `LIFTED_HEELS` : fausses alertes de face avec les règles, modèle peu sûr de lui (0,27 à 0,44 sur p1) ; tâche M2.16 non cochée (`sprint-3.md`).
- Vidéos réelles : squats corrects seulement ; résultats de p2 à p4 non regardés (M2.9). **Évaluation finale du squat sur ces vidéos : non confirmée dans le dépôt** (il existe `ai/training/arm_abduction/final_evaluation.py` pour le bras, rien d'équivalent côté squat).
- Sensibilité à la résolution : 5 sur 5 en 720p, 3 sur 5 en 4K.
- `squat-classifier@1` publié avant M2.15 : pas d'attribut de seuil, seuil de secours 0,10. Republication `train --publish --force` annoncée (journal du 2026-12-20) ; **faite : non confirmé dans le dépôt**.
- Messages du catalogue : cinq lignes à `validated_by_kine = false`.
- Temps d'analyse d'une vidéo de 60 s sur la VM : tâche M1.20 non cochée ; **non confirmé**.

**Perspectives (journaux).** Variables plus riches (courbes complètes de la répétition, M2.11) ; vidéos de l'équipe et plus de personnes ; M2.16 (`LIFTED_HEELS`, seuil « debout ») ; ajuster le plafond de 15 % selon les retours (README M2.15, « plafond de départ ») ; relecture des messages par un kinésithérapeute.

# 10. Questions probables du jury et réponses

**Q1. Pourquoi MediaPipe ?**

Il donne 33 points en 2D et en 3D sans entraîner de modèle de vision, et il s'installe avec le reste de l'IA sur la VM. REHAB26 est fourni avec des points MediaPipe : entraînement et inférence partagent le même format (fait de C8 ; en faire la raison du choix est ma lecture). Honnêtement, le dépôt ne contient pas de comparaison écrite avec un autre estimateur.

**Q2. Pourquoi un Random Forest ?**

Nous avons 1 662 lignes de 55 variables et cinq personnes : un réseau de neurones risquerait de surapprendre (raisonnement de ma part, pas écrit comme décision). Le Random Forest accepte les valeurs manquantes et donne des importances lisibles : avancée du genou, fermeture de la hanche. J'ai essayé gradient boosting, régression logistique et XGBoost : 0,449, 0,446 et 0,433 contre 0,429, non significatif à cinq personnes. Le facteur limitant est la quantité de données.

**Q3. Pourquoi le F1 macro ?**

Le F1 macro (`rules_summary`) calcule un F1 par code d'erreur puis la moyenne : une erreur rare pèse autant qu'une fréquente. C'est aussi une métrique obligatoire de la convention C8 (`f1_macro`, `recall_incorrect`, `rep_count_mae`). Je l'accompagne des fausses alertes, qui comptent pour le patient.

**Q4. Comment évitez-vous la fuite de données ?**

J'évalue toujours une personne de côté : `participant_split` (GroupKFold) empêche qu'une personne soit à la fois en entraînement et en test ; les trois caméras d'une répétition restent ensemble. Le réglage est lui aussi imbriqué dans les quatre autres personnes. Des tests le vérifient. L'écart 0,75 contre 0,43 montre pourquoi c'est indispensable.

**Q5. Cinq personnes, est-ce suffisant ?**

Non, et je le dis : F1 macro 0,43 sur inconnue, 0,75 sur personne vue, F1 par personne de 0,26 à 0,60. REHAB26 est le seul jeu d'entraînement autorisé ; les vidéos libres de droits servent à calibrer et tester (décision 0012). Je ne revendique pas l'objectif de 0,80.

**Q6. Pourquoi filmer de face, légèrement de biais ?**

Parce que les erreurs s'y voient le mieux : F1 macro 0,49 entre 10 et 30 degrés contre 0,33 de profil ; AUC de `KNEES_INSIDE` 0,67 de trois quarts puis 0,53 de profil. De profil, le module n'annonce plus les erreurs latérales plutôt que de les inventer.

**Q7. Pourquoi NaN et pas 0 ?**

Zéro est une coordonnée valide : il ferait passer une image vide pour un squelette réel. NaN se propage sans fausser les calculs et `clean` sait l'interpoler sur de courts trous. REHAB26 codait les images vides par 0 (701 sur 214 097) : `load_rehab26` les remet en NaN, `validate_keypoints` refuse les zéros.

**Q8. Que fait la porte champion / challenger ?**

Une version publiée devient `challenger` et ne remplace le champion (`production`) que si elle passe quatre contrôles : F1 macro de +0,02 au moins sans plus de +0,02 de fausses alertes, au plus une personne en net recul (plus de 0,05), pas plus de fausses alertes que le champion sur la vidéo p1, et lecture compatible avec `analyze()` (100 Mo au plus). L'ancien champion garde l'alias `previous` ; à égalité, le champion reste.

**Q9. Pourquoi un seuil, et pourquoi 15 % ?**

Sans seuil, 37 % des squats corrects étaient signalés faux. J'ai fixé un plafond de 15 %, proche des règles (14 %), et gardé le seuil qui repère le plus d'erreurs dessous : 0,10 pour le Random Forest, soit 13,4 % de fausses alertes et 61,9 % d'erreurs repérées. Ce plafond est un « plafond de départ, à ajuster » (README M2.15).

**Q10. Pourquoi compter avec les hanches ?**

C'est le signal le plus fiable, de face aussi : erreur de 0,04 répétition par bloc contre 0,19 pour le genou seul et 0,64 de face (README M2.8). L'angle du genou reste le secours si les hanches sont immobiles ou les points « image » absents.

**Q11. Et si le modèle est indisponible ?**

`analyze()` retombe sur les règles : même comptage, étiquette par seuils, `model_version` vide, nouvel essai de chargement après 300 s. L'analyse n'échoue pas. Le prix : plus de fausses alertes `LIFTED_HEELS` de face (5 sur 5 sur p1 avec les règles).

**Q12. L'objectif F1 > 0,80 n'est pas atteint : que répondez-vous ?**

Que c'est vrai et documenté : meilleur F1 par erreur 0,67, macro 0,43. La limite vient des données : 0,75 sur personne vue, 0,43 sur inconnue, deux autres familles de modèles à 0,45. Je n'ai pas gonflé les chiffres : j'ai gardé la validation par participant.

**Q13. Que mesurent vos vidéos Pexels ?**

17 squats, 4 personnes, tous corrects : elles mesurent le comptage et les fausses alertes, pas la détection des erreurs (mesurée sur REHAB26). p1 sert à calibrer, p2 à p4 à tester, résultats non regardés avant l'évaluation finale ; jamais pour entraîner.

**Q14. Cela marche-t-il sur une vraie vidéo ?**

Sur p1 : 5 squats comptés sur 5 et aucune fausse alerte avec le modèle. C'est un seul exemple, et en 4K la même scène donne 3 sur 5 (journal du 2026-11-26) : je n'affirme pas de robustesse générale. L'évaluation finale n'est pas dans le dépôt.

**Q15. Pourquoi un repère du corps ?**

Pour que les variables ne dépendent ni de la caméra ni de la taille : `normalize` centre sur les hanches et divise par le tronc, `body_axes` fixe des axes propres au corps. Un test tourne le squelette de 30, 45 et 90 degrés et vérifie que rien ne bouge.

**Q16. Que garde chaque essai MLflow ?**

Les tags C8 (`owner`, `dataset`, `split`), les métriques obligatoires, le commit Git et `git_dirty`, les versions de Python, numpy, pandas et scikit-learn, et les réglages par personne. DagsHub héberge le serveur ; `analyze()` lit `squat-classifier@production` et écrit `model_version`. Retour arrière : déplacer l'alias puis redémarrer le backend.

**Q17. Pourquoi imageio-ffmpeg pour la vidéo annotée ?**

Pour un H.264 lisible partout, identique sous Windows et dans Docker Linux ; l'OpenCV de pip ne le garantit pas. Libellés courts sans accents car la police intégrée de Pillow n'en a pas ; le message complet reste celui du catalogue C5.

**Q18. Qui fait quoi avec M3, et pourquoi deux règles de décision ?**

M3 possède `analyze()` ; M2 fournit un module qui respecte l'interface 0008. Pour la décision (fiche 0015), chaque exercice garde la sienne : le squat utilise un seuil sur P(`CORRECT`) (plus d'erreurs repérées à fausses alertes égales) ; le bras garde le seuil 0 (F1 0,44 contre 0,40 avec l'autre règle). Inconvénient assumé : deux règles à expliquer.

# 11. Questions pièges et erreurs à éviter

1. **« 43 % de bonnes réponses ? »** Non : 0,43 est un F1 macro (moyenne de cinq F1 par erreur) sur personnes jamais vues. Distinguer rappel des incorrects, fausses alertes, exactitude (0,76 pour les règles).
2. **« L'objectif de 0,80 est atteint ? »** Non. Dire : 0,67 au mieux par erreur, 0,43 en macro, limite expliquée par les cinq personnes.
3. **« Personne absente = 0 ? »** Non : NaN (C8, `validate_keypoints`).
4. **« Vous comptez avec l'angle du genou ? »** Non : hauteur des hanches, genou en secours. Ne pas confondre le signal de comptage et la variable de `SHALLOW_SQUAT` (`hip_angle_delta`, AUC 0,97).
5. **« Validé sur vos vidéos de test ? »** Non : les vidéos Pexels ne contiennent que des squats corrects, résultats de test non regardés, évaluation finale non présente dans le dépôt. Les erreurs sont mesurées sur REHAB26.
6. **« Le seuil de 0,5 proposé par M1 ? »** Le seuil n'est pas universel : 0,10 pour le Random Forest, 0,01 pour le gradient boosting sous le même plafond de 15 %. Avec l'ancienne règle de M2.11, à 0,5, les fausses alertes tombent à 17 % mais seulement 54 % des erreurs sont repérées, F1 macro 0,38. Le seuil est rangé avec le modèle (`confidence_threshold_`, fiche 0015).
7. **« Le modèle est rechargé à chaque vidéo ? »** Non : une fois par processus (`functools.cache`) ; un alias déplacé n'est vu qu'après redémarrage du backend ; échec : nouvel essai après 300 s.
8. **« Messages validés par un kiné ? »** Non : `validated_by_kine = false` pour les cinq lignes de `squat.csv`. Les codes sont validés contre REHAB26 (M2.3), pas les phrases. L'IA ne renvoie que des codes ; le texte vient du catalogue C5, traduit par le backend.

# 12. Discours oral (≈ 2 minutes, ≈ 300 mots)

Bonjour. Je suis M2 : j'ai construit la partie « squat » de l'IA, de la vidéo jusqu'au code d'erreur.

Le principe tient en quatre étapes. D'abord, MediaPipe Pose détecte trente-trois points du corps sur chaque image. Je les range dans un format commun, le contrat C8 : un tableau par image, et surtout, quand personne n'est détecté, des NaN et jamais des zéros, pour ne pas confondre une image vide avec un vrai point.

Ensuite, je compte les squats. Je suis la hauteur des hanches avec une machine à états à deux seuils, ce qui évite de compter deux fois le bruit. Sur REHAB26, sur une personne jamais vue, le comptage est à plus ou moins une répétition sur tous les blocs.

Puis chaque squat est résumé en cinquante-cinq variables, calculées dans un repère du corps pour ne dépendre ni de la caméra ni de la taille. Un Random Forest dit s'il est correct ou quelle erreur il contient, parmi cinq codes du catalogue. Si le modèle est indisponible, des règles prennent le relais : le service continue.

Un point important sur l'évaluation : je teste toujours sur une personne que le modèle n'a jamais vue. Résultat honnête : F1 macro de 0,43, alors que l'objectif était 0,80. Il n'est pas atteint : sur une personne déjà vue on obtient 0,75, donc la limite vient des cinq personnes du jeu de données, pas de l'algorithme. J'ai fixé un seuil pour limiter les fausses alertes à environ 13 %, au prix d'un quart d'erreurs repérées en moins.

Enfin, chaque essai est suivi dans MLflow sur DagsHub, et un nouveau modèle ne passe en production que s'il réussit quatre contrôles : la porte champion-challenger.

Ma suite : reprendre l'erreur sur les talons, et plus de personnes pour mieux généraliser. Merci.

# 13. Checklist de maîtrise

- [ ] Je sais ce que M2 possède seul et ce qu'il partage avec M3 (`toolkit.py`, `real_videos.py`, `gate.py`).
- [ ] Je peux dessiner le pipeline vidéo, pose, angles, comptage, variables, règles ou modèle, codes C5, vidéo annotée.
- [ ] Je sais expliquer le format C8 : float32 (images, 33, 4), deux espaces, NaN et jamais 0.
- [ ] Je sais ce que fait `analyze()` (M3) et ce que fournit mon module (décision 0008).
- [ ] Je connais les seuils de comptage (0,30 / 0,15) et pourquoi il y en a deux.
- [ ] Je sais pourquoi on compte sur les hanches (0,04 contre 0,19 ; 0,64 de face).
- [ ] Je sais décrire `repetition_features` : bottom, min, max, delta, maxdev ; 11 × 5 = 55 variables.
- [ ] Je connais les cinq codes C5 et leur AUC (0,97 ; 0,96 ; 0,93 ; 0,76 ; 0,72).
- [ ] Je sais expliquer la validation par participant et l'écart 0,75 contre 0,43.
- [ ] Je sais ce qu'est le F1 macro ici et le distinguer du rappel et des fausses alertes.
- [ ] Je connais les chiffres clés : F1 macro 0,43 ; rappel 0,86 ; fausses alertes 37 % ; après seuil 13,4 % et 61,9 %.
- [ ] Je sais dire que l'objectif de 0,80 n'est pas atteint, et pourquoi.
- [ ] Je sais expliquer `p_correct`, le plafond de 15 % et pourquoi le seuil appartient au modèle (fiche 0015).
- [ ] Je connais les quatre contrôles de la porte et les alias `challenger`, `production`, `previous`.
- [ ] Je sais ce qui se passe si le modèle est indisponible (règles, `model_version` vide, 300 s).
- [ ] Je sais pourquoi les erreurs latérales ne sont pas jugées de profil et la consigne de cadrage.
- [ ] Je sais ce que mesurent (et ne mesurent pas) les vidéos Pexels : 4 vidéos, 17 squats corrects.
- [ ] Je sais citer les limites : 5 personnes, `LIFTED_HEELS` (M2.16 non faite), messages non validés, résolution.
- [ ] Je dis « non confirmé dans le dépôt » plutôt que d'inventer.

# 14. Faits chiffrés vérifiés

**Données** (journal M2.1, README `ai/training/squat/` M2.6, C8)
- REHAB26 squat = exercice 6 ; 5 personnes, 15 séquences, 554 répétitions × 3 caméras = 1 662 lignes ; 276 correctes, 55 ou 56 par erreur.
- 701 images sans personne (codées 0) sur 214 097, soit 0,33 %. Répétition de 1 à 6 s, médiane 2,4 s.

**Pose et contrôles** (journal M2.5, décision 0008, `ai/core/analyze.py`)
- MediaPipe 1.2.2 (C8) ou 1.2.3 (fichiers de verrouillage déployés), API Tasks, modèle « full » ≈ 9 Mo, 1 personne ; 33 points, 4 canaux, float32.
- NO_PERSON_DETECTED si plus de 50 % d'images sans personne ; LOW_VISIBILITY si moins de 50 % d'images avec tous les points utiles visibles (≥ 0,5).

**Variables et comptage** (`squat.py`, README M2.7 et M2.8)
- 11 variables × 5 statistiques = 55 ; AUC de référence : 0,97 (`SHALLOW_SQUAT`), 0,96 (`KNEES_FORWARD`), 0,93 (`LIFTED_HEELS`), 0,76 (`KNEES_INSIDE`), 0,72 (`TORSO_TO_SIDE`).
- Seuils 0,30 / 0,15, centiles 5 et 95, profil au-delà de 60 degrés, écart médian de l'angle estimé 6 degrés.
- Comptage : ± 1 sur tous les blocs, 165 blocs, erreur moyenne 0,05 (0,048 en M2.12).

**Modèle** (journaux M2.8, M2.11, M2.15, 2026-12-14 ; README M2.15)
- Règles : exactitude 0,76, rappel 0,67, fausses alertes 0,14, F1 macro 0,38.
- Random Forest v1 (300 arbres, graine 0) : F1 macro 0,43, rappel 0,86, fausses alertes 37 %.
- Seuil 0,10 : 13,4 % de fausses alertes, 61,9 % repérées, F1 macro 0,379 (0,429 avant) ; p1 : 5 squats, 0 fausse alerte.
- Personne vue 0,75, inconnue 0,43, autres modèles 0,45. F1 par erreur : 0,67 ; 0,34 ; 0,33 ; 0,25 (notebook M2.11). Entre personnes : 0,26 à 0,60.
- Angle de vue : 0,49 (10-30 degrés), 0,33 (profil). Modèles du 14 décembre : 0,429 ; 0,449 ; 0,446 ; 0,433. Gradient boosting à 0,01 : 13,4 %, 54,7 %, 0,375.
- Random Forest publié : 18 Mo (`gate.py`) ; `squat-classifier@1`, alias `production`, 2026-11-28 (M2.12).

**Porte** (`ai/training/gate.py`) : +0,02 de F1 macro, +0,02 de fausses alertes, recul de 0,05, une personne, 100 Mo.

**Vidéos réelles** (`data/ground_truth/squat.csv`, 0012, M2.9, M2.14)
- 4 vidéos, 17 squats (5 + 5 + 3 + 4), tous corrects, vue de +1 à +60 degrés. p1 : 5 sur 5 (720p), 3 sur 5 (4K).
- Vidéo annotée p1 : 495 images sur 495, 1,9 Mo contre 8,6 Mo, 6,2 s de rendu pour 16,5 s de vidéo.

**Tests** : 289 collectés le 2026-12-21 (non exécutés), dont 102 propres à M2 et 28 partagés avec M3 ; journal du 2026-12-14 : 274 réussis, Ruff propre.

**Non confirmé dans le dépôt** : comparaison écrite de MediaPipe avec un autre estimateur ; republication de `squat-classifier` après M2.15 ; évaluation finale du squat sur p2 à p4 ; temps d'analyse d'une vidéo de 60 s sur la VM (M1.20) ; F1 de `LIFTED_HEELS` sur personne inconnue ; relecture des messages par un kinésithérapeute.


# Questions transversales (toute l'équipe doit savoir répondre)

**1. Pourquoi un monolithe modulaire et pas des microservices ?**
Une équipe de six sur 30 jours n'a pas besoin de la complexité des services répartis. Un seul processus d'API lance l'analyse en tâche de fond ; l'IA est un module Python. Le contrat C4 permettrait de la séparer plus tard si la charge l'exigeait (décision 0001).

**2. À quoi servent les contrats figés ?**
À travailler en parallèle. Chaque bloc s'appuie sur un format écrit à J2 et testé ; jusqu'à J18, chacun a utilisé des simulations (stub de l'IA, mode démo du frontend). Modifier un contrat exige une PR approuvée par les consommateurs.

**3. Quel est le résultat de l'IA, et l'objectif est-il atteint ?**
Non. L'objectif était un F1 supérieur à 0,80 par type d'erreur ; nous obtenons un F1 macro de 0,43 (squat) et 0,44 (bras) sur une personne jamais vue. La cause principale est le jeu de données : 5 personnes. Nous l'assumons et avons ajouté des garde-fous (repli sur les règles, refus des vidéos inexploitables, seuil qui limite les fausses alertes).

**4. Pourquoi ne pas avoir utilisé un grand modèle de langage ?**
Le périmètre l'exclut : l'objectif est un retour structuré et reproductible (codes d'erreur et messages validés d'un catalogue), pas un texte généré. C'est une vision par ordinateur classique plus un apprentissage supervisé.

**5. Comment protégez-vous les données de santé ?**
Ce qui est en place : rôles relus en base à chaque requête, droits dans les requêtes (404 pour une ressource d'autrui), l'admin n'accède qu'à des statistiques, HTTPS avec HSTS, secrets hors du code, base jamais exposée. Ce qui n'est **pas** fait : aucune étude RGPD, pas de limitation des tentatives de connexion. Les données actuelles sont des données de démonstration.

**6. Qu'est-ce qui empêche de mettre en ligne une version cassée ?**
La CI : le déploiement dépend de six jobs (tests frontend, backend et IA, vérification des modèles, performance JMeter, Quality Gate SonarQube). Limite honnête : la branche `main` n'est pas protégée techniquement (dépôt privé gratuit) : la chaîne bloque la **mise en ligne**, pas la **fusion**.

**7. Pourquoi une machine virtuelle Azure et pas un service géré ?**
L'analyse vidéo demande MediaPipe, de la mémoire, un volume pour les vidéos et PostgreSQL : une VM avec Docker Compose réunit tout. Le quota Azure standard était à 0 : la VM est en **Spot** (moins chère, mais interruptible, arrêtée la nuit). Décision 0010.

**8. Que se passe-t-il si le modèle ne se charge pas ?**
`analyze()` retombe sur les règles : le résultat reste « done », `model_version` est vide. Une alerte Grafana « modèle non chargé » le rend visible. Un retour silencieux aux règles a été constaté le 20 décembre et a justifié cette alerte et un contrôle après chaque déploiement.

**9. Comment avez-vous utilisé les assistants d'IA ?**
De façon encadrée : `AGENTS.md` fixe les règles (ne modifier que ses dossiers, ne pas toucher aux contrats sans le signaler), chaque journal indique ce que l'assistant a produit, et le membre relit et reste responsable. Nous ne présentons pas ce code comme écrit sans assistance.

**10. Quelle a été la plus grande difficulté ?**
Techniquement : peu de personnes dans les données (risque de sur-apprentissage sur les individus), traité par une validation par participant. Organisationnellement : une PR « contrat » fusionnée sans approbation parce que GitHub n'applique pas CODEOWNERS sur un dépôt privé gratuit ; nous avons posé une règle d'équipe et obtenu l'accord après coup.

**11. Qu'est-ce qui n'est pas terminé ?**
La vidéo annotée n'est pas servie à l'interface, la gestion des comptes admin et l'ajout de patient depuis l'interface manquent, le temps d'analyse sur la VM n'est pas mesuré, les expériences de validation de la chaîne ne sont pas faites, et le test utilisateur n'est pas documenté.

**12. Que feriez-vous avec plus de temps ?**
Plus de personnes et de vidéos réelles, messages relus par un kinésithérapeute, protection de `main` (GitHub Pro), limitation des tentatives de connexion et étude RGPD, notification des alertes, vidéo annotée lisible.

**13. Quelle est la place d'Ilias (M6) dans le projet ?**
M6 reprend la responsabilité de la qualité, de la validation et de la surveillance (jobs de CI, SonarQube, JMeter, Prometheus, Grafana). Ces composants ont été construits avant son attribution ; il en assume l'exploitation et l'évolution et reprend les tâches ouvertes de ce domaine. Ne jamais dire qu'il a écrit ce qui existait déjà.
