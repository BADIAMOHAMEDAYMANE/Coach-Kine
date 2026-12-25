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


Source : dépôt `/Users/aymanebadia/Coach-Kine` (branche `m5/email-sans-regex`, état du 2026-12-21). Chaque affirmation vient d'un fichier ou de `docs/journal/M3.md` ; sinon elle est marquée « non confirmé dans le dépôt ». Les extraits de code sont copiés tels quels, avec chemin et ligne.

# 1. Rôle et périmètre

**Projet.** Coach de kinésithérapie à domicile (Capstone IA, équipe de 6, deux exercices `squat` et `arm_abduction`, vidéos uploadées, pas de temps réel, pas de LLM : `docs/CONTEXT.md`). Le patient envoie une vidéo ; l'IA compte les répétitions, classe chacune en correcte ou incorrecte avec le code d'erreur ; le backend traduit les codes en messages avec le catalogue C5.

**M3** (`AchrafAbderrazik` dans `.github/CODEOWNERS`) possède :

- `ai/core/analyze.py` : point d'entrée `analyze(video_path, exercise) -> AnalysisResult` (contrat C4), registre d'exercices, contrôles communs, chargement des modèles MLflow, vidéo annotée ;
- `ai/stub.py` : version factice de `analyze()` ;
- `ai/exercises/arm_abduction.py` : module du bras (variables, comptage, règles, étiquetage par le modèle) ;
- `ai/training/arm_abduction/` : entraînement, calibration, porte champion / challenger, évaluation finale ;
- en commun avec M2 : `ai/core/toolkit.py` (C8), `ai/core/real_videos.py`, `ai/training/gate.py` ;
- contrats C4 (`contracts/coach_contracts/analysis.py`), C5 du bras (`data/catalogs/arm_abduction.csv`), C8 (`keypoints.py`, `mlflow_conventions.py`, `toolkit.py`) ;
- vérité terrain `data/ground_truth/arm_abduction.csv` (ligne CODEOWNERS ajoutée par la décision 0011, acceptée en M1.17).

**Hors périmètre.** M2 possède `ai/core/pose.py`, `ai/exercises/squat.py`, `ai/overlay.py`, `ai/training/squat/`. Interface vue de M3 : `pose.extract(video_path)` renvoie `{"image", "world", "fps"}`, deux tableaux float32 de forme (images, 33, 4), NaN pour une image sans personne (C8). M3 a seulement ajouté, avec l'accord de M2, un paramètre `exercise` à `overlay.render()` pour dessiner le bras (journal du 2026-12-16).

**Erreurs du bras (C5)** : `LOW_ABDUCTION`, `ARM_FORWARD`, `BENT_ARM`, `ELEVATED_SHOULDER`, `HEAD_TO_SIDE`, identiques à l'exercice 1 de REHAB26 (M3.2). Messages provisoires : `validated_by_kine = false`.

# 2. Fichiers et composants

| Chemin | Rôle | Fonctions / classes clés |
|---|---|---|
| `ai/core/analyze.py` | Point d'entrée C4, contrôles, squelette factice, modèle MLflow, vidéo annotée, commande de mesure | `analyze`, `register`, `read_video_info`, `check_person`, `AnalysisFailed`, `fake_extract`, `pose_extractor`, `production_model`, `_load_production_model`, `_repetitions`, `_annotated_video`, `StageTimer` |
| `ai/stub.py` | Renvoie l'exemple officiel réussi de l'exercice | `analyze` |
| `ai/exercises/arm_abduction.py` | Module du bras | `REQUIRED_POINTS`, `body_frame`, `arm_features`, `repetition_features`, `count_repetitions`, `rule_errors`, `model_probabilities`, `model_threshold`, `classify`, `analyze_arm_abduction` (`@register`) |
| `ai/training/arm_abduction/model.py` | Candidats Random Forest / gradient boosting, essais MLflow, publication `challenger`, calibration | `make_model`, `cross_validated_types`, `choose_params`, `choose_threshold`, `log_run`, `calibration_check` |
| `ai/training/arm_abduction/promotion.py` | Porte champion / challenger (4 contrôles) | `run_gate`, `check_calibration`, `check_compatibility` |
| `ai/training/arm_abduction/final_evaluation.py` | Évaluation finale sur vidéos réelles | `evaluate_videos`, `summary` |
| `ai/training/arm_abduction/counting.py`, `dataset.py`, `real_videos.py`, `notebooks/` | Comptage et règles sur REHAB26, table d'entraînement, contrôle des vidéos réelles, notebooks M3.7, M3.8, M3.10 | `count_grid`, `rules_summary`, `feature_table` |
| `ai/core/toolkit.py` (M2 + M3) | Boîte à outils C8 | `load_rehab26`, `clean`, `normalize`, `joint_angle`, `participant_split` |
| `ai/training/gate.py` (M2 + M3) | Contrôles communs de la porte | `Check`, `check_metrics`, `check_people` |
| `contracts/coach_contracts/analysis.py` | Contrat C4 | `FailureCode`, `AnalysisFailure`, `Repetition`, `AnalysisResult`, `Analyzer` |

Détail exact : `promotion.py` du bras importe encore `Check`, `check_metrics`, `check_people`, `per_person_table` depuis `ai.training.squat.promotion`, pas depuis `ai/training/gate.py` ; M1 a dit que M3 peut repointer (journal M1, 2026-12-20). Repointage non fait dans le code lu.

# 3. Architecture et fonctionnement

## 3.1 `analyze()` de bout en bout (`ai/core/analyze.py:366-405`)

