# Réalisation et mise en œuvre {#chap-realisation}

## Introduction {#sec-real-introduction}

Les chapitres précédents ont posé le problème, rassemblé les notions scientifiques nécessaires et décrit l'architecture visée. Ce chapitre rend compte de ce qui a effectivement été construit : il suit le trajet d'une vidéo, depuis l'extraction des points du corps jusqu'à l'affichage du résultat dans le navigateur, puis il décrit l'infrastructure qui permet de faire tourner l'ensemble en ligne. Il s'appuie sur le code du dépôt, sur les journaux de bord des membres et sur les captures d'écran conservées dans le dépôt, et ne présente comme réalisé que ce qui s'y trouve.

Le chapitre suit le sens du flux de données plutôt que les blocs du dépôt. Après l'organisation du projet (@sec-real-organisation), le module d'IA est détaillé de l'extraction des points à la classification des erreurs (sections @#sec-real-pose à @#sec-real-classification), puis dans la fonction `analyze()` qui assemble ces étapes (@sec-real-analyze) et dans l'entraînement et la promotion des modèles (@sec-real-entrainement). Viennent ensuite le backend et l'authentification (sections @#sec-real-backend, @#sec-real-auth), le frontend (sections @#sec-real-frontend, @#sec-real-interfaces), puis le déploiement, l'intégration continue et la surveillance (sections @#sec-real-deploiement à @#sec-real-surveillance). Les notions de conception ne sont pas répétées : elles figurent au chapitre 3, notamment (@fig-architecture et @fig-pipeline-ia).

Deux précisions de lecture s'imposent. D'une part, Coach-Kine est un démonstrateur pédagogique : aucune partie du système n'a été validée comme dispositif médical, et les messages de correction affichés n'ont pas été relus par un kinésithérapeute. D'autre part, le chapitre distingue systématiquement ce qui est réalisé, ce qui est réalisé mais non mesuré, et ce qui reste à faire ; les résultats chiffrés des modèles sont rappelés ici pour justifier les choix, mais leur discussion complète relève du chapitre 7, et les limites générales du chapitre 8.

## Organisation du projet {#sec-real-organisation}

Le dépôt Git du projet est unique et découpé en dossiers qui correspondent aux blocs de l'architecture. Le dossier `contracts/` contient les formats d'échange partagés, écrits sous forme de modèles Pydantic dans le paquet `coach_contracts` ; `ai/` regroupe le module d'IA (`ai/core` pour l'extraction de pose, la boîte à outils et la fonction d'analyse, `ai/exercises` pour un module par exercice, `ai/training` pour l'entraînement et la promotion, et `ai/stub.py`, un analyseur factice) ; `backend/app/` contient l'API FastAPI et `frontend/src/` l'application Next.js ; `infra/` rassemble le déploiement, la surveillance et les scripts de la chaîne d'intégration continue ; `data/` les catalogues de messages d'erreur et les vérités de terrain des vidéos de test ; `docs/` la documentation, dont huit contrats, seize fiches de décision et un journal par membre. Le dossier `n8n/` correspond à une automatisation mise en réserve (décision 0007) qui n'intervient pas dans le fonctionnement actuel.

Cette organisation repose sur une règle simple, énoncée dans le fichier `AGENTS.md` à l'intention de tout assistant d'écriture de code : chaque membre ne modifie que ses propres dossiers, et tout changement dans `contracts/` ou dans `data/catalogs/` constitue un changement de contrat qui passe par une demande de fusion (*pull request*) relue par les consommateurs du contrat. Les dossiers se répartissent ainsi : Aymane (M1) pour `infra/`, `.github/` et l'intégration du dépôt, Adil (M2) pour l'extraction de pose et le squat, Achraf (M3) pour la fonction `analyze()` et l'abduction du bras, Younes (M4) pour le backend et Othmanno (M5) pour le frontend. Ilias (M6) reprend la qualité, les tests de charge et la surveillance, composants construits avant son arrivée (voir le chapitre 6). Le fichier `.github/CODEOWNERS` formalise cette répartition fichier par fichier ; il faut toutefois noter que le dépôt est privé et hébergé sur un compte gratuit, de sorte que GitHub n'applique pas ce fichier : les relectures demandées reposent sur la discipline de l'auteur de la pull request et non sur un blocage automatique. Le chapitre 6 revient sur cette limite.

Les huit contrats C1 à C8 (dont C6, resté en réserve et non figé) jouent le rôle d'interfaces entre les membres. Ils fixent les conventions générales (limites de taille et de durée des vidéos, rôles, statuts), l'API, la base de données, le résultat d'analyse, les codes d'erreur et leur catalogue, le webhook de l'automatisation (resté en réserve), les données de démonstration et la boîte à outils de l'IA. Sept d'entre eux, figés au deuxième jour du projet, ont permis de travailler en parallèle : tant qu'un composant n'était pas livré, ses consommateurs utilisaient un substitut conforme au contrat, comme `ai/stub.py`, qui renvoie l'exemple officiel d'analyse sans lire la vidéo, ou le mode démonstration du frontend (@sec-real-frontend). Un résultat affiché par l'interface ne prouve donc pas à lui seul qu'une vidéo a été analysée, point utile pour lire les captures d'écran.

Deux automatismes protègent cette organisation : les types TypeScript sont générés à partir des schémas des contrats (`npm run gen:types`) et l'intégration continue échoue si le fichier généré diffère de celui du dépôt ; le style est vérifié par Ruff pour Python et par le compilateur TypeScript pour le frontend, ce qui garantit une base homogène malgré six contributeurs.

## Extraction des points clés {#sec-real-pose}

L'extraction des points du corps est confiée à MediaPipe Pose [@Lugaresi2019], dont le modèle BlazePose détecte 33 points pour une personne en temps réel sur un appareil léger [@Bazarevsky2020]. Le fichier `ai/core/pose.py` lit la vidéo image par image avec OpenCV [@Bradski2000], convertit chaque image en RGB puis la soumet à un `PoseLandmarker` configuré en mode vidéo pour une seule personne. Le modèle utilisé est la variante « full », d'environ 9 Mo, dont l'emplacement est donné par la variable d'environnement `AI_POSE_MODEL` ou, à défaut, par le dossier des jeux de données ; les versions 1.2.x de MediaPipe ne proposent que la nouvelle interface Tasks, l'ancienne interface `mp.solutions.pose` n'existant plus. Le choix du mode vidéo, par opposition au mode image fixe, permet à MediaPipe de s'appuyer sur la continuité temporelle entre images, ce qui stabilise le suivi, mais il impose des horodatages strictement croissants.

L'extrait suivant montre la boucle de lecture : l'horodatage est calculé à partir du rang de l'image et du nombre d'images par seconde, et non lu dans la vidéo, ce qui garantit une croissance stricte sans dépendre des horodatages du conteneur.

Extrait : boucle d'extraction des points dans `ai/core/pose.py` {#lst-pose-extract}

```python
options = PoseLandmarkerOptions(
    base_options=BaseOptions(model_asset_path=str(model)), running_mode=RunningMode.VIDEO, num_poses=1
)
results = []
try:
    with PoseLandmarker.create_from_options(options) as landmarker:
        while True:
            ok, frame = capture.read()
            if not ok:
                break
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            timestamp_ms = round(len(results) * 1000 / fps)  # strictement croissant, exigé en mode vidéo
            results.append(
                landmarker.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb), timestamp_ms)
            )
finally:
    capture.release()

image, world = _to_arrays(results)
return {"image": image, "world": world, "fps": float(fps)}
```

Le résultat est un dictionnaire contenant deux tableaux, un par espace de coordonnées, et la fréquence d'images. L'espace « image » donne les positions dans le cadre de la vidéo ; l'espace « monde » donne des positions tridimensionnelles, moins dépendantes de la perspective, que le projet utilise pour calculer les angles articulaires. Chaque tableau a pour forme (nombre d'images, 33 points, 4 canaux), les canaux étant x, y, z et la visibilité estimée du point, et pour type `float32` : c'est le format du contrat C8.

La décision de format la plus lourde de conséquences est le traitement des images sans personne. L'extrait ci-dessous montre qu'elles sont remplies de `NaN` et non de zéros.

