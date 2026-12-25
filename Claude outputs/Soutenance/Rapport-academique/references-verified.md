# Références vérifiées — rapport Coach-Kine

Date de vérification et de consultation : 21 décembre 2026.
Méthode : métadonnées lues sur arXiv, Crossref (API), pages d'éditeurs (JMLR, RFC Editor, USENIX, Pearson), Europe PMC, Zenodo et pages officielles de documentation. Aucun chiffre n'est rapporté sans avoir été lu sur la page citée. Les champs que je n'ai pas pu lire sont écrits « non vérifié » (et ne doivent pas être complétés de mémoire).

Format : style numérique de type IEEE, mentions « consulté le » en français. Les clés courtes servent dans le texte, avant la numérotation finale (ex. `[Lugaresi2019]`).

## 1. Vérifiées

### 1.1 Estimation de pose, vision

| Clé | Référence formatée | Lien | Usage |
|---|---|---|---|
| Lugaresi2019 | C. Lugaresi *et al.*, « MediaPipe: A Framework for Building Perception Pipelines », arXiv:1906.08172, juin 2019. | https://arxiv.org/abs/1906.08172 (DOI 10.48550/arXiv.1906.08172) | Présente MediaPipe comme cadre de construction de chaînes de perception, socle technique de l'extraction de pose du projet. |
| Bazarevsky2020 | V. Bazarevsky, I. Grishchenko, K. Raveendran, T. Zhu, F. Zhang et M. Grundmann, « BlazePose: On-device Real-time Body Pose tracking », arXiv:2006.10204, CVPR Workshop on Computer Vision for Augmented and Virtual Reality, Seattle, 2020. | https://arxiv.org/abs/2006.10204 | Le résumé indique 33 points du corps pour une personne et plus de 30 images par seconde sur un Pixel 2 : justifie le choix des 33 points et le temps réel sur appareil léger. |
| Cao2021 | Z. Cao, G. Hidalgo, T. Simon, S.-E. Wei et Y. Sheikh, « OpenPose: Realtime Multi-Person 2D Pose Estimation Using Part Affinity Fields », *IEEE Trans. Pattern Anal. Mach. Intell.*, vol. 43, no 1, p. 172-186, janv. 2021. | DOI 10.1109/TPAMI.2019.2929257 ; préprint https://arxiv.org/abs/1812.08008 | Alternative « ascendante » multi-personnes, utile dans l'état de l'art pour situer le choix de MediaPipe (une seule personne, léger). |
| Toshev2014 | A. Toshev et C. Szegedy, « DeepPose: Human Pose Estimation via Deep Neural Networks », *IEEE Conf. Computer Vision and Pattern Recognition (CVPR)*, 2014. Pages : non vérifié. | https://arxiv.org/abs/1312.4659 | Référence historique de l'estimation de pose par réseaux profonds (régression directe des articulations). |
| Sun2019 | K. Sun, B. Xiao, D. Liu et J. Wang, « Deep High-Resolution Representation Learning for Human Pose Estimation », *IEEE/CVF Conf. Computer Vision and Pattern Recognition (CVPR)*, 2019. Pages : non vérifié. | https://arxiv.org/abs/1902.09212 | Représentant des approches haute résolution (HRNet) ; sert à positionner la précision de l'état de l'art face à un modèle léger. |
| Bradski2000 | G. Bradski, « The OpenCV Library », *Dr. Dobb's Journal of Software Tools*, nov. 2000. Volume et pages : non vérifié. | https://www.drdobbs.com/open-source/the-opencv-library/184404319 | Cite la bibliothèque OpenCV utilisée pour lire les vidéos et traiter les images. |
| MediaPipeDoc | Google, « Pose landmarker guide », MediaPipe Solutions, documentation en ligne. Consulté le 21 décembre 2026. | https://developers.google.com/edge/mediapipe/solutions/vision/pose_landmarker (ai.google.dev redirige ici) | La page indique que le modèle suit 33 points du corps et propose trois variantes (lite, full, heavy). |

### 1.2 Apprentissage automatique et évaluation