1. **Contrôle de la vidéo** (`read_video_info`, OpenCV) : fichier introuvable : `INTERNAL_ERROR` ; extension autre que `.mp4` / `.mov` ou aucune image lisible : `UNSUPPORTED_FORMAT` ; durée arrondie au dixième supérieure à 60 s : `VIDEO_TOO_LONG`. **Pas de contrôle de taille dans l'IA** : les 50 Mo (`MAX_VIDEO_MB`) sont contrôlés avant, par le frontend et l'API (`VIDEO_TOO_LARGE`), selon la page C4.
2. **Pose** : `pose_extractor()(video_path)` : `pose.extract` (MediaPipe, M2) ou, avec `AI_POSE=fake`, `fake_extract`. Format vérifié par `validate_keypoints`.
3. **Personne et visibilité** (`check_person`, sur les `REQUIRED_POINTS` de l'exercice, décision 0008) : absente sur plus de 50 % des images : `NO_PERSON_DETECTED` ; sur les images avec personne, moins de 50 % où tous les points utiles ont une visibilité de 0,5 au moins : `LOW_VISIBILITY` (le point le plus caché est nommé). Seuils « fixés a priori et jamais réglés sur nos vidéos de test ».
4. **Modèle** : `production_model` donne `(modèle, "arm-abduction-classifier@N")` ou `(None, None)`.
5. **Module d'exercice** : `_repetitions` appelle la fonction `@register` avec `model` ; si le modèle échoue sur cette vidéo, relance sans modèle (règles) et `model_version = None`.
6. **Vidéo annotée** : `overlay.render()` écrit `<nom>_annotee.mp4` à côté de la vidéo ; échec de rendu ou `AI_ANNOTATED_VIDEO=0` : `annotated_video` vide, analyse réussie.
7. **Résultat** : `AnalysisResult` en `done`. `AnalysisFailed` donne un résultat `failed` ; toute autre exception, `INTERNAL_ERROR` avec trace dans les journaux : jamais d'exception vers le backend.

## 3.2 Contrat C4 (`contracts/coach_contracts/analysis.py`)

- `FailureCode` : `NO_PERSON_DETECTED`, `LOW_VISIBILITY`, `VIDEO_TOO_LONG`, `UNSUPPORTED_FORMAT`, `INTERNAL_ERROR`. `AnalysisFailure` : `code`, `detail`.
- `Repetition` : `index` (≥ 1), `start_s` (≥ 0), `end_s` (> 0), `label: RepLabel`, `errors: list[str]`, `key_angle_deg: float | None` (0 à 180). Validateur : `end_s > start_s` ; `incorrect` exige au moins un code, `correct` n'en a aucun ; codes conformes à `CODE_PATTERN`.
- `AnalysisResult` : `schema_version: Literal["1.0"]`, `exercise`, `status` (`done` ou `failed`), `model_version: str | None`, `fps` (> 0), `duration_s` (≥ 0), `repetitions`, `correct`, `reps`, `annotated_video: str | None`, `failure: AnalysisFailure | None`. Validateur : `done` sans `failure`, `repetitions == len(reps)`, `correct` = nombre de `correct` ; `failed` avec `failure` et aucune répétition.
- `Analyzer` : protocole `__call__(video_path, exercise) -> AnalysisResult`, respecté par `analyze` et le stub.

Le contrat se vérifie lui-même : une répétition incohérente donne une erreur de validation, donc `INTERNAL_ERROR` (`test_module_output_outside_contract_c4_is_internal_error`).

## 3.3 Modèles MLflow `@production` et repli sur les règles

`production_model` (`analyze.py:259-278`) : sans `MLFLOW_TRACKING_URI`, `(None, None)`. Sinon `_load_production_model` (`@functools.cache`, donc un chargement par serveur et par exercice) lit la version de l'alias `production`, puis charge `models:/<nom>/<version>` (la version lue, même si l'alias bouge) ; `model_version` = `arm-abduction-classifier@<version>`. Réglages HTTP posés par défaut (`MLFLOW_HTTP_DEFAULTS`) : 1 nouvel essai, 60 s par requête ; l'environnement garde le dernier mot. Échec (serveur absent ou lent, modèle non publié ou illisible) : l'échec est noté, `(None, None)`, et pas de nouvel essai avant `RETRY_AFTER_S = 300` s. Une nouvelle publication n'est prise qu'au redémarrage du processus. Le module applique alors `RULES` (une règle par code, seuils réglés sur REHAB26 pour au plus 2 % de fausses alertes sur les répétitions correctes) ; le résultat reste `done`, `model_version` vide.

## 3.4 `AI_MODE=stub|local`

`analyze.py` ne lit **pas** `AI_MODE` : c'est le backend (`backend/app/config.py`, valeurs `stub` ou `local`, défaut `stub`). `backend/app/services/analysis.py:35-39` (`load_analyzer`) importe `ai.core.analyze` si `ai_mode == "local"`, sinon `ai.stub`. La VM est en `AI_MODE=local` depuis le 2026-12-20 (M1.19, `infra/README.md`). Si le bloc IA ne se charge pas, un analyseur de remplacement fait échouer chaque analyse sans arrêter l'API.

## 3.5 Squelette factice `AI_POSE=fake` (M3.5)

`fake_extract` fabrique un squelette C8 : personne debout de face qui lève le bras droit toutes les 3 s (`FAKE_REP_SECONDS`), angle bras / tronc de 10° à 160° ; seules la cadence et la durée viennent de la vidéo ; `fake_repetitions(duration_s)` donne le nombre attendu. Activation explicite, signalée par un avertissement. C4 : pour tests de bout en bout et démonstrations, jamais en ligne, ni pour l'entraînement ni pour régler des seuils.

## 3.6 Schéma

```
 vidéo (.mp4/.mov, <= 60 s ; 50 Mo déjà contrôlés par frontend + API)
   v
 read_video_info ---- échec --> failed: INTERNAL_ERROR | UNSUPPORTED_FORMAT | VIDEO_TOO_LONG
   v
 pose_extractor()  (pose.extract = MediaPipe ; AI_POSE=fake -> fake_extract) + validate_keypoints
   v
 check_person ------- échec --> failed: NO_PERSON_DETECTED | LOW_VISIBILITY
   v
 production_model ---- serveur/modèle KO ou MLFLOW_TRACKING_URI absent --> (None, None) = RÈGLES
   v
 analyze_arm_abduction: comptage (pics de l'angle bras/tronc), puis
      classify(model_probabilities, seuil du modèle)  ou  rule_errors
   v
 _annotated_video (overlay.render ; échec ou AI_ANNOTATED_VIDEO=0 -> None)
   v
 AnalysisResult(done)    [toute autre exception -> failed: INTERNAL_ERROR]
```

## 3.7 Dans le module du bras

Nettoyage (`toolkit.clean`), 7 variables par image dans un repère du corps (`body_frame`), résumé par répétition (35 valeurs) plus l'angle de vue signé = 36 entrées (`MODEL_FEATURES`), comptage, étiquette. De profil (angle de vue estimé au-delà de 60°), `ELEVATED_SHOULDER` et `HEAD_TO_SIDE` ne sont jamais annoncées.


![analyze() : contrôles, issues possibles et repli sur les règles](../images/analyze.png)
*analyze() : contrôles, issues possibles et repli sur les règles*

![Contrat C4 : AnalysisResult, Repetition, AnalysisFailure](../images/classes-c4.png)
*Contrat C4 : AnalysisResult, Repetition, AnalysisFailure*