Extrait : conversion des résultats en tableaux au format C8, `ai/core/pose.py` {#lst-pose-nan}

```python
def _to_arrays(results: list) -> tuple[np.ndarray, np.ndarray]:
    """Résultats PoseLandmarker image par image -> tableaux « image » et « world » au format C8.

    Une seule personne (la première) ; image sans personne : NaN partout. Les coordonnées « image » ne sont pas
    bornées à [0, 1] : MediaPipe extrapole les points qui sortent du cadre (C8).
    """
    shape = (len(results), NUM_LANDMARKS, len(CHANNELS))
    image = np.full(shape, np.nan, dtype=np.float32)
    world = np.full(shape, np.nan, dtype=np.float32)
    for i, result in enumerate(results):
        if result.pose_landmarks and result.pose_world_landmarks:
            image[i] = _landmarks_to_array(result.pose_landmarks[0])
            world[i] = _landmarks_to_array(result.pose_world_landmarks[0])
    return image, world
```

Zéro est une coordonnée valide : une image vide codée par des zéros serait indiscernable d'un squelette réel placé à l'origine et fausserait silencieusement les angles. Une valeur manquante, elle, se propage dans les calculs et reste détectable ; la fonction `validate_keypoints` du contrat refuse d'ailleurs un tableau dont des images sont codées par des zéros. Cette précaution n'est pas théorique : le jeu REHAB26 contient, pour le squat, 701 images sans personne, codées par zéro, sur 214 097, soit 0,33 %, et le chargeur du projet les reconvertit en `NaN`. Le coût de ce choix est que tout le code situé en aval doit tolérer des valeurs manquantes, ce qui explique l'usage de fonctions comme `np.nanmean` ou `np.nanmedian` dans les modules d'exercice. Autre propriété à signaler : les coordonnées « image » ne sont pas bornées à l'intervalle de 0 à 1, car MediaPipe extrapole les points qui sortent du cadre ; dans REHAB26 elles varient de −1,78 à 2,51.

Cette étape est la plus coûteuse en calcul : le journal de bord relève environ 45 ms par image sur un ordinateur portable, soit environ 9 s pour une vidéo de 8,5 s (254 images). Une seule personne est suivie, la première détectée, et la qualité des points dépend du cadrage, de l'éclairage et des occlusions, ce qui motive les consignes de tournage affichées dans l'interface (@sec-real-interfaces).

## Traitement des données {#sec-real-donnees}

Les modèles sont entraînés sur un seul jeu de données, REHAB26-ViewAngles, désigné par la suite REHAB26 [@Janosova2026a; @Janosova2026b]. Ce jeu public, diffusé sous licence CC BY-NC 4.0, enregistre des participants réalisant des exercices de rééducation filmés simultanément par trois caméras, et fournit pour chaque répétition une étiquette d'erreur et les points MediaPipe. Le projet exploite deux exercices : le numéro 6, le squat, avec 554 répétitions vues par trois caméras, soit 1 662 lignes d'apprentissage (une par caméra et par répétition), dont 276 répétitions correctes et 55 ou 56 répétitions pour chacune des cinq erreurs, et le numéro 1, l'abduction du bras, avec 556 répétitions, soit 1 668 lignes. La licence interdit un usage commercial : elle est compatible avec le cadre pédagogique du projet, mais toute exploitation ultérieure supposerait de réunir d'autres données. Le chargeur `load_rehab26` du fichier `ai/core/toolkit.py` convertit les tableaux du jeu, fournis en `float64`, vers le format `float32` du contrat et remplace les zéros des images vides par des `NaN`.

Avant tout calcul de variable, les points sont nettoyés par la fonction `clean`, dont l'extrait suivant donne le corps. Elle masque les points peu fiables, comble les trous courts puis lisse les trajectoires.

Extrait : nettoyage des points dans `ai/core/toolkit.py` {#lst-clean}

```python
def clean(points: np.ndarray, min_visibility: float = 0.5, max_gap: int = 5, window: int = 5) -> np.ndarray:
    """Masque les points peu visibles (NaN), interpole les trous courts, lisse dans le temps.

    - un point de visibilité < min_visibility devient NaN (ses 4 valeurs) ;
    - un trou de max_gap images au plus, entouré de valeurs connues, est comblé par interpolation
      linéaire ; un trou plus long reste NaN ;
    - x, y, z sont lissés par une moyenne glissante centrée de `window` images (impair), sans
      combler les NaN restants.
    """
    out = np.asarray(points, dtype=np.float32).copy()
    out[out[..., 3] < min_visibility] = np.nan
    flat = out.reshape(len(out), -1)  # une colonne par (point, canal), même mémoire que `out`
    for column in flat.T:
        _fill_short_gaps(column, max_gap)
    if window > 1:
        out[..., :3] = _moving_average(out[..., :3], window)
    return out
```

Le seuil de visibilité de 0,5, le comblement des trous d'au plus cinq images (soit un sixième de seconde à 30 images par seconde) et la fenêtre de lissage de cinq images sont des valeurs de départ raisonnables plutôt que des optimums : aucune étude de sensibilité à ces trois paramètres n'est documentée dans le dépôt, et ce point reste ouvert. Le comblement est volontairement borné : au-delà de cinq images manquantes, le signal est trop incertain pour être inventé, et la valeur reste manquante. Une seconde fonction, `normalize`, centre les points sur le milieu des hanches et divise les coordonnées par la longueur médiane du tronc, de façon à rendre comparables des personnes de morphologies différentes.

Le point méthodologique principal de cette section est la séparation entre entraînement et évaluation. Les trois caméras filment la même répétition et une même personne enchaîne de nombreuses répétitions semblables : tirer au hasard des lignes pour constituer un jeu de test placerait des répétitions quasi identiques des deux côtés de la séparation et gonflerait les résultats, phénomène de fuite de données décrit par Kapoor et Narayanan [@Kapoor2023] et qui, en contexte clinique, conduit à surestimer la performance sur de nouveaux patients [@Saeb2017]. La fonction `participant_split` utilise donc `GroupKFold` de scikit-learn [@Pedregosa2011] avec la personne comme groupe : chaque personne est testée une fois, par un modèle qui ne l'a jamais vue, et la fonction refuse de s'exécuter avec moins de deux personnes. Le réglage des hyperparamètres est lui-même imbriqué dans les personnes d'entraînement [@Varma2006], afin que la personne de test n'influence ni le modèle ni ses réglages. L'écart entre les deux protocoles est mesuré par l'équipe : pour le squat, le F1 macro atteint 0,75 sur une personne déjà vue contre 0,43 sur une personne inconnue, ce qui justifie le protocole retenu.

Un second jeu complète REHAB26 : des vidéos libres de droits provenant de Pexels (décision 0012), dont les étiquettes sont consignées dans `data/ground_truth/squat.csv`. Pour le squat, quatre vidéos de quatre personnes, soit 17 répétitions toutes correctes, ont été réunies : p1 sert à calibrer le seuil de décision, p2 à p4 servent de test et ne devaient pas être consultées avant l'évaluation finale. Ces vidéos ne contiennent aucune erreur de geste ; elles mesurent le comptage et le taux de fausses alertes, non la détection des erreurs, qui n'est mesurée que sur REHAB26. L'évaluation finale du squat sur p2 à p4 ne figure pas dans le dépôt et n'est donc pas présentée. Pour le bras, trois vidéos de deux personnes, soit 15 répétitions toutes de type `LOW_ABDUCTION`, ont été retenues et une quatrième écartée parce que la caméra y était placée à −18° : aucune répétition correcte n'y figure, et elles ne mesurent pas les fausses alertes de cet exercice.

## Calcul des variables biomécaniques {#sec-real-variables}

Un classifieur ne lit pas directement des points : il lit des grandeurs qui ont un sens pour le mouvement. Pour chaque exercice, un module définit les variables calculées image par image, puis résumées sur chaque répétition. Pour le squat, onze variables sont calculées par la fonction `squat_features` : l'angle du genou (moyenne des deux côtés, puis gauche et droit séparément), l'angle de la hanche, la hauteur de la hanche au-dessus du genou, le rapport entre l'écart des genoux et celui des chevilles, l'avancée du genou au-delà de la pointe du pied, la hauteur du talon au-dessus de la pointe du pied, l'inclinaison latérale du tronc, l'inclinaison de la ligne des épaules et l'inclinaison avant du tronc. Chaque variable cible une erreur : l'angle du genou et de la hanche renseignent la profondeur (`SHALLOW_SQUAT`), le rapport genoux-chevilles les genoux rentrés (`KNEES_INSIDE`), l'avancée du genou `KNEES_FORWARD`, la hauteur du talon `LIFTED_HEELS` et les inclinaisons `TORSO_TO_SIDE`.

Les angles articulaires reposent sur le produit scalaire : l'angle au point b formé par les segments b vers a et b vers c est l'arc cosinus du produit scalaire des deux vecteurs normalisés. L'extrait ci-dessous montre l'implémentation partagée par les deux exercices.

Extrait : angle articulaire par produit scalaire dans `ai/core/toolkit.py` {#lst-joint-angle}

```python
def joint_angle(a: np.ndarray, b: np.ndarray, c: np.ndarray) -> np.ndarray:
    """Angle en degrés au point b, formé par les segments b→a et b→c.

    a, b, c : tableaux de forme (..., 3) ou plus (seuls x, y, z sont utilisés), par exemple
    hanche, genou, cheville sur toute une séquence. 180° = segments alignés. NaN si un point manque.
    """
    u = np.asarray(a, dtype=np.float64)[..., :3] - np.asarray(b, dtype=np.float64)[..., :3]
    v = np.asarray(c, dtype=np.float64)[..., :3] - np.asarray(b, dtype=np.float64)[..., :3]
    with np.errstate(invalid="ignore", divide="ignore"):
        cos = np.sum(u * v, axis=-1) / (np.linalg.norm(u, axis=-1) * np.linalg.norm(v, axis=-1))
    return np.degrees(np.arccos(np.clip(cos, -1.0, 1.0)))
```

La fonction travaille sur des tableaux entiers grâce à NumPy [@Harris2020], donc sur toute une séquence à la fois. Deux détails de robustesse sont à signaler : le cosinus est borné entre −1 et 1 avant l'arc cosinus, pour que l'arrondi numérique ne produise jamais de valeur hors domaine, et un point manquant donne `NaN` et non une erreur, conformément au principe énoncé plus haut (@sec-real-pose).

Les variables image par image sont résumées en cinq statistiques par répétition : la valeur au point le plus bas (`bottom`), le minimum, le maximum, la variation entre la posture de départ et le point le plus bas (`delta`) et l'écart maximal à la posture de départ (`maxdev`). La posture de départ est la médiane des cinq premières images, personne debout. Des genoux écartés ou des épaules naturellement penchées sont des particularités de la personne, non des erreurs : seules les variations par rapport au départ permettent de repérer des genoux qui rentrent ou un tronc qui penche. Onze variables et cinq statistiques donnent les 55 entrées du modèle du squat. L'aire sous la courbe ROC d'une variable isolée indique son pouvoir de séparation (1 pour une séparation parfaite, 0,5 pour le hasard) : sur REHAB26, elle est de 0,97 pour la profondeur, 0,96 pour l'avancée du genou et 0,93 pour le talon, mais de 0,76 seulement pour les genoux rentrés et 0,72 pour l'inclinaison du tronc, ce qui annonce les erreurs difficiles à détecter.

Pour l'abduction du bras, sept variables sont calculées (angle bras-tronc, angle du coude, avancée du bras, écart oreille-épaule, inclinaison de la tête, inclinaison des épaules, décalage de la tête), résumées par les mêmes statistiques, `bottom` devenant la valeur au sommet de la levée (`peak`) : 35 variables, plus l'angle de vue estimé de la caméra, soit 36 entrées. L'élévation de l'épaule et l'écart oreille-épaule sont mesurés dans l'image, divisés par la hauteur du tronc, plutôt qu'en trois dimensions : l'aire sous la courbe atteint 0,76 toutes vues confondues et au moins 0,88 en vue oblique, contre 0,65 en trois dimensions. L'angle de vue, 0° de face et 90° de profil, est estimé à partir du squelette, avec un écart médian de 6° par rapport à l'angle réel des caméras de REHAB26. Il permet de ne pas annoncer, de profil, les erreurs latérales que REHAB26 montre invisibles sous cet angle : au-delà de 60°, les règles correspondantes ne s'appliquent plus, pour le squat (`KNEES_INSIDE`, `TORSO_TO_SIDE`) comme pour le bras (`ELEVATED_SHOULDER`, `HEAD_TO_SIDE`).

## Comptage des répétitions {#sec-real-comptage}

Pour juger chaque répétition, il faut d'abord les délimiter. Le projet n'utilise pas la même méthode pour les deux exercices, parce que leurs signaux diffèrent. Dans le squat, l'angle du genou varie peu lorsque la personne est filmée de face : l'équipe a mesuré une erreur de comptage de 0,64 répétition par bloc avec ce seul signal en vue frontale, de 0,19 avec le genou toutes vues confondues, et de 0,04 avec la hauteur des hanches dans l'image. C'est donc ce dernier signal qui a été retenu. Il est ramené à une profondeur relative comprise entre 0 (debout) et 1 (au plus bas de la vidéo), calculée avec les centiles 5 et 95 du signal pour ne pas dépendre d'une valeur extrême. Les seuils sont ainsi relatifs à l'amplitude propre de la vidéo et restent valables pour un patient qui descend peu.

Le comptage proprement dit est une machine à deux états à deux seuils : on passe de l'état debout à l'état bas lorsque la profondeur atteint 0,30 et on revient à l'état debout lorsqu'elle repasse sous 0,15. L'extrait suivant en donne le cœur.

Extrait : comptage des squats par machine à états dans `ai/exercises/squat.py` {#lst-count}

```python
def count_repetitions(
    depth: np.ndarray, fps: float, high: float = DEPTH_HIGH, low: float = DEPTH_LOW
) -> list[tuple[int, int]]:
    """Machine à états à deux seuils sur la profondeur : (première image, dernière image) de chaque répétition.

    DEBOUT -> BAS quand la profondeur atteint `high`, BAS -> DEBOUT quand elle repasse sous `low` ; les bornes sont
    ensuite repoussées jusqu'à la position debout la plus proche (au plus EDGE_S secondes, sans chevaucher la
    voisine). Une répétition de moins de MIN_REP_S est ignorée ; une de plus de MAX_REP_S est gardée et signalée.
    """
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

L'intérêt de l'écart entre les deux seuils est l'hystérésis : un signal bruité qui oscille autour d'une valeur unique produirait des répétitions fantômes, alors qu'avec deux seuils distincts, il faut une vraie remontée pour clore une répétition. Un test automatique vérifie d'ailleurs qu'un bruit situé entre les deux seuils n'ajoute aucune répétition. La suite de la fonction, non reproduite ici, repousse les bornes jusqu'à la position la plus debout dans la limite d'une seconde et écarte les répétitions de moins d'une seconde, tandis qu'une répétition de plus de six secondes est conservée et signalée dans les journaux. Sur REHAB26, avec une personne laissée de côté, les 165 blocs de répétitions sont comptés à plus ou moins une répétition près, avec une erreur moyenne de 0,05.

Pour l'abduction du bras, le signal est l'angle entre le bras et le tronc, lui aussi ramené entre 0 au repos et 1 au plus haut. Chaque répétition correspond à un pic, détecté par la fonction `find_peaks` de SciPy : un pic compte s'il atteint 40 % de l'amplitude et s'il dépasse d'au moins 35 % les creux qui l'entourent, faute de quoi deux pics voisins sont fusionnés en une seule répétition. Les bornes sont les dernières images sous 15 % de l'amplitude de part et d'autre du pic, et une amplitude totale inférieure à 30° signifie qu'aucune répétition n'est détectée. L'erreur moyenne est de 0,014 répétition par bloc sur les 140 blocs analysables sur 165, tous comptés à plus ou moins une répétition.

Ces résultats sont obtenus dans de bonnes conditions de cadrage. Sur les vidéos réelles du squat, la vidéo de calibration p1 est comptée correctement (5 répétitions sur 5) en 720 pixels de hauteur mais seulement 3 sur 5 en 4K ; sur la vidéo de calibration du bras, 12 répétitions sur 12 sont comptées. Le comptage est donc sensible à la résolution d'origine, une limite pour laquelle le dépôt ne documente aucune correction.

## Classification des erreurs {#sec-real-classification}

Une fois les répétitions délimitées et résumées, il reste à décider si chacune est correcte et, sinon, quelle erreur elle porte. Le projet a construit deux classifieurs pour chaque exercice et les a fait cohabiter : une baseline par règles, qui sert de point de comparaison et de solution de repli, et une forêt aléatoire, qui est le modèle visé en production.

La baseline associe à chaque code d'erreur une variable de référence, un sens et un seuil. Pour le squat, la profondeur est jugée insuffisante (`SHALLOW_SQUAT`) lorsque la hanche se ferme de moins de 39,5° entre la posture debout et le point le plus bas, les genoux sont jugés trop avancés (`KNEES_FORWARD`) lorsque leur avancée dépasse 0,318 longueur de tronc, les talons sont jugés décollés (`LIFTED_HEELS`) au-delà de 0,214, et ainsi de suite. Les seuils n'ont pas été fixés à la main : ils sont réglés sur REHAB26 pour que, au plus, 2 % des répétitions correctes déclenchent chaque règle. L'extrait suivant réunit l'application des règles et la règle de décision du modèle, de sorte que les deux approches se comparent d'un coup d'œil.

Extrait : règles et règle de décision du squat dans `ai/exercises/squat.py` {#lst-classify}

```python
def rule_errors(summary: dict[str, float], profile: bool = False) -> list[str]:
    """Codes C5 déclenchés par la baseline par règles (RULES), dans l'ordre du catalogue ; valeur manquante : rien.
    De profil (`profile`), les règles des erreurs latérales (LATERAL_CODES) ne s'appliquent pas."""
    errors = []
    for code, (column, direction, threshold) in RULES.items():
        if profile and code in LATERAL_CODES:
            continue
        value = summary.get(column, np.nan)
        if np.isfinite(value) and (value > threshold if direction == ">" else value < threshold):
            errors.append(code)
    return errors


def classify(probabilities: pd.DataFrame, threshold: float | None = None) -> pd.Series:
    """Classe annoncée pour chaque répétition (une ligne de probabilités par répétition, colonnes CLASSES), règle
    DECISION_RULE : l'erreur la plus probable si la probabilité de CORRECT est strictement sous `threshold`, sinon
    CORRECT. Un seuil plus bas donne moins de fausses alertes mais laisse passer plus d'erreurs. None :
    CONFIDENCE_THRESHOLD, lu au moment de l'appel."""
    threshold = CONFIDENCE_THRESHOLD if threshold is None else threshold
    errors = probabilities.drop(columns=CORRECT)
    return errors.idxmax(axis=1).where(probabilities[CORRECT] < threshold, CORRECT)
```

Les règles sont lisibles et indépendantes d'un entraînement, mais chacune ne regarde qu'une variable ; le modèle, lui, combine les 55 variables du squat. Le choix s'est porté sur une forêt aléatoire [@Breiman2001], ensemble de 300 arbres de décision entraînés sur des échantillons différents, implémenté par scikit-learn [@Pedregosa2011] avec des poids de classes équilibrés et une graine fixée à 0 pour la reproductibilité. Les raisons sont la tolérance aux valeurs manquantes, la lisibilité des importances de variables et la modestie du jeu : avec 1 662 lignes et cinq personnes, un réseau de neurones risquerait de surapprendre, hypothèse de l'équipe qu'aucune expérience n'a éprouvée. Trois autres familles ont été essayées pour le squat : gradient boosting (F1 macro de 0,449), régression logistique (0,446) et XGBoost (0,433), contre 0,429 pour la forêt ; avec cinq personnes, ces écarts ne sont pas significatifs, et la forêt a été conservée.

Le F1 macro est défini ici avant d'être utilisé : le F1 d'une classe est la moyenne harmonique de sa précision et de son rappel [@Sokolova2009], et le F1 macro est la moyenne non pondérée des F1 des cinq erreurs, de sorte qu'une erreur rare pèse autant qu'une erreur fréquente. Sur REHAB26, évalué avec une personne laissée de côté, la baseline par règles obtient un F1 macro de 0,38, repère 67 % des répétitions incorrectes et déclenche une fausse alerte sur 14 % des répétitions correctes ; la forêt, qui annonce l'erreur la plus probable, obtient 0,43, repère 86 % des erreurs mais déclenche 37 % de fausses alertes. Or une fausse alerte est coûteuse pour un patient, qui se verrait reprocher un geste correct : c'est pourquoi la règle de décision a été modifiée. Le modèle n'annonce plus l'erreur la plus probable, mais seulement si la probabilité de `CORRECT` passe sous un seuil. Avec un seuil de 0,10, les fausses alertes tombent à 13,4 %, au prix d'un rappel de 61,9 % et d'un F1 macro de 0,379. Autrement dit, au même taux de fausses alertes que les règles, le modèle ne fait pas mieux qu'elles sur REHAB26 ; son avantage observé se limite à la vidéo de calibration p1, sur laquelle les règles produisent cinq fausses alertes `LIFTED_HEELS` et le modèle aucune. Ce point sera rediscuté au chapitre 7. L'erreur la mieux reconnue est la profondeur insuffisante (F1 de 0,67), les autres restant entre 0,25 et 0,34, et la performance varie fortement d'une personne à l'autre, de 0,26 à 0,60.

Pour l'abduction du bras, la démarche est identique, avec 36 variables et une règle de décision différente : une erreur est annoncée si sa probabilité dépasse le seuil et dépasse celle de `CORRECT`. Chaque exercice garde en effet sa propre règle (décision 0015). La forêt retenue pour le bras (300 arbres, seuil nul) obtient un F1 macro moyen de 0,442 contre 0,31 pour les règles, avec un rappel de 71 % et 31 % de fausses alertes, contre 43 % et 15 % pour les règles ; avec le cadrage conseillé, le F1 monte à 0,545. Pour les deux exercices, l'objectif initial d'un F1 supérieur à 0,80 par type d'erreur n'est pas atteint. Pour le squat, l'écart de 0,75 à 0,43 entre personne vue et personne inconnue indique que le facteur limitant est la diversité des personnes du jeu, plus que le choix de l'algorithme.

Le seuil de décision n'est pas une constante du programme : il est choisi à l'entraînement, posé sur le modèle publié sous la forme d'un attribut `confidence_threshold_`, puis lu par le module d'exercice au moment de l'analyse. Revenir à une ancienne version du modèle rétablit ainsi automatiquement son seuil. Les modèles publiés avant l'introduction de cet attribut, comme `squat-classifier@1`, utilisent un seuil de secours de 0,10, choisi pour cette forêt et vérifié sur la vidéo de calibration.

## Le pipeline d'analyse `analyze()` {#sec-real-analyze}

La fonction `analyze()` du fichier `ai/core/analyze.py` enchaîne les étapes précédentes derrière une interface unique, définie par le contrat C4 : elle reçoit le chemin d'une vidéo et un exercice, et renvoie toujours un résultat, jamais une exception. Ses sept étapes sont le contrôle de la vidéo, l'extraction des points, la validation des tableaux au format C8, la vérification de la présence et de la visibilité de la personne, le chargement du modèle, le module de l'exercice puis la production de la vidéo annotée. Le diagramme d'activité du chapitre 3 (@fig-analyze) la représente ; l'extrait suivant en donne l'enchaînement.

Extrait : enchaînement des étapes de `analyze()` dans `ai/core/analyze.py` {#lst-analyze}

```python
    try:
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
        timer.lap("module")
```

Ce bloc est enveloppé dans un `try` dont deux clauses `except` complètent le contrat : une exception métier `AnalysisFailed` produit un résultat de statut « échec » avec un code précis, et toute autre exception, jusqu'aux bogues imprévus, est interceptée et convertie en code `INTERNAL_ERROR`. Le backend n'a ainsi jamais à gérer une exception venant de l'IA. Les cinq codes d'échec correspondent à ce que le patient peut corriger : `UNSUPPORTED_FORMAT` et `VIDEO_TOO_LONG` pour la vidéo, `NO_PERSON_DETECTED` et `LOW_VISIBILITY` pour le tournage, `INTERNAL_ERROR` pour ce qui ne dépend pas de lui. Le frontend traduit chacun par un message dédié.

Les deux contrôles relatifs à la personne sont les plus délicats, car ils décident si l'analyse a un sens. Ils sont regroupés dans `check_person`.

Extrait : contrôle de la présence et de la visibilité de la personne dans `ai/core/analyze.py` {#lst-check-person}

```python
def check_person(world: np.ndarray, required_points: tuple[str, ...], fps: float, duration_s: float) -> None:
    """Lève AnalysisFailed si la personne manque trop souvent ou si ses points utiles sont trop souvent cachés.

    Calculé sur les tableaux bruts de pose.extract() : une image sans personne vaut NaN partout (C8).
    - personne absente sur plus de MAX_MISSING_RATIO des images : NO_PERSON_DETECTED ;
    - sur les images avec personne, moins de MIN_VISIBLE_RATIO où tous les points utiles ont une visibilité
      d'au moins MIN_VISIBILITY : LOW_VISIBILITY.
    """
    detected = ~np.isnan(world).all(axis=(1, 2))
    missing = 1.0 - detected.mean() if len(world) else 1.0
    if missing > MAX_MISSING_RATIO:
        raise AnalysisFailed(
            FailureCode.NO_PERSON_DETECTED,
            f"Aucune personne détectée sur {round(100 * missing)} % des images.",
            fps=fps,
            duration_s=duration_s,
        )

    visibility = world[detected][:, [INDEX[name] for name in required_points], 3]  # (images, points utiles)
    visible = np.nan_to_num(visibility, nan=0.0) >= MIN_VISIBILITY
    usable = visible.all(axis=1).mean()
    if usable < MIN_VISIBLE_RATIO:
        worst = required_points[int(np.argmin(visible.mean(axis=0)))]
        raise AnalysisFailed(
            FailureCode.LOW_VISIBILITY,
            f"Corps mal visible : les points utiles à l'exercice sont cachés sur "
            f"{round(100 * (1 - usable))} % des images (le plus caché : {worst}).",
            fps=fps,
            duration_s=duration_s,
        )
```

La logique est double. D'abord, si la personne est absente de plus de la moitié des images, l'analyse est refusée (`NO_PERSON_DETECTED`) ; ensuite, parmi les images où une personne est détectée, au moins la moitié doivent montrer avec une visibilité d'au moins 0,5 tous les points que l'exercice utilise, faute de quoi le code `LOW_VISIBILITY` est renvoyé en nommant le point le plus souvent caché. Ce message est précieux pour l'utilisateur : il lui dit, par exemple, que ses pieds sortent du cadre. Les trois seuils de 0,5 ont été fixés a priori par la décision 0008, avant les mesures, en s'appuyant sur REHAB26 où, d'après cette décision, 1,2 % des images seulement sont sans personne (chiffre mesuré sur un autre périmètre que les 0,33 % du squat cités plus haut) et où la visibilité moyenne est de 0,91. Aucun essai sur des vidéos de patients réels n'est documenté : ces seuils pourraient se révéler trop stricts ou trop souples.

Le chargement du modèle est l'étape qui assure la tolérance aux pannes. La fonction `production_model` interroge le registre MLflow pour obtenir la version de l'exercice portant l'alias `production`, et renvoie `(None, None)` si quoi que ce soit échoue.

Extrait : chargement du modèle en production avec repli dans `ai/core/analyze.py` {#lst-production-model}

```python
def production_model(exercise: Exercise) -> tuple[object | None, str | None]:
    """Modèle de l'exercice publié avec l'alias production (C8) et sa version au format de
    AnalysisResult.model_version (ex. « arm-abduction-classifier@1 »), pris dans le serveur MLflow de
    MLFLOW_TRACKING_URI. (None, None) quand la variable est vide, ou quand le serveur est injoignable ou trop lent, le
    modèle non publié ou illisible : le module applique alors ses règles, et le chargement n'est retenté qu'après
    RETRY_AFTER_S."""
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

Le repli sur les règles garantit que le service reste disponible lorsque DagsHub l'est moins. Il présente un risque, car le résultat reste d'apparence normale : le seul indice est un champ `model_version` vide. Deux garde-fous compensent ce risque. Le chargement tenté après un échec n'est répété qu'après 300 secondes, ce qui évite qu'une panne du registre n'impose son délai (limité à 60 secondes avec une seule relance) à chaque vidéo. Le modèle réussi, lui, est conservé en mémoire pour toute la durée du processus, avec la conséquence qu'un changement d'alias dans le registre n'est pris en compte qu'au redémarrage du backend. Enfin, la surveillance (@sec-real-surveillance) compte à part les analyses faites par les règles et déclenche une alerte à leur sujet.

Les mesures de durée existantes ont été faites sur un ordinateur portable à deux cœurs, avec une vidéo de 30 s en 720p : 46,6 s au total, dont 36,8 s pour MediaPipe, 6,4 s pour le modèle et 0,2 s pour le module d'exercice, et environ 59 s avec la vidéo annotée. L'objectif d'une analyse en moins de deux minutes sur processeur est donc atteint sur cette machine ; la durée sur la machine virtuelle de production n'a pas été mesurée, et le premier chargement du modèle depuis DagsHub ajoute de 18 à 36 s, une fois par processus.

## Entraînement, évaluation et promotion des modèles {#sec-real-entrainement}

Les modèles ne sont pas figés dans le code : ils sont entraînés par des scripts, suivis par MLflow [@Zaharia2018] et publiés dans un registre hébergé par DagsHub. Chaque exercice dispose d'un dossier d'entraînement (`ai/training/squat/` et `ai/training/arm_abduction/`), dont le script construit un tableau de variables à raison d'une ligne par répétition et par caméra, cherche les hyperparamètres sur une grille réduite (pour le squat, la taille minimale des feuilles prise parmi 1 et 5 et la part de variables examinées à chaque nœud prise parmi la racine carrée et la moitié), évalue chaque combinaison avec une personne laissée de côté, puis entraîne le modèle final sur les cinq personnes. L'évaluation de chaque personne est faite par un modèle qui n'a jamais vu cette personne, y compris pour le choix du seuil de décision.

Ce seuil est choisi selon un critère explicite : repérer le plus d'erreurs possible tout en tolérant au plus 15 % de fausses alertes. L'extrait suivant en donne le code.

Extrait : choix du seuil de décision dans `ai/training/squat/train.py` {#lst-threshold}

```python
def choose_threshold(curve: pd.DataFrame, cap: float = FALSE_ALARM_CAP) -> pd.Series | None:
    """Ligne de `curve` qui repère le plus d'erreurs avec au plus `cap` de fausses alertes (à égalité, le moins de
    fausses alertes) ; None si aucun seuil ne tient sous le plafond."""
    allowed = curve[curve["false_alarms"] <= cap + TOLERANCE]
    if allowed.empty:
        return None
    return allowed.sort_values(["recall_incorrect", "false_alarms"], ascending=[False, True]).iloc[0]


def own_threshold(table: pd.DataFrame, probabilities: pd.DataFrame, cap: float = FALSE_ALARM_CAP) -> tuple[float, bool]:
    """Seuil de décision propre au modèle, choisi sur ses probabilités « une personne de côté » sous le plafond
    `cap`, et s'il tient sous ce plafond. Aucun seuil sous le plafond : CONFIDENCE_THRESHOLD (le modèle sera
    mesuré, et jugé par la porte, avec plus de fausses alertes que le plafond)."""
    chosen = choose_threshold(threshold_curve(table, probabilities), cap)
    return (CONFIDENCE_THRESHOLD, False) if chosen is None else (float(chosen["threshold"]), True)
```

Le plafond de 15 % est présenté dans le dépôt comme un plafond de départ, à ajuster selon les retours d'usage ; c'est un choix de produit plutôt qu'un résultat scientifique, et il se paie : avec ce plafond, environ un quart des erreurs repérées par le modèle sans seuil ne le sont plus. Le seuil étant calculé sur des probabilités obtenues avec une personne de côté, il est lui aussi évalué sans fuite de données.

Un modèle nouvellement entraîné n'est pas mis en production directement. Il est publié sous l'alias `challenger` et doit passer une porte qui le compare au modèle en production, le champion, selon quatre contrôles : la comparaison des métriques (`metrics`), la stabilité par personne (`people`), un contrôle sur la vidéo de calibration (`calibration`) et la compatibilité technique du modèle avec le code qui le charge (`compatibility`). Le premier contrôle est celui de l'extrait suivant.

Extrait : contrôle des métriques de la porte champion / challenger dans `ai/training/gate.py` {#lst-gate}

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

Le challenger doit donc gagner au moins 0,02 de F1 macro sans ajouter plus de 0,02 de fausses alertes. Le contrôle `people` exige qu'au plus une personne sur cinq recule de plus de 0,05 de F1 macro, car un modèle meilleur en moyenne peut être nettement pire pour quelqu'un. Les marges ont été choisies parce qu'avec cinq personnes, un écart plus petit n'est pas significatif : à égalité, le champion reste. Un contrôle qui ne peut pas être calculé compte comme un échec, ce qui interdit de promouvoir sans savoir. L'option `--force` permet de contourner les trois premiers contrôles, jamais la compatibilité. Ce dispositif est cohérent avec les bonnes pratiques de l'ingénierie de l'apprentissage automatique, qui insistent sur la traçabilité et le contrôle des mises à jour de modèles [@Sculley2015; @Kreuzberger2023].

Dans l'état du dépôt, le squat est servi par `squat-classifier@1`, publié le 28 novembre, et le bras par `arm-abduction-classifier@1`. Un deuxième modèle pour le bras, un gradient boosting (`@2`), a été publié comme challenger avec un F1 macro de 0,487 et 29,9 % de fausses alertes contre 0,442 et 31 % pour le champion ; il passe la porte lors d'un essai à blanc, mais la production est restée sur la version 1 au 20 décembre, et ce que l'équipe a décidé ensuite n'est pas documenté. Une dernière vérification s'ajoute en aval, indépendamment de la porte : la tâche (*job*) `model` de l'intégration continue (@sec-real-cicd) charge chaque modèle en production et exige un F1 macro d'au moins 0,40, plancher provisoire fixé un peu sous les versions actuelles, de sorte qu'une régression ou un registre inaccessible bloque le déploiement.

## Intégration du backend et du module d'IA {#sec-real-backend}

Le backend est une API REST [@Fielding2000] écrite avec FastAPI [@FastAPIDoc] : cinq routeurs (authentification, vidéos, programmes, kinésithérapeute, administration), des schémas Pydantic [@PydanticDoc] importés de `coach_contracts` et une base PostgreSQL [@PostgresDoc] accédée par SQLAlchemy. La variable `AI_MODE` choisit l'analyseur : `stub` par défaut, avec l'analyseur factice de `ai/stub.py`, ou `local`, avec la véritable fonction `analyze()`, mode de la machine de production depuis le 20 décembre 2026. Si le module d'IA ne peut pas être importé au démarrage, l'API reste en ligne et chaque analyse échoue avec un code explicite.

Le passage d'une vidéo dans le système est le meilleur fil conducteur de cette intégration (diagramme de séquence du chapitre 3, @fig-sequence-upload). La route `POST /videos` applique ses contrôles dans un ordre précis : l'exercice doit figurer dans le programme du patient (erreur 409), l'extension doit être `.mp4` ou `.mov` (415), le fichier ne doit pas dépasser 50 Mo (413, la lecture s'arrêtant dès la limite franchie) et sa durée, lue dans l'en-tête du conteneur sans OpenCV, ne doit pas dépasser 60 secondes (422). La fin de la route est reproduite ci-dessous.

Extrait : enregistrement d'une vidéo et déclenchement de l'analyse dans `backend/app/routers/videos.py` {#lst-upload}

```python
    video_id = uuid.uuid4()
    key = f"{patient.id}/{video_id}{extension}"
    storage.save(key, io.BytesIO(data), video_check.CONTENT_TYPES[extension])
    try:
        video = repo.add_video(
            video_id=video_id, patient_id=patient.id, exercise=exercise, storage_key=key, duration_s=duration_s
        )
        repo.add_event(UsageEventType.VIDEO_UPLOADED, user_id=patient.id, kine_id=repo.kine_of(patient.id))
        repo.commit()
    except Exception:
        repo.rollback()
        storage.delete(key)  # pas de fichier orphelin dans le stockage si la base refuse
        raise
    background.add_task(analysis.run, video.id)
    return VideoOut.model_validate(video, from_attributes=True)
```

Le fichier est enregistré avant la base, puis supprimé si l'écriture en base échoue : la cohérence est préservée sans transaction distribuée, sauf si la suppression échoue elle-même et laisse un fichier orphelin. L'analyse est confiée à une tâche d'arrière-plan de FastAPI lancée après l'envoi de la réponse : le patient reçoit aussitôt une vidéo au statut `pending`, et le frontend interroge ensuite l'API. Ce choix, conforme au monolithe modulaire de la décision 0001, évite une file de messages, mais l'analyse consomme le processeur de l'API et une tâche en cours est perdue si le serveur redémarre ; au démarrage, les vidéos restées en attente ou en cours sont donc déclarées en échec avec un motif d'interruption.

Une vidéo n'est jamais analysée deux fois : la garantie repose sur une seule requête SQL conditionnelle, qui ne réussit que si la vidéo est encore au statut `pending`.

Extrait : réservation d'une vidéo pour analyse dans `backend/app/repository.py` {#lst-claim}

```python
    def claim_for_analysis(self, video_id: uuid.UUID) -> Video | None:
        """Passe la vidéo de « pending » à « processing » ; None si elle n'est plus en attente.

        Une seule requête UPDATE conditionnelle : une vidéo n'est jamais analysée deux fois.
        """
        claimed = self.session.execute(
            update(Video)
            .where(Video.id == video_id, Video.status == Status.PENDING)
            .values(status=Status.PROCESSING)
            .execution_options(synchronize_session=False)
        )
        if claimed.rowcount != 1:
            return None
        video = self.get_video(video_id)
        self.session.refresh(video)
        return video
```

La décision est ainsi déléguée à la base de données, seule capable d'arbitrer deux demandes simultanées. `AnalysisRunner.run` procède en trois temps : réservation de la vidéo, libération de la session de base pendant l'analyse, qui peut durer près d'une minute, puis enregistrement du résultat, qui fait passer la vidéo à `done` ou `failed`. Le résultat est validé par le modèle `AnalysisResult`, et un résultat concernant un autre exercice que celui de la vidéo est traité comme une erreur interne.

L'IA ne renvoie que des codes d'erreur. Le texte lu par le patient provient du catalogue du contrat C5, un fichier CSV par exercice lu au démarrage, que `Catalogs.feedback` applique pour produire un message et un conseil par erreur ; un code absent du catalogue donne un message générique. Cette séparation permet de modifier les textes sans toucher à l'IA, mais les cinq messages du squat sont marqués `validated_by_kine = false` : les codes ont été validés contre REHAB26, pas les phrases, et aucune relecture par un professionnel n'est documentée.

Deux écarts avec le résultat attendu sont à signaler. La vidéo annotée, produite par le module d'IA, n'est pas servie par l'API : `annotated_video_url` est fixé à `None` dans `get_video`, et le frontend affiche un message d'indisponibilité. Par ailleurs, la route `GET /kine/patients/{id}/program` existe dans le backend, alors que le client du frontend, écrit avant elle, reconstitue encore le programme à partir du dernier enregistrement fait dans l'onglet. Aucun des deux n'empêche la démonstration, mais l'intégration n'est pas terminée.

## Authentification et contrôle des rôles {#sec-real-auth}

La route `POST /auth/login` retrouve le compte par son adresse électronique, vérifie le mot de passe, refuse les comptes désactivés et renvoie un jeton JWT [@RFC7519] signé en HS256, valable 120 minutes par défaut (`JWT_EXPIRE_MINUTES`) et ne portant que l'identifiant du compte et les dates d'émission et d'expiration. Le secret de signature vient d'une variable d'environnement, et le démarrage de l'API est refusé s'il compte moins de 32 caractères. Les mots de passe sont stockés sous forme de condensats bcrypt de coût 12 [@Provos1999], abaissé à 4 dans les tests ; comme bcrypt ne lit que les 72 premiers octets, un mot de passe plus long est refusé explicitement au lieu d'être tronqué. Lorsque l'adresse n'existe pas, la route vérifie quand même un condensat factice, afin que le temps de réponse ne révèle pas l'existence d'un compte.

Le jeton ne contient pas le rôle. Chaque requête protégée recharge le compte depuis la base, ce que montre la dépendance `current_user`.

Extrait : identification de l'utilisateur à chaque requête dans `backend/app/auth.py` {#lst-current-user}

```python
def current_user(
    repo: RepositoryDep,
    settings: SettingsDep,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> User:
    if credentials is None:
        raise unauthorized("Jeton d'accès manquant : se connecter avec POST /auth/login")
    try:
        user_id = read_access_token(credentials.credentials, settings)
    except (jwt.InvalidTokenError, ValueError):
        raise unauthorized("Jeton d'accès invalide ou expiré : se reconnecter") from None
    user = repo.get_user(user_id)
    if user is None:
        raise unauthorized("Compte introuvable : se reconnecter")
    if not user.active:
        raise ApiException(403, "ACCOUNT_DISABLED", "Ce compte est désactivé")
    return user
```

La désactivation d'un compte prend ainsi effet à la requête suivante, sans attendre l'expiration du jeton, au prix d'une lecture en base par requête, négligeable à cette échelle. La fabrique `require_role` construit sur cette dépendance les alias `PatientUser`, `KineUser` et `PatientOrKineUser` : un rôle non autorisé reçoit l'erreur 403 `FORBIDDEN`. La confidentialité entre patients repose sur une règle complémentaire : `video_visible_to` ne renvoie une vidéo que si elle appartient au patient connecté ou à l'un des patients du kinésithérapeute connecté, et l'administrateur n'en voit jamais. Une vidéo hors périmètre répond 404, comme une vidéo inexistante, pour ne pas révéler son existence ; un test vérifie qu'aucune requête SQL n'est écrite hors du dépôt de données, afin qu'une nouvelle route ne contourne pas cette règle.

Les limites sont documentées par l'équipe : pas de limitation des tentatives de connexion, pas de révocation d'un jeton avant son expiration hormis la désactivation du compte, et aucune étude de conformité au RGPD, alors que les vidéos de patients sont des données de santé. En ligne, l'API ne crée pas de mot de passe hors mode démonstration : les comptes sont créés par la commande `app.create_user`, qui demande le mot de passe deux fois sans l'afficher, exige 12 caractères au moins et refuse ceux des données de démonstration, qui sont publics. L'interface d'administration des comptes et l'ajout de patients par un kinésithérapeute dans l'interface ne sont pas réalisés.

## Intégration du frontend et mode démonstration {#sec-real-frontend}

Le frontend est une application Next.js [@NextDoc] en React [@ReactDoc] et TypeScript en mode strict [@TSDoc], dont les formats d'échange sont des types générés à partir des contrats. Son organisation tient en une règle : les pages et composants n'appellent jamais `fetch` ni ne manipulent de JSON, mais uniquement l'objet `api` du fichier `frontend/src/lib/api.ts`. Derrière cette interface unique se trouvent deux implémentations, l'une qui appelle l'API réelle, l'autre qui sert les exemples officiels des contrats, choisies au moment de la construction par la variable `NEXT_PUBLIC_MOCK`.

Extrait : choix de l'implémentation et gestion des sessions expirées dans `frontend/src/lib/api.ts` {#lst-api-client}

```typescript
function backend(): Promise<ApiBackend> {
  // Variable lue ici et non via MOCK (config.ts) : Next.js la remplace par sa valeur au build, le test devient
  // constant et, en mode réel, l'import du mock (et des mots de passe de démo) disparaît du build.
  return process.env.NEXT_PUBLIC_MOCK === "1"
    ? import("./mock/api-mock").then((m) => m.mockApi)
    : Promise.resolve(httpApi);
}

const sessionToken = (): string | null => readSession()?.token ?? null;

/** Exécute un appel ; un 401 (hors connexion) signale une session expirée à l'AuthProvider. */
async function call<T>(run: (b: ApiBackend) => Promise<T>, isLogin = false): Promise<T> {
  const b = await backend();
  try {
    return await run(b);
  } catch (e) {
    if (!isLogin && e instanceof ApiRequestError && e.status === 401) handleUnauthorized();
    throw e;
  }
}
```

Le mode démonstration répond à un besoin concret : les membres du frontend ne pouvaient pas attendre le backend et l'IA pour construire les écrans, et la présentation doit pouvoir se faire sans serveur. Il charge les données du contrat C7 (quatre utilisateurs, deux liens de suivi, deux programmes) et affiche un bandeau « Mode démo : données fictives des contrats, aucune vidéo réelle ». L'import dynamique garantit qu'en mode réel, ni le code du mock ni les mots de passe publics ne figurent dans le paquet envoyé au navigateur. Un 401 reçu hors connexion ramène à `/login?expired=1`. Le composant `RoleGuard` redirige un utilisateur non connecté ou d'un autre rôle, mais il n'est qu'un confort d'interface : le contrôle réel reste celui de l'API. La session (jeton et utilisateur) est gardée dans le `sessionStorage` de l'onglet, ce qui la limite à l'onglet mais la rend lisible par tout script de la page en cas de faille d'injection ; ce compromis est documenté dans le dépôt, et le jeton n'est jamais écrit dans la console.

Deux exigences techniques de l'application ont conduit à des choix particuliers. L'envoi de la vidéo se fait directement du navigateur vers l'API avec `XMLHttpRequest` : Vercel limite le corps d'une requête à 4,5 Mo, très en dessous des 50 Mo autorisés, et seul `XMLHttpRequest` fournit la progression de l'envoi. Ensuite, le suivi de l'analyse repose sur une interrogation périodique de l'API, conçue comme un crochet réutilisable.

Extrait : interrogation périodique tant qu'une analyse est en cours dans `frontend/src/lib/usePolledData.ts` {#lst-polling}

```typescript
  const run = useCallback(() => {
    load().then(
      (data) => setState((s) => ({ data, error: null, loads: s.loads + 1 })),
      (e: unknown) => setState((s) => ({ ...s, error: errorMessage(e), loads: s.loads + 1 })),
    );
  }, [load, errorMessage]);

  useEffect(run, [run]);

  const { data, loads } = state;
  const polling = data !== null && shouldPoll(data);
  useEffect(() => {
    if (!polling) return;
    const timer = setTimeout(run, intervalMs);
    return () => clearTimeout(timer);
  }, [polling, loads, run, intervalMs]);
```

Le crochet recharge la donnée toutes les cinq secondes tant que `shouldPoll` est vrai, c'est-à-dire tant qu'une vidéo est en attente ou en cours d'analyse. Le minuteur est relancé après chaque réponse, et non à intervalle fixe, pour qu'une réponse lente ne provoque pas d'appels qui s'empilent ; une erreur passagère conserve les dernières données affichées. Cette interrogation périodique (*polling*) est plus simple à mettre en œuvre que des connexions persistantes, au prix d'un délai d'affichage pouvant atteindre cinq secondes et d'un trafic régulier.

Un exemple illustre l'attention portée à la qualité du code. La validation de l'adresse électronique du formulaire de connexion avait d'abord été écrite avec une expression régulière, que l'analyse statique de SonarQube a signalée comme exposée à un temps de calcul quadratique sur une saisie longue pleine de points. Elle a été remplacée par une fonction `isEmail` qui vérifie les mêmes règles sans expression régulière : sur une chaîne de 40 000 caractères, le temps passe de 1,3 s à 0,01 ms, et l'équivalence des deux versions a été vérifiée sur 349 525 chaînes. Le frontend compte douze fichiers de tests, qui exécutent 165 tests réussis au 21 décembre 2026, la couverture de 39,4 % des lignes ayant été mesurée le 20 décembre, avec 147 tests ; il n'existe pas de test de composants, et aucun test utilisateur n'est documenté. Ces chiffres sont repris au chapitre 7.

## Interfaces patient, kinésithérapeute et administrateur {#sec-real-interfaces}

Cette section présente l'application à partir des captures conservées dans le dépôt (`frontend/docs/captures/`), dont il faut d'abord préciser la portée. Les captures préfixées `refonte` montrent la seconde version de l'interface, celle des écrans actuels, en mode démonstration : les données sont celles des contrats, les comptes sont fictifs et aucune vidéo n'est analysée. Les captures préfixées `reel` ont été réalisées le 26 novembre 2026 avec la première version de l'interface, de style différent, connectée à l'API réelle : l'envoi, le stockage, le suivi de statut et l'affichage sont réels, mais l'analyseur en service était alors l'analyseur factice (@sec-real-backend), de sorte que le résultat affiché ne provient pas d'une analyse de la vidéo envoyée. Aucune capture du dépôt ne montre la version en ligne hébergée sur Vercel, qui n'est donc pas illustrée ici. Le @tab-captures récapitule le statut de chaque capture.

Tableau : Statut des captures d'écran présentées dans cette section {#tab-captures}

| Figure | Écran | Version de l'interface | Mode | Provenance des résultats |
|---|---|---|---|---|
| @@fig-cap-connexion | Connexion | Seconde | Démonstration | Comptes fictifs du contrat C7 |
| @@fig-cap-patient-envoi | Nouvelle vidéo (patient) | Seconde | Démonstration | Aucun envoi réel |
| @@fig-cap-patient-seances | Résultat d'une séance (patient) | Seconde | Démonstration | Exemple du contrat C4 |
| @@fig-cap-patient-programme | Programme (patient) | Seconde | Démonstration | Programme fictif du contrat C7 |
| @@fig-cap-kine-fiche | Fiche d'un patient (kinésithérapeute) | Seconde | Démonstration | Données fictives |
| @@fig-cap-kine-resultat | Résultat d'une séance (kinésithérapeute) | Seconde | Démonstration | Exemple du contrat C4 |
| @@fig-cap-admin | Statistiques d'usage (administrateur) | Seconde | Démonstration | Chiffres fictifs |
| @@fig-cap-reel-resultat | Résultat d'une analyse (patient) | Première | API réelle | Analyseur factice |
| @@fig-cap-reel-kine | Fiche, commentaire, programme (kinésithérapeute) | Première | API réelle | Analyseur factice |
| @@fig-cap-reel-injoignable | API injoignable | Première | API réelle, serveur coupé | Sans objet |

L'accès à l'application passe par l'écran de connexion de la @fig-cap-connexion.

![Écran de connexion de la seconde version de l'interface, en mode démonstration](images/captures/refonte-connexion-ordinateur.png){#fig-cap-connexion width=75}

À gauche, le panneau sombre porte le nom de l'application, une suite de silhouettes de squat de plus en plus profond et le message d'accueil. À droite, le formulaire comporte l'adresse électronique, le mot de passe et un bouton de connexion ; la phrase « Avec l'adresse fournie par votre cabinet » rappelle qu'il n'existe pas d'inscription libre. Sous le formulaire, quatre boutons (un administrateur, un kinésithérapeute, deux patients) remplissent le formulaire avec les comptes du contrat C7 : ils n'existent qu'en mode démonstration. Les messages de validation, non visibles ici, vérifient l'adresse et exigent au moins huit caractères, comme le contrat.

Le patient dispose de trois entrées de menu : ses séances, son programme et l'envoi d'une vidéo, dont l'écran est reproduit à la @fig-cap-patient-envoi.

![Écran d'envoi d'une vidéo par un patient, en mode démonstration](images/captures/refonte-patient-envoi-ordinateur-haut.png){#fig-cap-patient-envoi width=75}

L'écran guide le patient en quatre temps. Il choisit d'abord l'exercice : le squat est sélectionné et l'abduction du bras est grisée (« Pas dans votre programme »), ce qui reflète le refus du backend pour un exercice absent du programme. Il lit ensuite les consignes de tournage dont dépend la qualité de l'analyse : se placer de face, légèrement de biais (10 à 30°), le corps entier visible, le téléphone posé à hauteur de hanche à deux ou trois mètres. La zone de dépôt annonce les limites du contrat (MP4 ou MOV, 60 secondes, 50 Mo). Enfin, une case de consentement rappelle que la vidéo est une donnée de santé. Le bandeau en bas du menu signale le mode démonstration.

Le résultat d'une analyse s'affiche dans l'écran de la @fig-cap-patient-seances.

![Résultat d'une séance de squat côté patient, en mode démonstration](images/captures/refonte-patient-seances-ordinateur-haut.png){#fig-cap-patient-seances width=80}

Le bandeau supérieur liste les séances et leurs états, ce qui montre les cas que le système sait produire : « En attente », « Analyse en cours », « 2 sur 3 correctes », « Échec ». La séance choisie est un squat dont deux répétitions sur trois sont correctes. La chronophotographie place une silhouette par répétition, la deuxième, en rose, ayant le genou mis en évidence ; la frise du dessous situe chaque répétition dans le temps, avec un point dont la hauteur donne l'angle du genou au plus bas. Une mention précise que les silhouettes sont schématiques, non la pose réelle. La carte du bas affiche le message du catalogue (« Le squat n'est pas assez profond »), le conseil, l'angle de 128° sur une échelle de 180° à 60° et l'intervalle de 5,1 s à 7,9 s, valeurs de l'exemple du contrat C4. L'encadré « Vidéo annotée » indique qu'elle n'est pas disponible.

Le programme prescrit se consulte à part (@fig-cap-patient-programme).

![Écran du programme d'un patient, en mode démonstration](images/captures/refonte-patient-programme-ordinateur.png){#fig-cap-patient-programme width=80}

En tête figure la date de dernière mise à jour. La carte de gauche montre le geste attendu sous forme de silhouette. À droite, la prescription est donnée en trois séries de dix répétitions, trois fois par semaine, avec la consigne du kinésithérapeute (« Dos droit, talons au sol ») et le conseil de cadrage. La rubrique « Cette semaine » compte les séances envoyées sur celles qui sont prévues, ici aucune sur trois. Le bouton « Filmer cet exercice » conduit à l'écran d'envoi, et l'encadré « Pour une analyse fiable » reprend les consignes de tournage, ce qui reflète le constat du projet : le cadrage conditionne la qualité de l'analyse.

Côté kinésithérapeute, l'écran principal est la fiche d'un patient (@fig-cap-kine-fiche).

![Fiche d'un patient côté kinésithérapeute, en mode démonstration](images/captures/refonte-kine-ordinateur-haut.png){#fig-cap-kine-fiche width=80}

La colonne de gauche liste les patients suivis, avec une pastille « 3 nouvelles » pour les vidéos analysées non encore consultées ; la fiche résume le patient sélectionné (cinq vidéos, deux analyses en cours). Le tableau donne pour chaque vidéo la date, l'exercice et le résultat, et on y lit quatre cas : une analyse en attente, une analyse en cours, une analyse terminée avec ses répétitions correctes et ses erreurs sous forme d'étiquettes, et une vidéo « Non analysable : aucune personne détectée », affichage du code d'échec `NO_PERSON_DETECTED`. Une ligne précise que la liste se rafraîchit toutes les cinq secondes tant qu'une analyse est en cours. Le kinésithérapeute repère ainsi les points à reprendre sans ouvrir chaque vidéo.

Le détail d'une séance, ouvert depuis cette fiche, est reproduit à la @fig-cap-kine-resultat.

![Détail d'une séance de squat côté kinésithérapeute, en mode démonstration](images/captures/refonte-kine-resultat-ordinateur-haut.png){#fig-cap-kine-resultat width=80}

Le contenu est identique à celui du patient, avec en plus un lien de retour vers la fiche et le nom du patient en tête de page. On retrouve la chronophotographie, le message et le conseil de la répétition 2, l'angle de 128° et les boutons « Précédente » et « Suivante » pour parcourir les répétitions. Le kinésithérapeute peut contredire la machine par un commentaire (@fig-cap-reel-kine), et le texte affiché au patient précise que l'analyse ne remplace pas son avis.

L'administrateur dispose d'un tableau de bord statistique (@fig-cap-admin).

![Statistiques d'usage côté administrateur, en mode démonstration](images/captures/refonte-admin-ordinateur.png){#fig-cap-admin width=80}

Un encadré annonce le principe de l'espace : « Chiffres agrégés uniquement », le compte n'ayant accès à aucune vidéo, aucun résultat, aucun commentaire ni aucun nom de patient. Quatre indicateurs suivent : trois utilisateurs actifs, dix-neuf vidéos envoyées (+ 40 % sur la dernière semaine), 7,8 minutes de vidéo analysées et un kinésithérapeute actif. Le diagramme en barres donne les envois par semaine, de 3 à 7 sur quatre semaines, et le tableau de droite l'activité par kinésithérapeute, désigné par un numéro puisque l'API ne transmet aucun nom. Le bouton « Gérer les comptes » mène à une page indiquant que la gestion n'est pas disponible, ce qui correspond à une fonctionnalité non réalisée. Tous ces chiffres sont fictifs.

Les trois captures suivantes, réalisées avec l'API réelle, vérifient ce qui fonctionne de bout en bout. La @fig-cap-reel-resultat montre le résultat d'une vidéo effectivement envoyée.

![Résultat d'une analyse côté patient, première version de l'interface connectée à l'API réelle (26 novembre 2026)](images/captures/reel-patient-resultat.png){#fig-cap-reel-resultat width=75}

Aucun bandeau de démonstration n'apparaît. La date d'envoi (26 novembre 2026, 20 h 08) et la durée de 2,2 s sont celles de la vidéo réellement déposée. Trois tuiles résument le résultat (trois répétitions, deux correctes, une à corriger), la rubrique « À corriger » regroupe les erreurs par message, et la section « Répétition par répétition » donne l'intervalle et l'angle du genou au plus bas (92°, 128° et 96°), avec le conseil pour la deuxième. L'encadré « Vidéo annotée » signale qu'elle n'est pas disponible. Une remarque de lecture s'impose : une vidéo de 2,2 s ne peut pas contenir des répétitions allant jusqu'à 11,8 s, et les valeurs sont celles de l'exemple du contrat C4. La capture atteste donc la chaîne d'envoi, de stockage, de suivi de statut et d'affichage, non la qualité de l'analyse.

La @fig-cap-reel-kine montre l'espace du kinésithérapeute connecté à la même API.

![Fiche d'un patient, commentaire et programme côté kinésithérapeute, première version de l'interface connectée à l'API réelle (26 novembre 2026)](images/captures/reel-kine-programme.png){#fig-cap-reel-kine width=75}

La fiche de « Patient Un » affiche quatre vidéos du 26 novembre, toutes terminées, avec le même bilan « 2 / 3 correctes » : cette identité des résultats confirme l'usage de l'analyseur factice. La rubrique « Commenter la séance » comprend un sélecteur de séance, une zone de texte limitée à 2 000 caractères par un compteur, et un bouton grisé tant que le champ est vide ; le commentaire est visible par le patient. La rubrique « Programme » règle pour chaque exercice les séries (de 1 à 10), les répétitions (de 1 à 50) et la fréquence hebdomadaire (de 1 à 14), avec une consigne facultative. Le message « Programme enregistré : le patient le voit dans Mon programme » confirme l'enregistrement.

La @fig-cap-reel-injoignable illustre enfin le comportement de l'interface lorsque le serveur ne répond pas.

![Interface lorsque l'API est injoignable, première version connectée à l'API réelle](images/captures/reel-api-injoignable.png){#fig-cap-reel-injoignable width=75}

La page « Mes vidéos » s'affiche normalement, mais les deux blocs qui dépendent de l'API (le programme et la liste des vidéos) présentent chacun le même message, « Le serveur ne répond pas ; il est peut-être en train de démarrer. Réessayez dans une minute », avec un bouton « Réessayer ». Ce message unique couvre tous les cas de panne (réseau coupé, machine arrêtée, délai de 20 secondes dépassé, erreurs 502 à 504) et anticipe un fait propre au projet : la machine virtuelle Spot peut être arrêtée, et l'utilisateur doit comprendre que l'état est provisoire. Les deux blocs étant indépendants, le message apparaît deux fois, ce qui est cohérent avec l'architecture mais redondant pour l'utilisateur.

Ces écrans sont conçus d'abord pour téléphone, le patient se filmant avec son appareil : cibles tactiles d'au moins 44 pixels, onglets en bas de l'écran, bouton « Filmer maintenant » sur écran tactile. Un audit réalisé le 14 novembre 2026 sur huit pages et cinq largeurs n'a relevé ni défilement horizontal ni cible trop petite. L'interface n'a toutefois été testée ni sur un véritable téléphone ni avec un lecteur d'écran, et aucun test avec des utilisateurs n'est enregistré dans le dépôt. Selon le plan du deuxième sprint, la version en ligne est reliée à l'API de la machine virtuelle depuis le 14 décembre 2026, des vérifications ayant été faites par Aymane (M1) ; leur confirmation par Othmanno (M5) n'est pas documentée, et le mode (démonstration ou réel) de la version en ligne au moment de la rédaction n'est pas confirmé dans le dépôt.

## Déploiement {#sec-real-deploiement}

Le système est déployé sur deux hébergements. Le frontend est construit et servi par Vercel, dans son offre gratuite ; le backend, la base de données, le stockage des vidéos et le module d'IA tournent ensemble sur une machine virtuelle Azure. Ce second choix résulte d'une contrainte : MediaPipe, la mémoire et la base devaient cohabiter, et le quota de machines virtuelles standard de l'abonnement étudiant était nul. La machine retenue est une machine Spot `Standard_D2as_v7` (2 vCPU, 8 Go), sous Ubuntu 24.04 avec un disque de 30 Go, en France Centrale, affichée à 0,0198 dollar par heure lors de la création de la machine (16 novembre) contre 0,1070 en tarif standard. Une machine Spot peut être reprise par le fournisseur et n'offre aucune disponibilité garantie ; celle-ci est de plus arrêtée chaque nuit à 23 h UTC, ce qui explique le message d'erreur de la @fig-cap-reel-injoignable.

Sur la machine, cinq services sont orchestrés par Docker Compose [@ComposeDoc], qui s'appuie sur le principe de conteneurs empaquetant une application et ses dépendances [@Merkel2014] : le proxy Caddy, le backend, PostgreSQL 16, Prometheus et Grafana. Six volumes assurent la persistance, dont `pgdata` pour la base et `videos` pour les fichiers, seuls à survivre à une mise à jour. Le proxy est le seul service exposé à Internet ; il obtient et renouvelle le certificat HTTPS, et sa configuration est donnée ci-dessous.

Extrait : configuration du proxy dans `infra/Caddyfile` {#lst-caddy}

```text
{$API_DOMAIN} {
	encode gzip

	# Garde-fou contre les envois énormes. La limite du contrat C1 (50 Mo) est contrôlée par le backend,
	# qui répond une erreur ApiError lisible (VIDEO_TOO_LARGE) : la limite de Caddy reste donc au-dessus.
	request_body {
		max_size 100MB
	}

	# /metrics de l'API : lu par Prometheus sur le réseau interne de Docker, jamais public (décision 0016)
	@metrics path /metrics /metrics/*
	respond @metrics 404

	reverse_proxy backend:8000

	header {
		Strict-Transport-Security "max-age=31536000"
		X-Content-Type-Options "nosniff"
		-Server
	}
}
```

Caddy plafonne les corps de requête à 100 Mo, au-dessus de la limite fonctionnelle de 50 Mo, de sorte que l'utilisateur reçoive du backend un message lisible plutôt qu'un refus brut du proxy. Il répond 404 à la route `/metrics` que l'API expose pour la surveillance, et ajoute des en-têtes de sécurité dont `Strict-Transport-Security`, qui impose HTTPS pendant un an. Seuls les ports 80 et 443 sont publiés, avec le port 22 pour l'administration, limité à l'authentification par clé et protégé par `fail2ban` ; les ports de PostgreSQL (5432) et de l'API (8000) ne sont jamais ouverts. Prometheus et Grafana n'écoutent que sur l'adresse locale de la machine, accessible par un tunnel SSH.

Les mises à jour du backend sont déployées sans qu'aucun port d'entrée ne soit ouvert pour le déploiement lui-même (@fig-deploiement). La figure se lit de gauche à droite.

![Déploiement continu par exécuteur GitHub installé sur la machine virtuelle (décision 0013)](images/deploiement.png){#fig-deploiement width=90}

Un membre propose une modification sur une branche et ouvre une pull request, relue par Aymane (M1). Après la fusion sur `main`, GitHub lance la chaîne d'intégration continue. Le déploiement est confié à un exécuteur (*runner*) auto-hébergé, nommé `coach-kine-vm`, installé sur la machine virtuelle et qui interroge GitHub pour obtenir ses tâches : seule une connexion sortante est nécessaire, aucun port n'est ouvert à GitHub. L'exécuteur copie le code dans `/opt/coach-kine` avec `rsync`, relance les services par `docker compose up -d --build --wait`, puis vérifie la base, le stockage, l'adresse `/health` et le chargement des modèles de production. En parallèle, Vercel reconstruit le frontend. Le bloc du bas rappelle les mesures de sécurité : le fichier des secrets `.env` (droits 600, hors dépôt) est épargné par la copie et la base est sauvegardée chaque jour à 22 h 45 UTC. Si la machine est arrêtée, la tâche attend dans la file de GitHub, 24 heures au plus, et démarre avec elle.

Les sauvegardes appellent une lecture prudente. Chaque jour, un export de la base, relu avant d'être conservé, est gardé parmi les sept derniers sur le disque de la machine ; une restauration testée le 13 décembre 2026 a retrouvé quatre comptes, deux programmes et trois vidéos. Les vidéos ne sont pas dupliquées sur la machine, et la copie hors machine est lancée à la main depuis le poste d'Aymane, chaque semaine et avant chaque démonstration. Par ailleurs, les décisions 0013 (exécuteur sur la machine), 0014 (SSH ouvert à toutes les adresses) et 0016 (surveillance) sont toujours à l'état de proposition dans les fiches de décision.

## Chaîne d'intégration et de déploiement continus {#sec-real-cicd}

L'intégration continue consiste à intégrer fréquemment le travail de chacun dans une branche commune et à vérifier automatiquement chaque intégration [@Fowler2006] ; le déploiement continu prolonge l'idée jusqu'à la mise en ligne [@Humble2010]. Dans Coach-Kine, la chaîne est définie par un seul fichier, `.github/workflows/ci.yml`, exécuté par GitHub Actions [@ActionsDoc] ; elle comporte dix tâches (*jobs*) en étapes, pour échouer le plus tôt possible (@fig-cicd).

![Chaîne d'intégration et de déploiement continus : ce qui bloque la mise en ligne](images/cicd.png){#fig-cicd width=90}

Le job `lint` exécute Ruff sur le code Python et `contracts` teste les formats partagés. Quatre jobs tournent ensuite en parallèle : `frontend` (types, tests Vitest avec couverture, construction), `backend` et `ai` (tests Pytest avec couverture) et `model`, qui charge les modèles `@production` du registre et vérifie un plancher de F1 macro de 0,40. Deux jobs en bout de chaîne en dépendent : `performance` lance un test de charge JMeter [@JMeterDoc] sur l'API démarrée avec l'analyseur factice, et `sonarqube` envoie l'analyse et la couverture à SonarQube Cloud [@SonarDoc] puis attend la Quality Gate. Les flèches orange désignent les six jobs dont dépend `deploy`, qui ne s'exécute que sur `main`, sur l'exécuteur de la machine virtuelle. Le job `journal`, isolé en bas à gauche, ne bloque rien : sur une pull request, il vérifie qu'une modification de code s'accompagne d'une entrée dans le journal du membre.

Le cœur de la mise en ligne est l'étape de copie du code, dont l'extrait suivant reprend la logique.

Extrait : copie du code et détection d'un changement de Caddyfile dans `.github/workflows/ci.yml` {#lst-deploy}

```yaml
      - name: Copier le code dans /opt/coach-kine
        run: |
          # Le Caddyfile est monté dans le conteneur : rsync le remplace par un nouveau fichier, et « up -d » ne recrée
          # pas caddy quand seul ce fichier change. On note donc s'il change, pour recréer caddy à l'étape suivante.
          before="$(sha256sum "${APP_DIR:?}/infra/Caddyfile" 2>/dev/null | cut -d' ' -f1)"
          rsync -a --delete --exclude=/.env --exclude=/.git/ ./ "${APP_DIR:?}/"
          after="$(sha256sum "${APP_DIR:?}/infra/Caddyfile" | cut -d' ' -f1)"
          if [ "$before" != "$after" ]; then echo "CADDYFILE_CHANGED=1" >> "$GITHUB_ENV"; fi
      - name: Construire l'image et relancer les services
        working-directory: ${{ env.APP_DIR }}
        run: |
          $COMPOSE up -d --build --wait --wait-timeout 300
          if [ -n "${CADDYFILE_CHANGED:-}" ]; then
            $COMPOSE up -d --force-recreate --no-deps --wait --wait-timeout 60 caddy
          fi
```

Cette étape porte la trace d'un incident réel du 21 décembre 2026. Une modification du Caddyfile destinée à masquer `/metrics` avait été déployée sans effet : `rsync` remplaçait le fichier, mais `docker compose up -d` ne recréait pas le conteneur Caddy, qui gardait l'ancienne configuration, si bien que `/metrics` restait public. La correction compare l'empreinte du fichier avant et après la copie et recrée Caddy si elle a changé ; elle n'a pas pu être testée dans la chaîne avant sa fusion, le comportement ne se manifestant que sur la machine de production.

La chaîne limite aussi les risques liés aux dépendances : paquets Python installés depuis des fichiers verrouillés avec empreintes (108 paquets pour le backend, 96 pour l'IA) et l'option `--require-hashes`, version de Ruff fixée, JMeter vérifié par une empreinte SHA-512, action tierce de SonarQube identifiée par son commit. Le test de charge simule cinq patients et un kinésithérapeute pendant 60 secondes, avec au plus 1 % d'erreurs et un 95e centile inférieur à 500 ms pour les requêtes courtes ; l'essai local du 20 décembre (3 patients et un kinésithérapeute pendant 30 secondes, sur une base SQLite) a enregistré 90 requêtes, aucune erreur et un 95e centile de 8 à 16 ms. Ces chiffres se lisent avec prudence : l'analyseur est factice pendant le test, donc l'analyse n'est pas mesurée, et la charge reste faible. La Quality Gate exige 80 % de couverture sur le nouveau code et au plus 3 % de duplication ; son premier passage, le 20 décembre, a été refusé avec 65,1 % de couverture, le frontend étant à 0 %, et le déploiement n'a pas eu lieu. Ni le seuil ni la porte n'ont été contournés : les tests du frontend ont été complétés avant la reprise.

La chaîne bloque la mise en ligne, mais pas la fusion : la branche `main` n'est pas protégée, les règles de protection n'étant pas disponibles pour un dépôt privé d'un compte gratuit. Un code dont les tests échouent peut donc être fusionné, mais pas déployé. Le dépôt enregistre aussi un effet de bord de l'hébergement du frontend : l'offre gratuite de Vercel impose des commits de fusion au nom du propriétaire, ce qui fait apparaître 107 des 111 fusions sous le nom d'Aymane et rend les comptes de commits peu représentatifs de la charge de chacun (chapitre 6).

## Surveillance en production {#sec-real-surveillance}

Déployer ne suffit pas : il faut savoir si le service répond et comment il se comporte. La chaîne de surveillance est présentée à la @fig-surveillance, de gauche à droite.

![Chaîne de surveillance sur la machine virtuelle](images/surveillance.png){#fig-surveillance width=90}

L'API FastAPI expose une route `/metrics`, absente de la description OpenAPI du contrat. Elle regroupe les requêtes par route, les ressources du processus (l'IA tournant dans le même processus) et deux métriques propres au projet : un compteur d'analyses `coach_analyses_total`, étiqueté par exercice, statut et source du résultat (`model`, `rules` ou `none`), et un histogramme de leur durée. Prometheus lit cette route toutes les 15 secondes et conserve 15 jours de données, dans la limite de 2 Go. Grafana les affiche dans un tableau de bord de 14 panneaux et évalue quatre règles d'alerte, chargées depuis des fichiers du dépôt. Les deux outils n'écoutent que sur l'adresse locale de la machine, accessible par un tunnel SSH, et Caddy répond 404 à `/metrics` depuis Internet.

Les quatre alertes couvrent l'indisponibilité de l'API (plus de lecture des métriques depuis une minute), la latence (95e centile des seules requêtes en lecture supérieur à 500 ms depuis deux minutes, l'envoi d'une vidéo étant lent par nature), les erreurs serveur (plus de 5 % de réponses 5xx pendant deux minutes) et le modèle non chargé. Cette dernière, propre au projet, relie la surveillance au repli décrit plus haut (@sec-real-analyze).

Extrait : règle d'alerte sur les analyses faites par les règles dans `infra/monitoring/grafana/provisioning/alerting/coach-kine.yml` {#lst-alert}

```yaml
      - uid: coach-kine-model-not-loaded
        title: Modèle non chargé (analyses par les règles)
        condition: C
        data:
          - refId: A
            relativeTimeRange: { from: 900, to: 0 }
            datasourceUid: prometheus
            model:
              refId: A
              expr: sum(increase(coach_analyses_total{source="rules"}[15m]))
              instant: true
          - refId: C
            datasourceUid: __expr__
            model:
              refId: C
              type: threshold
              expression: A
              conditions:
                - evaluator: { type: gt, params: [0] }
        for: 0s
        noDataState: OK
        execErrState: Error
        labels: { severity: warning }
```

La requête somme l'augmentation, sur 15 minutes, des analyses dont la source est `rules` ; dès qu'elle dépasse zéro, l'alerte se déclenche. Elle répond au risque identifié plus haut (@sec-real-analyze) : si DagsHub est injoignable, le repli rend un résultat d'apparence normale, et seule cette métrique le révèle. Observer le comportement du modèle et pas seulement la disponibilité du service est un thème central du MLOps [@Kreuzberger2023]. Une alerte « API indisponible » a été éprouvée localement : en attente après une minute, déclenchée après deux. Ces composants (métriques, règles, tableau de bord, tests de charge) ont été construits par Aymane avant la reprise de la qualité et de la surveillance par Ilias (M6), détaillée au chapitre 6.

Plusieurs limites subsistent. Aucune notification n'est envoyée, faute de serveur de messagerie : les alertes ne se voient que lorsqu'une personne ouvre Grafana. La surveillance tourne sur la machine qu'elle surveille et reste inactive pendant l'arrêt nocturne : une panne totale ne peut pas être signalée depuis cette machine. Enfin, aucun relevé du tableau de bord de production n'est conservé dans le dépôt, de sorte qu'aucune valeur mesurée en ligne n'est présentée ici.

## Conclusion {#sec-real-conclusion}

Ce chapitre a décrit la chaîne qui mène d'une vidéo de patient à un message de correction, puis l'infrastructure qui la rend accessible et la surveille. Les choix structurants se retrouvent à chaque étage : des valeurs manquantes explicites plutôt que des zéros, une évaluation toujours faite sur des personnes absentes de l'entraînement, des échecs traduits en codes compréhensibles, un repli sur des règles qui maintient le service quand le modèle est indisponible, une chaîne de déploiement qui refuse de mettre en ligne un code qui échoue à ses contrôles. Leur coût a été chiffré chaque fois que le dépôt le permettait : un F1 macro de 0,43 pour le squat et de 0,44 pour le bras sur des personnes inconnues, très en dessous de l'objectif de 0,80, une vidéo annotée produite mais non servie, une administration des comptes absente de l'interface, des temps d'analyse mesurés sur un ordinateur portable et non sur la machine de production.

Le chapitre a aussi distingué ce qui est démontré de ce qui est affiché : les captures de la seconde version sont en mode démonstration, celles de la première version connectée à l'API réelle ont été obtenues avec un analyseur factice, et aucune capture de la version en ligne n'existe dans le dépôt. Le chapitre suivant précise qui a construit chacune de ces parties, avant que le chapitre 7 ne confronte l'ensemble à des tests et que le chapitre 8 n'en discute les limites.