| Clé | Référence formatée | Lien | Usage |
|---|---|---|---|
| Breiman2001 | L. Breiman, « Random Forests », *Machine Learning*, vol. 45, no 1, p. 5-32, oct. 2001. (mois : non vérifié ; ne citer que l'année) | DOI 10.1023/A:1010933404324 | Référence fondatrice des forêts aléatoires : ensemble d'arbres, sous-ensemble aléatoire de variables à chaque nœud. |
| Pedregosa2011 | F. Pedregosa *et al.*, « Scikit-learn: Machine Learning in Python », *J. Mach. Learn. Res.*, vol. 12, p. 2825-2830, 2011. | https://jmlr.org/papers/v12/pedregosa11a.html | Cite la bibliothèque qui fournit `RandomForestClassifier` et la validation croisée par groupes. |
| Chen2016 | T. Chen et C. Guestrin, « XGBoost: A Scalable Tree Boosting System », *Proc. 22nd ACM SIGKDD Int. Conf. Knowledge Discovery and Data Mining*, ACM, p. 785-794, 2016. | DOI 10.1145/2939672.2939785 ; https://arxiv.org/abs/1603.02754 | Alternative par gradient boosting aux forêts aléatoires, citée comme piste écartée ou future. |
| Harris2020 | C. R. Harris *et al.*, « Array programming with NumPy », *Nature*, vol. 585, no 7825, p. 357-362, sept. 2020. | DOI 10.1038/s41586-020-2649-2 ; https://arxiv.org/abs/2006.10256 | Cite NumPy, utilisé pour le calcul vectoriel des angles à partir des coordonnées. |
| McKinney2010 | W. McKinney, « Data Structures for Statistical Computing in Python », *Proc. 9th Python in Science Conf. (SciPy 2010)*, Austin, p. 56-61, 2010. | DOI 10.25080/majora-92bf1922-00a ; https://proceedings.scipy.org/articles/Majora-92bf1922-00a.pdf | Cite pandas pour la manipulation des tableaux de caractéristiques et des résultats. |
| Saeb2017 | S. Saeb, L. Lonini, A. Jayaraman, D. C. Mohr et K. P. Kording, « The need to approximate the use-case in clinical machine learning », *GigaScience*, vol. 6, no 5, gix019, 2017. | DOI 10.1093/gigascience/gix019 | Justifie qu'on valide par participant (jamais par répétition) lorsque le modèle sera appliqué à de nouveaux patients. |
| Varma2006 | S. Varma et R. Simon, « Bias in error estimation when using cross-validation for model selection », *BMC Bioinformatics*, vol. 7, art. 91, 2006. | DOI 10.1186/1471-2105-7-91 | Étaye le biais optimiste quand on choisit les hyperparamètres avec les mêmes données que l'estimation de l'erreur (argument pour une validation imbriquée ou pour éviter tout réglage sur le jeu de test). |
| Kapoor2023 | S. Kapoor et A. Narayanan, « Leakage and the reproducibility crisis in machine-learning-based science », *Patterns*, vol. 4, no 9, 100804, 2023. | DOI 10.1016/j.patter.2023.100804 | Décrit la fuite de données comme cause de résultats trop optimistes ; appuie la discussion sur le risque de fuite entre répétitions d'un même participant. |
| Sokolova2009 | M. Sokolova et G. Lapalme, « A systematic analysis of performance measures for classification tasks », *Inf. Process. Manag.*, vol. 45, no 4, p. 427-437, juil. 2009. | DOI 10.1016/j.ipm.2009.03.002 | Cadre de référence pour justifier le choix des métriques (précision, rappel, F1) en classification. |
| Stone1974 | M. Stone, « Cross-validatory choice and assessment of statistical predictions », *J. R. Stat. Soc. Ser. B*, vol. 36, no 2, p. 111-133, 1974. | DOI 10.1111/j.2517-6161.1974.tb00994.x | Origine de la validation croisée, en amont de la variante par groupe de participants. |
| SklearnCVDoc | scikit-learn, « 3.1. Cross-validation: evaluating estimator performance » (section « Cross-validation iterators for grouped data »), documentation de scikit-learn 1.10.0. Consulté le 21 décembre 2026. | https://scikit-learn.org/stable/modules/cross_validation.html | Documente `GroupKFold` et `LeaveOneGroupOut` : chaque pli de validation ne contient que des groupes absents de l'entraînement. |
| Zaharia2018 | M. Zaharia *et al.*, « Accelerating the Machine Learning Lifecycle with MLflow », *IEEE Data Eng. Bull.*, vol. 41, no 4, p. 39-45, 2018. | https://dblp.uni-trier.de/rec/journals/debu/ZahariaCD0HKMNO18.html | Cite MLflow : suivi d'expériences, exécutions reproductibles, empaquetage de modèles. |

### 1.3 Jeux de données

| Clé | Référence formatée | Lien | Usage |
|---|---|---|---|
| Vakanski2018 | A. Vakanski, H. Jun, D. Paul et R. Baker, « A Data Set of Human Body Movements for Physical Rehabilitation Exercises », *Data*, vol. 3, no 1, art. 2, 2018. | DOI 10.3390/data3010002 | Jeu de données de rééducation (UI-PRMD) : situe REHAB26 parmi les jeux existants. |
| Capecci2019 | M. Capecci *et al.*, « The KIMORE Dataset: KInematic Assessment of MOvement and Clinical Scores for Remote Monitoring of Physical REhabilitation », *IEEE Trans. Neural Syst. Rehabil. Eng.*, vol. 27, no 7, p. 1436-1448, juil. 2019. | DOI 10.1109/TNSRE.2019.2923060 | Autre jeu de rééducation avec scores cliniques : contraste avec REHAB26 (étiquettes d'erreurs de répétitions). |
| Janosova2026a | M. Jánošová, P. Budíková et J. Sedmidubský, « REHAB26-ViewAngles: A multi-view dataset for studying camera viewpoint in rehabilitation exercises », jeu de données, Zenodo, v1, 28 sept. 2026, licence CC BY-NC 4.0. | DOI 10.5281/zenodo.23018128 ; https://zenodo.org/records/23018128 | Source des données du projet : 5 participants (2 hommes, 3 femmes), 3 exercices dont abduction du bras (Ex1) et squat (Ex6), 1 665 répétitions étiquetées, 33 points MediaPipe fournis. |
| Janosova2026b | M. Jánošová, A. Lang, P. Budíková et J. Sedmidubský, « Impact of Patient Orientation in Single- and Multi-View Camera Environments for AI-based Rehabilitation Monitoring », arXiv:2609.35726 [cs.CV], 28 sept. 2026. | https://arxiv.org/abs/2609.35726 | Article associé au jeu de données : étudie l'effet de l'angle de la caméra sur la détection d'erreurs (justifie le placement de la caméra comme limite du projet). |

Détails du jeu de données (page Zenodo lue) : 3 smartphones iPhone 16e synchronisés à 30 images/s, angles relatifs 0°, 45°, 90° ; 45 enregistrements longs (3 exercices x 5 participants x 3 caméras) ; 832 répétitions correctes et 833 incorrectes ; pose estimée avec MediaPipe Pose v0.10.20, modèle Full, tableaux NumPy de forme (images, 33, 4), valeurs non filtrées ; fichiers : videos.zip (8,4 Go), jointSequences-mediapipe.zip (686 Mo), Segmentation.csv, Error_types.csv, joint_names.txt. Licence non commerciale : à mentionner dans le rapport (projet académique sans usage commercial).

### 1.4 Architecture logicielle, sécurité, MLOps, DevOps

| Clé | Référence formatée | Lien | Usage |
|---|---|---|---|
| Fielding2000 | R. T. Fielding, « Architectural Styles and the Design of Network-based Software Architectures », thèse de doctorat, University of California, Irvine, 2000. | https://ics.uci.edu/~fielding/pubs/dissertation/top.htm | Source du style architectural REST sur lequel repose l'API. |
| RFC7519 | M. B. Jones, J. Bradley et N. Sakimura, « JSON Web Token (JWT) », RFC 7519, IETF, mai 2015. DOI : non vérifié sur la page. | https://www.rfc-editor.org/info/rfc7519 | Norme (Proposed Standard) du jeton utilisé pour l'authentification. |
| Provos1999 | N. Provos et D. Mazières, « A Future-Adaptable Password Scheme », *USENIX Annual Technical Conf. (FREENIX Track)*, Monterey, CA, juin 1999, p. 81-92. | https://www.usenix.org/legacy/events/usenix99/provos/provos_html/index.html | Article d'origine de bcrypt (coût adaptable) : justifie le hachage des mots de passe. |
| Merkel2014 | D. Merkel, « Docker: Lightweight Linux Containers for Consistent Development and Deployment », *Linux Journal*, no 239, mars 2014. | https://www.linuxjournal.com/content/docker-lightweight-linux-containers-consistent-development-and-deployment | Présente Docker comme moyen d'empaqueter application et dépendances de façon portable : motive Docker Compose. |
| Sculley2015 | D. Sculley *et al.*, « Hidden Technical Debt in Machine Learning Systems », *Advances in Neural Information Processing Systems 28 (NIPS 2015)*, p. 2503-2511. | https://papers.nips.cc/paper/5656-hidden-technical-debt-in-machine-learning- (ou https://proceedings.neurips.cc/paper/2015/file/86df7dcfd896fcaf2674f757a2463eba-Paper.pdf) | Dette technique propre aux systèmes d'apprentissage : justifie tests, CI, traçabilité des expériences. |
| Kreuzberger2023 | D. Kreuzberger, N. Kühl et S. Hirschl, « Machine Learning Operations (MLOps): Overview, Definition, and Architecture », *IEEE Access*, vol. 11, p. 31866-31879, 2023. | DOI 10.1109/ACCESS.2023.3262138 | Définition et architecture du MLOps : cadre pour MLflow, DagsHub et la chaîne CI/CD. |
| Humble2010 | J. Humble et D. Farley, *Continuous Delivery: Reliable Software Releases through Build, Test, and Deployment Automation*. Upper Saddle River, NJ : Addison-Wesley, 2010 (1re éd., publiée le 27 juil. 2010 ; © 2011 selon l'éditeur). ISBN 978-0-321-60191-9. | https://www.pearson.com/en-us/subject-catalog/p/continuous-delivery/P200000003788/9780321601919 | Notion de chaîne de déploiement automatisée (build, test, déploiement). |
| Fowler2006 | M. Fowler, « Continuous Integration », martinfowler.com, version réécrite le 1er mai 2006, dernière mise à jour 18 janv. 2024. Consulté le 21 décembre 2026. | https://martinfowler.com/articles/continuousIntegration.html | Définit l'intégration continue (intégration fréquente, build automatique) : appuie GitHub Actions. |

### 1.5 Biomécanique, clinique, rééducation

| Clé | Référence formatée | Lien | Usage |
|---|---|---|---|
| Schoenfeld2010 | B. J. Schoenfeld, « Squatting kinematics and kinetics and their application to exercise performance », *J. Strength Cond. Res.*, vol. 24, no 12, p. 3497-3506, déc. 2010. | DOI 10.1519/JSC.0b013e3181bac2d7 | Cinématique et cinétique du squat (cheville, genou, hanche, rachis) : fonde le choix des angles à surveiller. |
| Escamilla2001 | R. F. Escamilla, « Knee biomechanics of the dynamic squat exercise », *Med. Sci. Sports Exerc.*, vol. 33, no 1, p. 127-141, janv. 2001. | DOI 10.1097/00005768-200101000-00020 | Biomécanique du genou pendant le squat : fonde le seuil et l'interprétation de l'angle du genou. |
| Norkin2016 | C. C. Norkin et D. J. White, *Measurement of Joint Motion: A Guide to Goniometry*, 5e éd. Philadelphie : F. A. Davis, 2016. ISBN 978-0-8036-4566-0. (initiale « D. J. » du second auteur : non vérifié, les catalogues donnent « D. White ») | Notice de catalogue : https://www.readings.com.au/product/9780803645660/measurement-of-joint-motion-5e--norkin-white--2016--9780803645660 | Référence classique pour la définition et la mesure des angles articulaires (goniométrie). |
| OMS2024 | Organisation mondiale de la Santé, « Rehabilitation » (aide-mémoire), 22 avr. 2024. Consulté le 21 décembre 2026. | https://www.who.int/news-room/fact-sheets/detail/rehabilitation | Indique qu'environ 2,4 milliards de personnes vivent avec un problème de santé pouvant bénéficier d'une rééducation (chiffre lu sur la page) : motive le besoin. |
| OMS2017 | Organisation mondiale de la Santé, « Rehabilitation 2030: a call for action », réunion tenue les 6 et 7 févr. 2017, Genève (initiative lancée en févr. 2017). Consulté le 21 décembre 2026. | https://www.who.int/initiatives/rehabilitation-2030 ; rapport de réunion : https://www.who.int/docs/default-source/documents/health-topics/rehabilitation/call-for-action/rehab2030meetingreport_plain_text_version.pdf | Cadre politique mondial de développement de la rééducation. Citer la page de l'initiative (la date de publication du rapport affichée par l'OMS est le 3 nov. 2020, ne pas l'attribuer à 2017). |
| Jack2010 | K. Jack, S. M. McLean, J. Klaber Moffett et E. Gardiner, « Barriers to treatment adherence in physiotherapy outpatient clinics: A systematic review », *Manual Therapy*, vol. 15, no 3, p. 220-228, juin 2010. | DOI 10.1016/j.math.2009.12.004 | Revue systématique sur les obstacles à l'observance en kinésithérapie : étaye la problématique du suivi à domicile. |
| Cottrell2017 | M. A. Cottrell, O. A. Galea, S. P. O'Leary, A. J. Hill et T. G. Russell, « Real-time telerehabilitation for the treatment of musculoskeletal conditions is effective and comparable to standard practice: a systematic review and meta-analysis », *Clin. Rehabil.*, vol. 31, no 5, p. 625-638, mai 2017 (en ligne en 2016). | DOI 10.1177/0269215516645148 | Revue et méta-analyse sur la téléréhabilitation musculo-squelettique : appuie l'intérêt du suivi à distance. Elle traite de séances en temps réel, pas de vidéos différées : le dire. |

### 1.6 Revues récentes sur l'évaluation d'exercices par estimation de pose

| Clé | Référence formatée | Lien | Usage |
|---|---|---|---|
| Badiola2021 | A. Badiola-Bengoa et A. Mendez-Zorrilla, « A Systematic Review of the Application of Camera-Based Human Pose Estimation in the Field of Sport and Physical Exercise », *Sensors*, vol. 21, no 18, art. 5996, sept. 2021. | DOI 10.3390/s21185996 | Revue PRISMA ; selon le résumé, 20 articles retenus sur plus de 500, beaucoup bâtis sur OpenPose ; besoin de données supplémentaires. |
| Tharatipyakul2024 | A. Tharatipyakul, T. Srikaewsiew et S. Pongnumkul, « Deep learning-based human body pose estimation in providing feedback for physical movement: A review », *Heliyon*, vol. 10, no 17, e36589, 2024. | DOI 10.1016/j.heliyon.2024.e36589 | 45 articles analysés ; évaluation du mouvement par modèles mathématiques, règles ou apprentissage ; retour visuel dominant : justifie l'approche « règles ou forêt aléatoire » et le retour à l'utilisateur. |
| Zhou2025 (optionnelle) | Y. Zhou, F. A. Nor Rashid, M. Mat Daud, M. K. Hasan et W. Chen, « Machine Learning-Based Computer Vision for Depth Camera-Based Physiotherapy Movement Assessment: A Systematic Review », *Sensors*, vol. 25, no 5, art. 1586, 2025. | DOI 10.3390/s25051586 | Caméras de profondeur (Kinect) : met en évidence le manque de tests réels, les jeux de données étroits et la faible généralisation ; à citer comme limite générale du domaine. Hors RGB seul : le préciser. |

### 1.7 Documentation officielle (consultée le 21 décembre 2026)

| Clé | Référence formatée | Lien | Usage |
|---|---|---|---|
| FastAPIDoc | S. Ramírez, « FastAPI », documentation officielle. | https://fastapi.tiangolo.com/ | Framework web Python fondé sur les annotations de types, validation automatique, schéma OpenAPI, Swagger UI (`/docs`). (Auteur « S. Ramírez » : non vérifié sur la page ; écrire « FastAPI, documentation officielle » si doute.) |
| PostgresDoc | PostgreSQL Global Development Group, « PostgreSQL 16.16 Documentation ». | https://www.postgresql.org/docs/16/index.html | Version 16.16 de la documentation lue à la date de consultation. |
| NextDoc | Vercel, « Next.js Docs ». | https://nextjs.org/docs | Framework React ; page datée 13 mai 2026 dans son en-tête. |
| ReactDoc | Meta Open Source, « Quick Start », react.dev. | https://react.dev/learn | Concepts de base de React (composants, état, événements). (Éditeur « Meta » : non vérifié sur la page.) |
| TSDoc | Microsoft, « TypeScript Documentation ». | https://www.typescriptlang.org/docs/ | Documentation officielle de TypeScript (Handbook, référence). (Éditeur « Microsoft » : non vérifié sur la page.) |
| ComposeDoc | Docker Inc., « Docker Compose », Docker Docs. | https://docs.docker.com/compose/ | Orchestration de plusieurs services depuis un fichier YAML. |
| ActionsDoc | GitHub, « GitHub Actions documentation ». | https://docs.github.com/en/actions | Automatisation de workflows CI/CD dans le dépôt. |
| MLflowDoc | MLflow, « MLflow Documentation ». | https://mlflow.org/docs/latest/ | Documentation de la plateforme de suivi d'expériences ; pas de numéro de version affiché. |
| DagsHubDoc | DagsHub, « DagsHub Docs ». | https://dagshub.com/docs/ | Plateforme d'hébergement du suivi d'expériences et des données. |
| SonarDoc | SonarSource, « SonarQube Cloud documentation ». | https://docs.sonarsource.com/sonarqube-cloud/ | Service d'analyse de code hébergé (sécurité, fiabilité, maintenabilité) ; la page dit plus de 45 langages. |
| JMeterDoc | Apache Software Foundation, « Apache JMeter - User's Manual ». | https://jmeter.apache.org/usermanual/index.html | Outil de test de charge ; la page ne donne pas de numéro de version (copyright 1999-2024). |
| PromDoc | Prometheus Authors, « Overview », documentation Prometheus. | https://prometheus.io/docs/introduction/overview/ | Surveillance et alerte, modèle de données en séries temporelles. (Auteur collectif : non vérifié sur la page.) |
| GrafanaDoc | Grafana Labs, « Grafana OSS and Enterprise », documentation. | https://grafana.com/docs/grafana/latest/ | Tableaux de bord de supervision. |
| RFDoc | scikit-learn, « RandomForestClassifier », documentation de scikit-learn 1.10.0. | https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.RandomForestClassifier.html | Description : méta-estimateur ajustant plusieurs arbres de décision sur des sous-échantillons et moyennant leurs prédictions. |
| PydanticDoc | Pydantic, « Pydantic Validation » (v2.14.4), documentation. | https://pydantic.dev/docs/validation/latest/get-started/ (l'ancienne adresse docs.pydantic.dev/latest/ redirige ici) | Validation de données par modèles typés, utilisée par FastAPI pour les contrats. |
| OpenCVDoc | OpenCV, documentation 4.x. | https://docs.opencv.org/4.13.0/d6/d00/tutorial_py_root.html | URL vue dans des résultats de recherche seulement (la page racine docs.opencv.org a renvoyé une erreur 403 au robot) : à ouvrir à la main avant usage, sinon ne citer que Bradski2000. |

## 2. Corrigées

- Cao2021 (candidate 3) : la candidate ne donnait pas de volume. Crossref : TPAMI vol. 43, no 1, p. 172-186, 2021 (DOI 10.1109/TPAMI.2019.2929257). La version arXiv 1812.08008 est la version « journal » du préprint de 2016 ; ne pas la confondre avec la version CVPR 2017.
- Chen2016 (8) : pages ajoutées (785-794, Crossref) ; arXiv donne « KDD'16 » en commentaire.
- Harris2020 (9) : Nature 585(7825), p. 357-362, 16 sept. 2020 ; 26 auteurs (Crossref). Utiliser « et al. ».
- Bradski2000 (11) : année et mois confirmés (nov. 2000, page Dr. Dobb's) ; volume et pages non vérifiés (seul un agrégateur tiers donne « vol. 25, p. 120-125 », non retenu).
- Zaharia2018 (12) : 12 auteurs ; pages 39-45 lues sur dblp via la recherche.
- Provos1999 (22) : pages 81-92 (page d'actes USENIX), pas 81-91.
- Merkel2014 (23) : le numéro 239 est confirmé ; la notice bibliographique indique mars 2014 (la date de mise en ligne du site est le 19 mai 2014 : ne pas mélanger).
- Fowler2006 (26) : la page actuelle est une réécriture de 2023-2024 de l'article ; historique : première version 10 sept. 2000, réécriture complète 1er mai 2006, mise à jour 18 janv. 2024. Citer « 2006 (mis à jour en 2024) » avec date de consultation.
- Humble2010 (26) : l'éditeur donne parution le 27 juil. 2010 et copyright 2011 ; citer 2010 avec l'ISBN.
- Escamilla2001 (27) : DOI 10.1097/00005768-200101000-00020, p. 127-141 (Crossref). Attention : un premier DOI que j'avais testé (...-00012) renvoie à un article sans rapport ; il ne doit jamais être utilisé.
- Schoenfeld2010 (27) : p. 3497-3506, DOI confirmé par Crossref ; c'est un article de revue (« review »).
- Norkin (28) : l'édition la plus récente confirmée est la 5e (F. A. Davis, 2016, ISBN 978-0-8036-4566-0, LCCN 2016026126 d'après des notices de catalogue). Je n'ai pas vérifié s'il existe une 6e édition.
- OMS (29) : l'aide-mémoire « Rehabilitation » est daté du 22 avr. 2024 (chiffre : 2,4 milliards de personnes). « Rehabilitation 2030: a call for action » est une réunion des 6-7 févr. 2017 ; le rapport de réunion apparaît daté du 3 nov. 2020 sur la page de l'initiative. Il existe aussi un rapport distinct « Rehabilitation 2030: meeting report, Geneva, 10-11 July 2023 » (publié le 3 mars 2024) : ne pas confondre.
- Cottrell2017 (31) : publié en ligne le 2 mai 2016, numéro imprimé de mai 2017, p. 625-638.
- Jeu de données (B) : le nom exact n'est pas « REHAB26 » mais « REHAB26-ViewAngles » (Zenodo, 28 sept. 2026). Il ne contient pas seulement squat et abduction : 3 exercices (abduction du bras Ex1, squat Ex6, extension de l'épaule Ex7). Les squelettes y sont déjà extraits avec MediaPipe Pose v0.10.20 (modèle Full).
- Revues récentes (32) : retenues Badiola2021 (Sensors) et Tharatipyakul2024 (Heliyon, non dans la liste proposée mais revue de 45 articles directement pertinente) ; Zhou2025 (Sensors) en option.

## 3. Non vérifiées ou rejetées

- Aucune des 33 candidates n'est rejetée entièrement, mais plusieurs champs restent « non vérifiés » : pages de Toshev2014 et Sun2019 (seule la mention CVPR sur arXiv a été lue), volume/pages de Bradski2000, DOI de RFC7519 (la page de l'éditeur n'en affiche pas), mois de publication de Breiman2001, initiale du second auteur de Norkin, existence d'une édition de Norkin postérieure à la 5e.
- Pages de documentation : non lues en profondeur, seul le titre et la description de la page d'accueil ont été vérifiés. Les auteurs institutionnels de ReactDoc, TSDoc, PromDoc, FastAPIDoc sont à ne pas détailler. Pas de numéro de version pour MLflow, JMeter, FastAPI, Next.js, React, TypeScript, Docker Compose, GitHub Actions, DagsHub, SonarQube Cloud, Prometheus et Grafana (la page ne le montre pas) : ne pas inventer de version dans le rapport ; les versions réellement utilisées se lisent dans les fichiers du dépôt (`requirements`, `package.json`, `docker-compose.yml`).
- OpenCVDoc : page non lue (403) ; fiche à contrôler à la main.
- Ne pas utiliser sans nouvelle vérification : le chiffre « 16,9 % » du résumé de l'article Janosova2026b est lu mais concerne un critère de séparabilité propre à l'article ; ne le citer que tel quel et sous cette forme (« selon les auteurs ») si nécessaire.
- Point de vigilance sur le jeu de données : licence CC BY-NC 4.0 (usage non commercial) ; le dépôt Zenodo date de fin septembre 2026 et son article associé est un préprint arXiv, non évalué par les pairs à ma connaissance (statut de publication non vérifié).