![Pipeline d'analyse complet](../images/pipeline-ia.png)
*Pipeline d'analyse complet*

# 4. Technologies et justification des choix

Seuls les arguments écrits dans le dépôt sont donnés comme faits ; les autres sont signalés « argument de soutenance ».

**Pydantic et contrat C4.** Rôle : décrire et valider l'entrée / sortie, avec un exemple valide par format et des tests en CI. Pourquoi (décision 0002) : chaque bloc avance contre une interface stable avec un stub ; un changement non concerté fait échouer la CI plutôt que la démo. Alternatives écartées : document Word ou wiki (diverge du code), dépôt séparé des contrats (synchronisation inutile sur un mois).

**scikit-learn et un modèle par exercice.** Rôle : étiqueter chaque répétition avec 36 variables : `RandomForestClassifier` (300 arbres, `balanced_subsample`, graine fixée) en version 1 ; `HistGradientBoostingClassifier` en candidat (M3.15). Pourquoi un modèle par exercice (0004) : variables, erreurs et comptage diffèrent ; alternatives écartées : un modèle unique, ou des outils réécrits par chacun (résultats non comparables, d'où `toolkit.py`). Pourquoi des arbres plutôt qu'un réseau de neurones : pas de décision écrite (non confirmé dans le dépôt) ; argument de soutenance : peu de données (5 personnes, 1 668 lignes), variables résumées, valeurs manquantes gérées par les arbres (README du bras).

**Validation croisée imbriquée par participant (C8).** Rôle : juger sur une personne jamais vue. `participant_split` (`toolkit.py:148-160`, `GroupKFold`, au plus 5 plis, donc une personne de côté avec les 5 de REHAB26) ; dans chaque pli, les réglages sont choisis par une seconde validation sur les personnes d'entraînement seulement. Pourquoi : C8 impose « Évaluation toujours par participant ». Alternative écartée : découpage aléatoire (argument de soutenance : une personne des deux côtés gonfle les chiffres ; le squat montre 0,75 sur une personne déjà vue contre 0,43 sur une inconnue, journal M2.11).

**MLflow et DagsHub.** Rôle : un modèle enregistré par exercice, alias `production` lu par `analyze()`, alias `challenger` et `previous`, métriques et tags exigés (`f1_macro`, `recall_incorrect`, `rep_count_mae`, `owner`, `dataset`, `split`). Pourquoi : charger « la bonne version sans connaître les détails de l'entraînement » (`mlflow_conventions.py`) ; retour en arrière en déplaçant l'alias, qui remet aussi son seuil (0015). Serveur : Compose au Sprint 1, DagsHub ensuite (C8, décision 0010) ; dépôt public car le plan gratuit limitait le privé à 2 personnes (journal M1). Alternative écartée à MLflow, et raison du format skops : non confirmé dans le dépôt.

**MediaPipe Pose (M2).** Rôle : points 3D `world` (angles) et 2D `image` (épaule, dessin). API Tasks `PoseLandmarker`, modèle `pose_landmarker_full.task`, car `mp.solutions.pose` n'existe plus en 1.2.2 (C8 ; les fichiers de verrouillage déployés fixent la 1.2.3). Limite : le squelette varie légèrement selon la machine (journal M3.15). Alternative écartée : non confirmé dans le dépôt.

# 5. Explication du code

## 5.1 `analyze()`, l'enchaînement (`ai/core/analyze.py:377-391`)

```python
        info = read_video_info(video_path)
        fps, duration_s = info.fps, info.duration_s
        timer.lap("contrôle")
        points = pose_extractor()(video_path)  # pose.py, ou le squelette factice si AI_POSE=fake
        timer.lap("squelette")
        world, image = points["world"], points["image"]
        validate_keypoints(world, "world")
        validate_keypoints(image, "image")
        fps = float(points.get("fps") or fps)
        fn, required_points = exercise_module(exercise)
        check_person(world, required_points, fps, duration_s)
        timer.lap("vérifications")
        model, model_version = production_model(exercise)
        timer.lap("modèle")
        reps, model_version = _repetitions(fn, world, image, fps, model, model_version)  # tableaux bruts (0008)
```

Une chaîne de montage : à chaque poste la pièce passe, ou une `AnalysisFailed` arrête tout et devient un résultat « échec » propre. `StageTimer.lap` note la durée de chaque étape dans les journaux (c'est ainsi qu'on a vu que MediaPipe prend l'essentiel). Le module reçoit les tableaux bruts et les nettoie lui-même (0008).

## 5.2 `check_person` (`ai/core/analyze.py:169-179`)

```python
    detected = ~np.isnan(world).all(axis=(1, 2))
    missing = 1.0 - detected.mean() if len(world) else 1.0
    if missing > MAX_MISSING_RATIO:
        raise AnalysisFailed(FailureCode.NO_PERSON_DETECTED,
                             f"Aucune personne détectée sur {round(100 * missing)} % des images.",
                             fps=fps, duration_s=duration_s)

    visibility = world[detected][:, [INDEX[name] for name in required_points], 3]  # (images, points utiles)
    visible = np.nan_to_num(visibility, nan=0.0) >= MIN_VISIBILITY
    usable = visible.all(axis=1).mean()
    if usable < MIN_VISIBLE_RATIO:
```

Une image sans personne est faite de NaN (C8 : jamais 0). Si plus de la moitié manque : aucune personne. Sinon on ne regarde que les points utiles à l'exercice : une image est « utilisable » si tous ont une visibilité d'au moins 0,5 ; moins de la moitié d'images utilisables : corps mal visible.

## 5.3 `production_model` (`ai/core/analyze.py:265-278`)

```python
uri = os.environ.get(TRACKING_ENV, "").strip()
if not uri:
    return None, None
kind = Exercise(exercise)
failed_at = _failures.get((uri, kind))
if failed_at is not None and time.monotonic() - failed_at < RETRY_AFTER_S:
    return None, None  # échec récent : cette vidéo ne l'attend pas
try:
    return _load_production_model(uri, kind)
except Exception:  # serveur absent ou trop lent, modèle non publié ou illisible : les règles prennent le relais
    _failures[(uri, kind)] = time.monotonic()
    logger.warning(
        "Modèle %s@%s indisponible : règles pour %s, nouvel essai dans %.0f s au plus tôt",
        REGISTERED_MODEL[kind],
        PRODUCTION_ALIAS,
        kind.value,
        RETRY_AFTER_S,
        exc_info=True,
    )
    return None, None
```

Trois cas mènent aux règles : pas de serveur configuré, panne de moins de 5 minutes (on ne fait pas attendre les vidéos suivantes), ou exception au chargement. Dans tous les cas `(None, None)` : le résultat dit honnêtement qu'aucun modèle n'a servi (`model_version` vide).

## 5.4 Décision d'étiquette (`ai/exercises/arm_abduction.py:352-355` et `372-379`)

```python
    threshold = CONFIDENCE_THRESHOLD if threshold is None else threshold
    errors = probabilities.drop(columns=CORRECT)
    best, confidence = errors.idxmax(axis=1), errors.max(axis=1)
    return best.where((confidence > threshold) & (confidence > probabilities[CORRECT]), CORRECT)
```

```python
    bounds, inputs, view = repetition_summaries(world, image, fps)
    profile = abs(view) > PROFILE_VIEW_DEG
    summaries = inputs.to_dict("records")
    if model is not None and summaries:
        labels = classify(model_probabilities(model, inputs, profile), model_threshold(model))
        all_errors = [[] if label == CORRECT else [label] for label in labels]
    else:
        all_errors = [rule_errors(summary, profile=profile) for summary in summaries]
```

Le modèle donne une probabilité par classe. `classify` annonce l'erreur la plus probable seulement si elle dépasse le seuil et la probabilité de « correcte ». Le seuil voyage avec le modèle (`confidence_threshold_`, décision 0015) ; 0 sert de secours à la version 1. Le comptage est identique avec ou sans modèle.

## 5.5 Validation par participant (`toolkit.py:155-160`, `model.py:164-172`)

```python
    groups = np.asarray(groups)
    n_people = len(np.unique(groups))
    if n_people < 2:
        raise ValueError("au moins deux personnes sont nécessaires pour un découpage par participant")
    folds = GroupKFold(n_splits=min(n_splits, n_people))
    return list(folds.split(np.zeros(len(groups)), groups=groups))
```

```python
    grid = grid or PARAM_GRID
    predicted = pd.Series(pd.NA, index=table.index, dtype=object)
    chosen = []
    for train, test in participant_split(table["person"].to_numpy()):
        train_table, test_table = table.iloc[train], table.iloc[test]
        params = choose_params(train_table, grid) if len(grid) > 1 else dict(grid[0])
        predicted.iloc[test] = _fit_predict(train_table, test_table, params)
        chosen.append({"person": ", ".join(sorted(test_table["person"].unique())), **params})
    return predicted, pd.DataFrame(chosen)
```

`participant_split` empêche une personne d'être à la fois en apprentissage et en test. Pour chaque personne jugée : réglages choisis sur les autres seulement (`choose_params` refait une validation par participant sur `train_table`), modèle entraîné sur les autres, jugement sur elle. Test : `test_each_person_is_judged_by_a_model_trained_without_them`.

# 6. Scénarios concrets

**1. Vidéo valide du bras.** Un `.mp4` de moins de 60 s et 50 Mo ; backend en `AI_MODE=local`. Contrôle, MediaPipe (environ 45 ms par image, journal du 2026-11-27), `check_person` accepte, chargement du modèle `arm-abduction-classifier@1` depuis DagsHub à la première analyse (18 à 36 s), comptage, étiquettes. Exemple vérifié : la calibration p1 `pexels_5319084` donne `done`, 5 répétitions toutes `LOW_ABDUCTION`, `model_version` `arm-abduction-classifier@1` (journal M3.12 et M3.11). Au 2026-12-20, la production du bras est la version 1 (journal M1).

**2. Vidéo trop longue ou sans personne.** 75 s : `VIDEO_TOO_LONG` (« Vidéo de 75,0 s : 60 s au maximum. »), sans extraction de pose (`test_video_failure_comes_first`). Personne absente sur 60 % des images : `NO_PERSON_DETECTED` (« Aucune personne détectée sur 60 % des images. »), module non appelé ; à 40 %, vidéo acceptée. Poignet droit caché sur 70 % : `LOW_VISIBILITY` avec « right_wrist ». Consigne de cadrage (M3.7) : de biais, caméra du côté du bras qui bouge, tête, épaules et hanches visibles.

**3. DagsHub injoignable.** `_load_production_model` échoue (au pire environ 2 min la première fois : 60 s par requête, 1 nouvel essai, journal du 2026-12-01) ; `production_model` renvoie `(None, None)` ; le module applique `RULES` ; résultat `done`, `model_version` vide ; pas de nouvel essai avant 5 min, puis rechargement sans redémarrage (`test_a_failed_load_is_tried_again_later_but_not_for_every_video`). La CI et le déploiement contrôlent aussi que les modèles se chargent (`infra/ci/check_models.py`, plancher `f1_macro` 0,40, provisoire).

**4. Mode stub en local.** `AI_MODE=stub` (valeur de `.env.example`) : `load_analyzer` importe `ai.stub`, qui ne lit pas la vidéo et renvoie l'exemple `analysis_result_done_arm_abduction.json` (4 répétitions, 2 correctes), validé par `AnalysisResult.model_validate`. Même résultat quelle que soit la vidéo : c'est ce qui a permis au backend et au frontend de travailler avant le Sprint 3. Pour un échec : `analysis_result_failed.json` (journal M3.1).

**5. Vidéo annotée.** `_annotated_video` appelle `overlay.render(..., exercise=exercise)` et écrit `<nom>_annotee.mp4` à côté de la vidéo (H.264) ; `annotated_video` reçoit le nom sans dossier ; le backend le range (C4, M4.16). Bandeau « Bras i / n » et nom court de l'erreur. Ffmpeg absent ou disque plein : fichier partiel effacé, analyse `done` sans vidéo annotée. Rendu mesuré : 12 s en 720p, 25 s en 1080p pour 30 s de vidéo sur 2 cœurs. En ligne, `AI_ANNOTATED_VIDEO=0` sur la VM jusqu'à M4.16, case encore non cochée dans `docs/sprints/sprint-3.md` (`infra/README.md`).

# 7. Difficultés rencontrées et solutions

Source : `docs/journal/M3.md`.

1. **Interface des modules (M3.3 et M3.4, 2026-11-09).** Le squelette ne fixait que `fn(world, fps)`, alors que le squat utilise la hauteur des hanches dans l'image. Décision 0008 avec M2 : `fn(world, image, fps, model=None)`, `REQUIRED_POINTS`, contrôles communs faits par `analyze()`.
2. **50 Mo.** Sans code d'échec C4, M3.4 avait retiré la limite de la page C4 ; M1 l'a rétablie en amont de l'IA (M1.15, 2026-12-13).
4. **Durée (M3.6 puis 2026-11-27).** Premier essai réel : 93,6 s pour 16,5 s de vidéo ; mesure au calme : 46,6 s pour 30 s.
5. **Épaule en 3D contre dans l'image (M3.7, 2026-11-15).** En 3D, la hauteur de l'épaule ne sépare presque rien (AUC 0,65 au mieux) ; mesure dans l'image, divisée par la hauteur du tronc (AUC 0,76 toutes vues, 0,88 ou plus de biais). Cadrage conseillé pour M5 ; refus `LOW_VISIBILITY` quand le bras est caché.
6. **Comptage (M3.8).** Pics de l'angle bras / tronc : 0,014 répétition d'erreur par bloc contre 0,050 pour la machine à deux seuils du squat ; hauteur 0,40 plutôt que 0,50 pour garder une marge sous l'abduction insuffisante la plus basse.
7. **Vidéos réelles (M3.9, 2026-11-16).** Pas de vidéos de l'équipe : décision 0011 (Pexels, jamais pour l'entraînement, une personne en calibration, les autres en test). Une vidéo écartée (caméra à −18°). Alerte SonarQube sur une expression régulière lente corrigée avec `urllib`.
8. **Variables relatives écartées (M3.10, 2026-11-18).** F1 0,61 contre 0,44 : gonflé car chaque bloc REHAB26 mélange les six cas, alors qu'une vidéo de patient peut n'en contenir qu'un. **Objectif F1 > 0,80 non atteint** : erreurs qui se recoupent, 5 personnes, F1 de 0,26 à 0,61 selon la personne. Ajout de `shoulder_tilt` et `head_offset` pour séparer épaule et tête (F1 de 0,40 à 0,44).
9. **Erreurs de côté de profil (M3.12).** 20 erreurs annoncées dont 6 justes ; les retirer change 20 étiquettes sur 1 668 (F1 0,448 vers 0,445).
10. **`python -m ai.core.analyze` (2026-11-27).** Registre resté dans `__main__` : on passe par le module importé normalement (`analyze.py:426-431`).
11. **DagsHub lent (M3.11, 2026-12-01).** À 10 s par requête, repli sur les règles ; chargé en 17,5 s avec 120 s. Délai porté à 60 s, un nouvel essai, retentative après 5 min (`RETRY_AFTER_S`) au lieu de rester aux règles jusqu'au redémarrage.
12. **Règle de décision (M3.14, 2026-12-16 et 17).** Pour le bras, un seuil sur P(`CORRECT`) ne bat jamais la règle actuelle (F1 0,40 contre 0,44) ; pour le squat si : une règle par exercice (0015, ex-0014 prise par la décision SSH), seuil rangé avec le modèle.
13. **MediaPipe selon la machine (M3.15, 2026-12-17).** Chez M1, la version 1 annonce 1 `ELEVATED_SHOULDER` sur 5 répétitions de p1 dans l'image du backend, aucune ailleurs : essais et porte lancés dans l'image du backend. Jeton DagsHub lu dans le presse-papiers, jamais tapé en commande.
14. **Python 3.12 (README du bras).** F1 moyen 0,434 (M1 : 0,432) contre 0,442 avec les versions de la CI (Python 3.11, scikit-learn 1.9.1), qui servent de référence.

# 8. Tests, validation et résultats

## 8.1 Tests

Commande lancée (sans rien installer ni modifier) : `PYTHONPATH=contracts:. python -m pytest ai/tests --collect-only -q -p no:cacheprovider` : **251 tests collectés** dans `ai/tests/`, 20 tests de contrat. OpenCV est absent ici : `test_analyze_annotated.py` (12 fonctions de test), `test_analyze_cli.py` (6), `test_analyze_video.py` (9) et `test_overlay.py` (8) n'apparaissent pas dans la collecte. Tests liés à M3 collectés (par fichier, `ai/tests/`) : `test_arm_*` (counting 20, features 19, model 22, module_model 9, promotion 7, final_evaluation 6, abduction 3), `test_analyze_pipeline` 12, `test_analyze_models` 8, `test_analyze_end_to_end` 5, `test_fake_pose` 14, `test_stub` 4, `test_real_videos` 26. Je n'ai pas exécuté la suite. Journal M3.15 (PC de M3) : 279 tests IA réussis, 2 ignorés, 20 tests de contrat, Ruff au vert.

Qualité des tests par sabotage volontaire du code : 18 sur 18 détectés (M3.15), 16 sur 16 (M3.13), 47 sur 47 (M3.9), 17 sur 17 (M3.10), 14 sur 15 (M3.8, le quinzième retire un garde-fou sans effet mesurable).

## 8.2 Modèle du bras sur REHAB26, personne non vue (README du bras, M3.10)

| Mesure | Règles | Random Forest `@1` |
|---|---|---|
| F1 moyen des 5 erreurs | 0,31 | **0,44** (0,442) |
| F1 moyen, cadrage conseillé | 0,41 | 0,55 (0,545) |
| Incorrectes repérées / correctes signalées à tort | 43 % / 15 % | 71 % / 31 % (seuil 0) |
| Erreur de comptage | 0,014 | 0,014 |

Objectif F1 > 0,80 non atteint. Données : 556 répétitions, 3 caméras, 1 668 lignes, 5 personnes. Comptage : 140 blocs analysables sur 165, tous à ± 1 (journal M3.8).

## 8.3 Seuil réglé sur la calibration (2026-11-30)

REHAB26, seuil de confiance : 0 donne F1 0,442, 71 % repérées, 31 % à tort ; 0,30 : 0,442, 67 %, 27 % ; 0,45 : 0,406, 46 %, 14 % ; 0,60 : 0,280, 25 %, 9 %. Calibration p1 (2 vidéos, une seule personne) : 12 répétitions comptées sur 12, toutes `LOW_ABDUCTION` ; angle maximal 102,2 à 113,1°, soit 2,0 à 13,0° sous la règle de 115,149° ; P(`LOW_ABDUCTION`) 0,33 à 0,52, P(`CORRECT`) 0,07 à 0,13. Décision : seuil 0 (à 0,35, une vraie erreur de p1 ne serait plus annoncée), règle inchangée. Limite écrite : 31 % de fausses alertes.

## 8.4 Évaluation finale unique (2026-12-01)

`final_evaluation.py` passe chaque vidéo par `analyze()` comme dans l'application, lancé **une seule fois** après le gel des seuils (#79) ; rien réglé sur la vidéo de test.

| Vidéos | Comptées | Incorrectes | Type attendu | Durée |
|---|---|---|---|---|
| Test p2 (1 vidéo, 9,9 s) | 3 / 3 | 3 / 3 | 2 / 3 (3e : `ELEVATED_SHOULDER`) | 49,9 s dont 36,4 s de chargement |
| Calibration p1 (2 vidéos) | 12 / 12 | 12 / 12 | 12 / 12 | 38,0 s et 23,5 s |

Illustration, pas une mesure : une vidéo, trois répétitions, aucune répétition correcte, vidéos en ligne.

## 8.5 Temps d'analyse (journal du 2026-11-27)

Vidéos de 30 s à 30 images/s fabriquées à partir de p1, PC de M3, modèle du registre local :

| Vidéo | Processeur | Squelette | Modèle (1re analyse) | Module | Total |
|---|---|---|---|---|---|
| 720p | 2 cœurs | 36,8 s | 6,4 s | 0,2 s | 46,6 s |
| 1080p | tous les cœurs | 40,2 s | 6,7 s | 0,2 s | 50,4 s |
| 1080p | 2 cœurs | 41,9 s | 6,4 s | 0,2 s | 51,8 s |

Objectif : moins de 2 min sur CPU (cahier des charges § 3.2, cité par le journal). Avec vidéo annotée en 720p : environ 59 s. Chargement du modèle depuis DagsHub : 18 à 36 s, une fois par processus. Temps sur la VM Azure : non confirmé dans le dépôt.

## 8.6 Gradient boosting et porte (M3.15, 2026-12-17)

REHAB26 : F1 moyen 0,487 (Random Forest 0,442), fausses alertes 29,9 % (30,6 %), erreurs repérées 67,5 % (71,0 %). Publié en `arm-abduction-classifier@2`, alias `challenger` (seuil 0,40, 6,4 Mo). Porte à blanc : 4 contrôles passés (F1 +0,045, fausses alertes −0,007, aucune personne en recul de plus de 0,05, calibration p1 sans erreur manquée, 12 codes justes sur 12). Règles de la porte (`ai/training/gate.py`) : F1 au moins +0,02, fausses alertes au plus +0,02, au plus 1 personne en recul de plus de 0,05, 100 Mo. **Vraie porte non passée** : le journal M1 du 2026-12-20 indique `arm-abduction-classifier@1` en production et la version 2 en `challenger`, M1 proposant de ne rien changer avant la soutenance. État après le 20 décembre : non confirmé dans le dépôt.

# 9. Limites et perspectives

**Limites.** F1 de 0,44 pour un objectif de 0,80 ; 31 % de fausses alertes ; 5 personnes dans REHAB26 ; vidéos réelles minimales (3 vidéos, 2 personnes, 15 répétitions, toutes `LOW_ABDUCTION`, aucune correcte, pas des patients) ; une seule vidéo de test ; cadrage imposé (de face ou de biais du côté du bras droit) et bras droit seulement ; squelette MediaPipe légèrement différent selon la machine ; messages non validés par un kiné ; temps mesuré sur un PC et pas sur la VM ; 18 à 36 s de chargement à la première analyse ; porte du bras encore branchée sur les imports du squat.

**Perspectives (journaux).** Plus de personnes (vidéos de l'équipe) ; répétitions correctes et autres erreurs dans le jeu de test ; réduire le temps seulement si la VM est nettement plus lente ; appeler `production_model()` au démarrage du backend ; promouvoir la version 2 si l'équipe fixe une fenêtre ; seuil 0,30 si les fausses alertes gênent ; repointer la porte vers `gate.py`.

# 10. Questions probables du jury et réponses

**Q1. Pourquoi un contrat C4 figé dès le deuxième jour ?** Pour que personne n'attende personne : backend et frontend travaillent contre le même format avec un stub, et les exemples servent de données de test (décision 0002). Un changement non concerté fait échouer la CI plutôt que la démo. Il a évolué par pull request (M1.15, M3.13) sans changer le schéma.

**Q2. Pourquoi des règles en repli plutôt qu'une erreur ?** Un patient doit obtenir un résultat même si DagsHub est lent ou en panne. Les règles donnent un résultat cohérent, avec le même comptage, et le résultat dit la vérité : `model_version` est vide. Le chargement est retenté 5 minutes plus tard sans redémarrage. Le compromis : des règles moins bonnes (F1 moyen 0,31 contre 0,44).

**Q3. Pourquoi écarter des variables qui améliorent le F1 ?** Les variables relatives aux autres répétitions de la vidéo donnaient 0,61. Mais dans REHAB26 chaque bloc contient les six cas, alors qu'une vidéo de patient peut n'en contenir qu'un : ma calibration p1 est faite de 12 répétitions toutes `LOW_ABDUCTION`. La médiane du bloc serait alors elle-même une erreur. Le gain venait de la façon dont REHAB26 a été tourné ; j'ai gardé un F1 plus bas mais honnête.

**Q4. Pourquoi une validation par participant, et pourquoi imbriquée ?** Le modèle servira sur des personnes jamais vues ; une même personne des deux côtés gonflerait les chiffres. `participant_split` (`GroupKFold`) l'interdit. Imbriquée : les réglages (taille des feuilles, part des variables) sont aussi choisis sans la personne jugée, sinon on règle sur le test. C8 l'exige.

**Q5. Votre F1 est 0,44 pour un objectif de 0,80 : que répondez-vous ?** Que l'objectif n'est pas atteint, et c'est dit dans le rapport. Causes documentées : erreurs qui se recoupent, style qui change d'une personne à l'autre (F1 de 0,26 à 0,61) et seulement 5 personnes. Le modèle bat quand même les règles (0,31) et repère 71 % des répétitions incorrectes. Piste : plus de personnes.

**Q6. Combien de temps dure une analyse ?** Mesuré le 27 novembre sur un PC, vidéo de 30 s en 720p, 2 cœurs : 46,6 s, dont 36,8 s de MediaPipe ; environ 59 s avec la vidéo annotée, sous les 2 minutes demandées. Le premier chargement du modèle ajoute 18 à 36 s, une fois par processus. Pas de mesure sur la VM Azure dans le dépôt.

**Q7. Pourquoi pas de LLM ?** Le périmètre du projet est fixé : deux exercices, vidéos uploadées, pas de LLM (`docs/CONTEXT.md`). L'IA ne renvoie que des codes ; les messages viennent du catalogue C5, que le backend applique et qu'un kiné peut relire (`validated_by_kine`). C'est contrôlable et prévisible.

**Q8. Pourquoi un modèle par exercice ?** Variables, erreurs et comptage sont très différents (décision 0004). Un modèle unique aurait des classes sans rapport et obligerait M2 et M3 à se coordonner à chaque entraînement. Le commun (chargement, nettoyage, angles, découpage par participant, conventions MLflow) est écrit une fois dans `toolkit.py`, donc les deux modèles sont comparables.

**Q9. Comment évitez-vous de régler sur vos vidéos de test ?** p1 sert à la calibration, p2 au test ; les résultats des vidéos de test ne s'affichent pas avant l'évaluation finale (décision 0011), et REHAB26 reste le seul jeu d'entraînement. L'évaluation finale a été lancée une fois, après le gel des seuils. Je la présente comme une illustration.

**Q10. Pourquoi le seuil 0, et deux règles de décision ?** Sur REHAB26, le seuil 0 donne le meilleur F1 (0,442) et le meilleur rappel (71 %), priorité de la fiche de rôle ; à 0,35, une vraie erreur de p1 ne serait plus annoncée. Pour le bras, un seuil sur P(`CORRECT`) ne bat jamais la règle actuelle (F1 0,40 contre 0,44) ; pour le squat, M2 trouve l'inverse. D'où une règle par exercice (0015), avec l'inconvénient assumé de deux règles à expliquer.

**Q11. Que se passe-t-il si DagsHub est injoignable ?** Le chargement échoue, `production_model` renvoie `(None, None)` et le module applique ses règles : résultat valide, `model_version` vide. Au pire environ 2 min la première fois (60 s par requête, un nouvel essai) ; ensuite 5 minutes sans nouvel essai pour ne pas faire attendre chaque vidéo, puis rechargement automatique si le serveur est revenu.

**Q12. Pourquoi mesurer l'épaule dans l'image alors que vous avez de la 3D ?** En 3D, la hauteur de l'épaule ne sépare presque rien (AUC 0,65 au mieux). Dans l'image, l'écart oreille / épaule divisé par la hauteur du tronc donne 0,76, et 0,88 ou plus de biais (notebook M3.7). Les angles restent en 3D : ils ne dépendent ni de la taille ni de la distance à la caméra.

**Q13. Pourquoi un squelette factice ?** Pour faire tourner `analyze()` de bout en bout avant que `pose.py` soit livré, et pour tester sans MediaPipe. L'activation est explicite (`AI_POSE=fake`) : une vraie vidéo ne doit jamais recevoir un résultat inventé sans que personne le voie. Jamais en ligne, ni pour l'entraînement ou les seuils.

**Q14. Pourquoi `analyze()` ne lève-t-il jamais d'exception ?** Règle du contrat C4 : un échec prévisible devient un résultat `failed` avec un code, et toute erreur inattendue devient `INTERNAL_ERROR` avec la trace dans les journaux. Le backend n'a qu'un format à traiter. Même un rendu de vidéo annotée qui échoue ne fait pas échouer l'analyse.

**Q15. Vos vidéos réelles viennent du web : que valent-elles ?** Elles servent à vérifier la chaîne complète (vidéo, MediaPipe, module) sur des inconnus, ce que REHAB26 (squelettes déjà extraits) ne permet pas. Elles ne mesurent pas une précision : 3 vidéos, 2 personnes, 15 répétitions, toutes `LOW_ABDUCTION`, aucune correcte (décision 0011). Les vidéos de l'équipe pourront s'y ajouter.

**Q16. Le gradient boosting est meilleur : pourquoi pas en production ?** Il existe une porte champion / challenger : F1 au moins +0,02, fausses alertes au plus +0,02, au plus une personne en net recul, calibration sans plus d'erreurs manquées, compatibilité. À blanc, la version 2 passe (F1 +0,045). Mais M1 a proposé de ne rien changer avant la soutenance ; au 20 décembre, la production reste la version 1. Avec 5 personnes, un écart de quelques centièmes est fragile.

**Q17. Comment comptez-vous les répétitions ?** Un pic de l'angle bras / tronc par répétition (`find_peaks`), sur un niveau ramené à l'amplitude de la vidéo (centiles 5 et 95), valable aussi pour un patient qui lève peu le bras. Un pic compte s'il monte à 40 % et redescend d'au moins 35 % ; deux pics sans vraie redescente font une répétition. Erreur : 0,014 par bloc sur REHAB26, écart 0 sur les 3 vidéos réelles.

**Q18. Quelle est la part de l'assistant IA ?** Le journal la dit entrée par entrée : « Claude (Cowork) — code, tests, sabotages... à relire avant fusion », avec les essais lancés sur le PC de M3. Je dois donc expliquer chaque choix, ce que cette fiche prépare. Les décisions de conception sont écrites dans les fiches 0008, 0011 et 0015. La répartition exacte n'est pas mesurable dans le dépôt (non confirmé) : à formuler honnêtement d'après la contribution réelle de M3.

# 11. Questions pièges et erreurs à éviter

1. **« L'IA contrôle aussi la taille (50 Mo) ? »** Non. `read_video_info` contrôle existence, extension, lisibilité et durée (60 s). Les 50 Mo sont contrôlés avant l'IA, par le frontend et l'API (`VIDEO_TOO_LARGE`), comme l'écrit C4.
2. **« `analyze()` lit `AI_MODE` ? »** Non : c'est le backend (`config.py`, `load_analyzer`) qui choisit `ai.stub` ou `ai.core.analyze`. `analyze()` lit `AI_POSE`, `MLFLOW_TRACKING_URI`, `AI_ANNOTATED_VIDEO` et les réglages HTTP de MLflow.
3. **« 12 sur 12, c'est votre précision ? »** Non : c'est la calibration p1, où les seuils ont été réglés, sans aucune répétition correcte. La généralisation, c'est REHAB26 (F1 0,44, personne non vue) et la vidéo de test p2 (3 sur 3 comptées, type attendu 2 sur 3), à présenter comme une illustration.
4. **« Le modèle en production est à 0,487 ? »** Non. Au 2026-12-20, la production est `arm-abduction-classifier@1` (Random Forest, seuil 0, F1 0,442) ; la version 2 (0,487 sur REHAB26) est en `challenger`.
5. **« 46,6 s, c'est le temps en ligne ? »** Non : PC de M3, 30 s de vidéo en 720p, 2 cœurs, sans vidéo annotée ni premier chargement du modèle. Sur la VM : non mesuré dans le dépôt. L'évaluation finale (49,9 s pour 9,9 s de vidéo) inclut 36,4 s de chargement.
6. **« Les 31 % de fausses alertes sont un détail ? »** Non, c'est la limite principale, déclarée par M3. Piste : seuil 0,30 (27 %). Ne pas minimiser.
7. **« M3 peut modifier C4 à sa guise ? »** Non : toute modification passe par une pull request validée par les consommateurs (CODEOWNERS de `analysis.py` : M3, M2, M4, M5). Les pages C4 précisées par M3 (M3.3 à M3.13) n'ont pas changé le schéma.
8. **« Vous avez réglé les seuils d'`analyze()` sur vos vidéos ? »** Non : 50 % et 0,5 sont « fixés a priori » (0008). Les seuils du modèle et des règles ont été réglés sur REHAB26 et la calibration p1, jamais sur la vidéo de test p2.

# 12. Discours oral (≈ 2 minutes, ≈ 300 mots)

Bonjour. Je suis M3 et je présente le module d'analyse de notre coach de kinésithérapie, ainsi que l'IA de l'exercice du bras.

Mon module est le point d'entrée unique de l'IA : une fonction, `analyze`, qui prend la vidéo et l'exercice et renvoie toujours un résultat conforme au contrat C4, jamais une exception. Ce contrat est un modèle Pydantic figé dès le début : toute l'équipe a pu avancer en parallèle avec un stub.

Le fonctionnement est une chaîne. Je contrôle d'abord la vidéo : MP4 ou MOV, lisible, soixante secondes au plus. M2 extrait ensuite le squelette avec MediaPipe. Je vérifie qu'une personne est présente et visible. Puis le module du bras compte les répétitions et les étiquette, soit avec le modèle publié sur DagsHub sous l'alias production, soit, si le serveur est injoignable, avec des règles ; le résultat indique alors qu'il n'y a pas de version de modèle.

Mon modèle est un Random Forest entraîné sur REHAB26 et évalué par participant, donc sur des personnes jamais vues, avec des réglages eux aussi choisis sans la personne jugée. Il atteint un F1 moyen de 0,44 contre 0,31 pour les règles, et repère 71 % des répétitions incorrectes, mais il signale à tort 31 % des correctes. L'objectif de 0,80 n'est pas atteint, et je le dis clairement. J'ai même écarté des variables qui montaient le F1 à 0,61, parce qu'elles reposaient sur la façon dont REHAB26 a été tourné.

Sur des vidéos réelles, le comptage est juste : 12 sur 12 en calibration et 3 sur 3 sur la personne de test, évaluée une seule fois, ce qui reste une illustration. Une analyse de trente secondes prend environ 47 secondes sur mon poste, sous les deux minutes demandées.

Les limites : cinq personnes, trois vidéos réelles, un cadrage imposé. La suite : plus de personnes, et une version 2 en attente devant la porte champion challenger. Merci, je réponds à vos questions.

# 13. Checklist de maîtrise

- [ ] Je cite mes fichiers et ceux partagés avec M2 (`toolkit.py`, `real_videos.py`, `gate.py`).
- [ ] Je récite les 7 étapes de `analyze()` dans l'ordre.
- [ ] Je sais ce que contrôle `read_video_info` (extension, lisibilité, 60 s) et que la taille n'y est pas.
- [ ] Je connais les seuils de `check_person` : 50 % d'absence, visibilité 0,5, 50 % d'images utilisables.
- [ ] Je cite les champs de `AnalysisResult` et les règles de son validateur.
- [ ] Je cite les 5 codes d'échec C4 et les 5 codes d'erreur du bras.
- [ ] J'explique `production_model` : cache, alias, version lue, 60 s, 1 essai, 5 min.
- [ ] Je sais que `AI_MODE` est lu par le backend, pas par `analyze()`.
- [ ] J'explique le stub et `AI_POSE=fake`, et pourquoi ce dernier est explicite.
- [ ] J'explique `classify` et le seuil rangé avec le modèle.
- [ ] J'explique la validation imbriquée par participant avec `participant_split`.
- [ ] Je sais pourquoi les variables relatives (F1 0,61) ont été écartées.
- [ ] Je sais pourquoi l'épaule est mesurée dans l'image (AUC 0,65 en 3D).
- [ ] Je connais : F1 0,44 (règles 0,31), 71 % / 31 %, comptage 0,014, calibration 12/12, test 3/3 et 2/3.
- [ ] Je connais le temps : 46,6 s (30 s, 720p, 2 cœurs), environ 59 s avec annotation, 18 à 36 s de chargement.
- [ ] Je distingue calibration (p1) et test (p2), et « évaluation finale unique ».
- [ ] Je sais que la production est la version 1 et que la version 2 est en `challenger`.
- [ ] Je cite les limites : 0,80 non atteint, 31 % de fausses alertes, 3 vidéos réelles, cadrage imposé.
- [ ] Je sais dire ce qui est « non confirmé » (temps sur la VM, état de la version 2, raison de skops).

# 14. Faits chiffrés vérifiés

| Fait | Valeur | Source |
|---|---|---|
| Durée maximale / extensions / cadence par défaut | 60 s, `.mp4` `.mov`, 30 images/s | `conventions.py` (`MAX_VIDEO_SECONDS`, `ACCEPTED_VIDEO_EXTENSIONS`, `FPS`) |
| Taille maximale | 50 Mo, contrôlée par frontend et API | `conventions.py`, `docs/contrats/C4-analyse-ia.md` |
| Seuils de `check_person` | 50 % d'absence, visibilité 0,5, 50 % d'images utilisables | `analyze.py:54-56`, décision 0008 |
| Jeu d'entraînement | 556 répétitions × 3 caméras = 1 668 lignes, 5 personnes | journal M3.7, M3.12, README du bras |
| Entrées du modèle | 7 variables par image, 35 par répétition, 36 avec l'angle de vue | `arm_abduction.py` |
| F1 moyen Random Forest `@1` / règles | 0,442 / 0,31 ; cadrage conseillé 0,545 / 0,41 | README du bras |
| Incorrectes repérées / correctes à tort (seuil 0) | 71 % / 31 % (règles 43 % / 15 %) | README du bras |
| Objectif F1 | > 0,80, non atteint ; F1 de 0,26 à 0,61 selon la personne | README du bras |
| Erreur de comptage REHAB26 | 0,014 par bloc ; 140 blocs sur 165 à ± 1 | journal M3.8 |
| Règle `LOW_ABDUCTION` | sommet de l'angle bras / tronc sous 115,149° | `arm_abduction.py` (`RULES`) |
| Calibration p1 | 12 / 12 comptées et `LOW_ABDUCTION` ; angle 102,2 à 113,1° | journal du 2026-11-30 |
| Test p2 (2026-12-01) | 3 / 3 comptées, 3 / 3 incorrectes, 2 / 3 bon type ; 49,9 s dont 36,4 s de chargement | journal du 2026-12-01 |
| Vidéos réelles | 3 vidéos, 2 personnes, 15 répétitions, 1 écartée (−18°) | décision 0011, `data/ground_truth/arm_abduction.csv` |
| Temps (30 s, 720p, 2 cœurs) | 46,6 s ; environ 59 s avec annotation ; rendu 12 s (720p), 25 s (1080p) | journal du 2026-11-27 et du 2026-12-16 |
| Réglages MLflow par défaut | 60 s, 1 nouvel essai, retentative après 300 s | `analyze.py:68-71` |
| Gradient boosting `@2` (`challenger`) | F1 0,487, fausses alertes 29,9 %, repérées 67,5 %, seuil 0,40, 6,4 Mo | journal M3.15 |
| Règles de la porte | F1 +0,02, fausses alertes +0,02, 1 personne en recul de plus de 0,05, 100 Mo | `ai/training/gate.py` |
| Production du bras au 2026-12-20 | `arm-abduction-classifier@1` | journal M1 |
| Plancher CI de `f1_macro` | 0,40, provisoire | `infra/ci/check_models.py` |
| Tests | 251 collectés dans `ai/tests` (4 fichiers non collectés sans OpenCV), 20 de contrat ; 279 réussis au journal M3.15 | `pytest --collect-only` lancé pour cette fiche ; journal |
| Sabotages détectés | 18/18 (M3.15), 16/16 (M3.13), 47/47 (M3.9), 17/17 (M3.10) | journal M3 |

**Non confirmé dans le dépôt :** temps d'analyse sur la VM Azure ; état de la version 2 après le 2026-12-20 ; raisons écrites du choix de scikit-learn contre un réseau de neurones, de skops et de MediaPipe ; alternative écartée à MLflow ; répartition du travail entre M3 et l'assistant IA ; repointage de `promotion.py` du bras vers `gate.py`.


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
