# Contrats d'interface C1 à C8 {.annex}

Les huit contrats d'interface forment l'ossature de la collaboration entre les six membres : chacun fixe le format d'un échange entre deux blocs du système et peut ainsi être respecté par les deux parties sans qu'elles aient à se consulter. Chaque contrat existe sous trois formes, à savoir une page de documentation dans `docs/contrats/`, un modèle Pydantic dans `contracts/coach_contracts/`, qui fait foi, et des exemples JSON dans `contracts/examples/`, utilisés aussi comme versions factices (*stubs*) des composants non encore livrés. À l'exception de C6, mis en réserve, tous ont été figés en version 1.0 au deuxième jour du projet. Le tableau suivant en donne l'objet, les propriétaires, les consommateurs et l'état au 21 décembre 2026.

Tableau : Contrats d'interface C1 à C8 : objet, propriété et état au 21 décembre 2026 {#tab-annexe-contrats}

| Contrat | Objet | Propriétaire | Consommateurs | Source de vérité | État |
|---|---|---|---|---|---|
| C1 | Conventions générales : identifiants UUID v4, dates ISO 8601 en UTC, unités, énumérations partagées, vidéos MP4 ou MOV de 60 s et 50 Mo au plus, champ `schema_version` | Aymane (M1) | Tous | `contracts/coach_contracts/conventions.py` | Version 1.0 ; texte révisé le 13 décembre (raison de la limite de 50 Mo), format inchangé |
| C2 | API REST : routes, format d'erreur `ApiError`, authentification par jeton porteur | Younes (M4), avec Othmanno (M5) | Othmanno (M5), Aymane (M1) | `contracts/coach_contracts/api.py` | Version 1.0 ; en retard sur le code (voir l'annexe B) |
| C3 | Base de données : sept tables dont `usage_events`, source unique de l'espace administrateur | Younes (M4) | Aymane (M1) | `backend/app/models.py`, interne au backend | Version 1.0 ; la page évoque encore Supabase, alors que la décision 0010 place la base sur la machine virtuelle |
| C4 | Entrée et sortie du module d'IA : `analyze(video_path, exercise) -> AnalysisResult`, codes d'échec | Achraf (M3), avec Adil (M2) | Adil (M2), Younes (M4), Othmanno (M5) | `contracts/coach_contracts/analysis.py` | Version 1.0 ; deux compléments de texte (13 et 16 décembre), format inchangé |
| C5 | Codes d'erreur d'exécution et messages de correction, un CSV par exercice | Adil (squat), Achraf (bras) | Younes (M4) | `contracts/coach_contracts/catalog.py`, `data/catalogs/*.csv` | Version 1.0 ; dix codes ; `validated_by_kine` vaut `false` pour les dix |
| C6 | Webhook n8n : `analysis.completed` et `usage.weekly_report` | Aymane (M1), avec Younes (M4) | Younes (M4) | `contracts/coach_contracts/webhook.py` | « En réserve » (décision 0007) : non figé, aucun envoi tant que `N8N_WEBHOOK_URL` est vide |
| C7 | Données de démonstration : un administrateur, un kinésithérapeute, deux patients, un programme par patient | Othmanno (M5) | Younes (M4), Aymane (M1) | `contracts/coach_contracts/seed.py`, `contracts/examples/seed.json` | Version 1.0 ; chargées si `DEMO_MODE=1`, désactivées en ligne depuis le 14 décembre |
| C8 | Boîte à outils de l'IA : format des points clés, fonctions communes, conventions MLflow | Adil (M2) et Achraf (M3) | Adil (M2) et Achraf (M3) | `contracts/coach_contracts/keypoints.py`, `contracts/coach_contracts/mlflow_conventions.py`, `ai/core/toolkit.py` | Version 1.0, validée le 6 novembre (tâche M2.2) |

Le tableau fait apparaître une asymétrie : les contrats centraux (C2, C4, C8) ont au moins deux consommateurs, tandis que C3, C5 et C6 n'en ont qu'un seul. Il montre aussi que deux contrats seulement, C2 et C3, sont en retard sur le code : leur page n'a pas suivi des évolutions décidées après le deuxième jour (gestion des comptes restée à l'état de projet, passage de Supabase à la machine virtuelle). Le code et les tests de `contracts/tests/`, exécutés dans la chaîne d'intégration, restent la référence en cas de divergence.

Aucun contrat n'a changé de format après sa version initiale. Le tableau suivant recense les quatre révisions de texte, toutes inscrites dans l'historique de la page concernée ; les contrats C2, C3, C5, C6 et C7 n'en ont connu aucune.

Tableau : Révisions des contrats après la version initiale {#tab-annexe-contrats-historique}

| Date (2026) | Contrat | Changement | Tâche |
|---|---|---|---|
| 6 novembre | C8 | Format confronté au jeu REHAB26 et à la bibliothèque de détection de pose ; coordonnées de l'espace `image` hors de l'intervalle [0, 1] explicitement autorisées ; sources de points clés documentées | M2.2 |
| 13 décembre | C1 | Limite de 50 Mo conservée, mais justifiée par le disque de 30 Go de la machine virtuelle et non plus par Supabase | M1.15 |
| 13 décembre | C4 | La mention « pas de limite » est remplacée par la limite de C1, contrôlée avant l'IA par le frontend et par l'API | M1.15 |
| 16 décembre | C4 | Vidéo annotée : `analyze()` place dans `annotated_video` le nom du fichier écrit à côté de la vidéo ; le backend le range et le remplace par sa clé | M3.13 |

La règle de modification exige qu'une pull request « contrat » soit approuvée par tous les consommateurs listés dans `.github/CODEOWNERS`. Sur un dépôt privé d'un compte GitHub gratuit, cette exigence n'est pas appliquée techniquement : la pull request n° 88, qui porte les révisions de C1 et de C4 du 13 décembre (tâches M1.15 et M1.17), a été fusionnée sans l'approbation préalable des consommateurs. La levée formelle de cette réserve, prévue par la tâche M1.21, n'est pas cochée dans le plan du Sprint 3.

# Routes de l'API {.annex}

Cette annexe recense les routes effectivement exposées par le backend FastAPI, relevées dans `backend/app/main.py` et dans les cinq modules de `backend/app/routers/`, et non celles que le contrat C2 annonce. Le rôle requis est vérifié à chaque requête, à partir du compte relu en base, et toute erreur est renvoyée au format `ApiError`, c'est-à-dire un objet `{code, detail}`. Le tableau précise pour chaque route le rôle autorisé, la réponse de succès, les erreurs qui lui sont propres et sa présence dans le contrat. Les erreurs communes (401 `UNAUTHORIZED`, 403 `FORBIDDEN` ou `ACCOUNT_DISABLED`, 422 `VALIDATION_ERROR`) s'appliquent à toutes les routes protégées et ne sont pas répétées.

Tableau : Routes de l'API au 21 décembre 2026 {#tab-annexe-routes}

| Méthode et chemin | Rôle requis | Objet | Succès | Erreurs propres | Dans C2 |
|---|---|---|---|---|---|
| `GET /health` | Aucun | Sonde de disponibilité utilisée par Docker, la machine virtuelle et le frontend ; renvoie l'état et `schema_version` | 200 | Aucune | Oui |
| `POST /auth/login` | Aucun | Échange l'e-mail et le mot de passe contre un jeton | 200 `TokenResponse` | 401 `INVALID_CREDENTIALS`, 403 `ACCOUNT_DISABLED` | Oui |
| `GET /me` | Tout compte connecté | Renvoie le compte connecté | 200 `UserOut` | Aucune | Oui |
| `GET /kine/patients` | Kinésithérapeute | Patients rattachés au kinésithérapeute connecté, par ordre alphabétique | 200 liste de `UserOut` | Aucune | Oui |
| `POST /kine/patients` | Kinésithérapeute | Rattache un patient par son e-mail ; crée le compte, sans mot de passe utilisable, s'il n'existe pas | 201 `UserOut` | 409 `CONFLICT` | Oui |
| `GET /kine/patients/{patient_id}/program` | Kinésithérapeute | Relit le programme d'un de ses patients avant de le modifier | 200 `Program` | 404 `NOT_FOUND` | Non |
| `PUT /kine/patients/{patient_id}/program` | Kinésithérapeute | Écrit ou remplace le programme d'un de ses patients ; une liste vide retire tous les exercices | 200 `Program` | 404 `NOT_FOUND` | Oui |
| `GET /me/program` | Patient | Programme prescrit au patient connecté | 200 `Program` | 404 `NOT_FOUND` si aucun programme n'est prescrit | Oui |
| `POST /videos` | Patient | Envoi multipart (`file`, `exercise`) ; l'analyse démarre en tâche de fond après la réponse | 201 `VideoOut`, statut `pending` | 409 `EXERCISE_NOT_IN_PROGRAM`, 413 `VIDEO_TOO_LARGE`, 415 `UNSUPPORTED_FORMAT`, 422 `VIDEO_TOO_LONG` | Oui |
| `GET /videos` | Patient ou kinésithérapeute | Vidéos du patient, ou de l'ensemble des patients du kinésithérapeute, les plus récentes d'abord | 200 liste de `VideoOut` | 403 `FORBIDDEN` pour l'administrateur | Oui |
| `GET /videos/{video_id}` | Patient ou kinésithérapeute | Détail : résultat de l'IA (C4), messages de correction (C5) et commentaires ; `annotated_video_url` vaut toujours `null` | 200 `VideoDetail` | 404 `NOT_FOUND` pour une vidéo inexistante ou d'un autre patient | Oui |
| `POST /videos/{video_id}/comments` | Kinésithérapeute | Commentaire de 1 à 2 000 caractères sur la vidéo d'un de ses patients | 201 `CommentOut` | 404 `NOT_FOUND`, 422 `VALIDATION_ERROR` | Oui |
| `GET /admin/usage` | Administrateur | Statistiques d'usage agrégées, avec les paramètres facultatifs `start` et `end` (366 jours au plus) | 200 `UsageStats` | 422 `VALIDATION_ERROR` si la période est invalide | Oui, sans les paramètres |
| `GET /metrics` | Interne | Métriques Prometheus de l'API ; absente de la documentation OpenAPI | 200 (texte) | 404 depuis Internet, car refusée par Caddy | Non |
| `GET /admin/users`, `PATCH /admin/users/{id}` | Administrateur | Gestion des comptes | Non réalisées | Sans objet | Oui |

Trois écarts séparent le contrat du code. La gestion des comptes (`GET` et `PATCH /admin/users`) figure dans C2 mais n'existe pas : elle suppose une pull request « contrat » qui n'est pas fusionnée, car le format de requête du `PATCH` n'est pas défini et le champ `UserOut.full_name` contredit la règle selon laquelle les routes d'administration ne renvoient jamais de nom de patient. Inversement, la lecture du programme par le kinésithérapeute et les paramètres de période de `GET /admin/usage` ont été ajoutés par le backend sans être inscrits au contrat. Enfin, un patient créé par `POST /kine/patients` ne peut pas se connecter, puisque C2 ne prévoit pas comment il choisirait son mot de passe : en ligne, les comptes sont créés par la commande `python -m app.create_user`. La documentation interactive complète est publiée par FastAPI à l'adresse `/docs`.

# Catalogue des codes d'erreur et des messages {.annex}

Trois familles de codes coexistent dans le système et ne doivent pas être confondues. Les codes d'erreur d'exécution décrivent un défaut du mouvement et sont portés par chaque répétition incorrecte ; l'IA ne renvoie que ces codes, et le backend les traduit en messages grâce au catalogue de `data/catalogs/` (contrat C5). Les codes d'échec décrivent l'impossibilité d'analyser une vidéo et sont portés par le résultat entier (contrat C4). Les codes d'erreur de l'API, enfin, décrivent le refus d'une requête HTTP. Chaque code d'exécution reprend le champ `error_code` du fichier `Error_types.csv` de REHAB26 privé du préfixe `ERR_` ; le squat correspond à l'exercice 6 du jeu et l'abduction du bras à l'exercice 1.

Le tableau C.1 reproduit les dix messages du catalogue, tels que le patient les lit.

Tableau : Catalogue des codes d'erreur d'exécution et des messages de correction (`data/catalogs/`) {#tab-annexe-catalogue}

| Code | Exercice | Message | Conseil |
|---|---|---|---|
| `SHALLOW_SQUAT` | Squat | Le squat n'est pas assez profond. | Descendez jusqu'à ce que vos cuisses soient presque parallèles au sol. |
| `KNEES_INSIDE` | Squat | Les genoux rentrent vers l'intérieur. | Poussez les genoux vers l'extérieur, dans l'axe des pieds. |
| `KNEES_FORWARD` | Squat | Les genoux dépassent trop la pointe des pieds. | Reculez les hanches comme pour vous asseoir sur une chaise. |
| `LIFTED_HEELS` | Squat | Les talons se soulèvent. | Gardez tout le pied à plat et le poids sur les talons. |
| `TORSO_TO_SIDE` | Squat | Le buste penche sur le côté. | Répartissez le poids sur les deux jambes et gardez le buste droit. |
| `LOW_ABDUCTION` | Bras | Le bras ne monte pas assez haut. | Continuez à lever le bras sur le côté jusqu'à ce qu'il soit presque vertical, sans forcer. |
| `ARM_FORWARD` | Bras | Le bras part vers l'avant au lieu du côté. | Levez le bras bien sur le côté, dans l'alignement du corps. |
| `BENT_ARM` | Bras | Le coude se plie pendant le mouvement. | Gardez le bras tendu du début à la fin. |
| `ELEVATED_SHOULDER` | Bras | L'épaule remonte vers l'oreille. | Gardez l'épaule basse et relâchée en levant le bras. |
| `HEAD_TO_SIDE` | Bras | La tête s'incline sur le côté. | Gardez la tête droite, le regard devant vous. |

Le mot « validé » doit être lu avec précision dans ce contexte. Les dix codes sont validés au sens où ils coïncident avec ceux de REHAB26 (tâches M2.3 et M3.2), mais le champ `validated_by_kine` vaut `false` pour chacun d'eux : aucune relecture des messages par un kinésithérapeute n'est documentée dans le dépôt. Ils constituent donc une première rédaction destinée à une démonstration, et non un contenu thérapeutique relu.

Le tableau suivant présente les cinq codes d'échec d'analyse. Leur condition de déclenchement est définie par le contrat C4 et par la décision 0008 ; leurs messages ne proviennent pas du catalogue CSV mais du frontend (`frontend/src/lib/results.ts`), qui les affiche au patient.

Tableau : Codes d'échec d'analyse, conditions de déclenchement et messages affichés au patient {#tab-annexe-echecs}

| Code | Condition de déclenchement | Message affiché | Conseil affiché |
|---|---|---|---|
| `NO_PERSON_DETECTED` | Personne absente sur plus de 50 % des images | Aucune personne n'a été détectée sur la vidéo. | Vérifiez que tout votre corps est dans le champ, de la tête aux pieds, et que la pièce est bien éclairée. |
| `LOW_VISIBILITY` | Sur les images avec personne, moins de 50 % où tous les points nécessaires à l'exercice ont une visibilité d'au moins 0,5 | Votre corps n'était pas assez visible pour analyser le mouvement. | Éloignez un peu le téléphone, améliorez la lumière et portez une tenue près du corps. |
| `VIDEO_TOO_LONG` | Durée, arrondie au dixième, supérieure à 60 s | La vidéo dépasse 60 secondes. | Filmez une vidéo plus courte : quelques répétitions suffisent. |
| `UNSUPPORTED_FORMAT` | Extension autre que `.mp4` ou `.mov`, ou aucune image lisible | La vidéo n'a pas pu être lue. | Envoyez une vidéo MP4 ou MOV filmée avec l'appareil photo de votre téléphone. |
| `INTERNAL_ERROR` | Fichier introuvable, ou toute erreur inattendue | L'analyse a rencontré un problème technique. | Renvoyez la vidéo un peu plus tard. Si le problème continue, prévenez votre kinésithérapeute. |

Les seuils de 50 % et de 0,5 ont été fixés a priori et n'ont jamais été réglés sur les vidéos de test. Une analyse qui échoue de cette façon n'est pas une erreur au sens technique : le résultat est enregistré avec le statut `failed` et le code correspondant, sans exception levée.

Enfin, le tableau suivant liste les codes que renvoie l'API elle-même. Trois d'entre eux, `UNSUPPORTED_FORMAT`, `VIDEO_TOO_LONG` et `INTERNAL_ERROR`, portent le même nom qu'un code d'échec d'analyse : les premiers refusent la requête d'envoi, avant tout stockage de résultat, tandis que les seconds qualifient une analyse déjà lancée. Le texte du message est celui que le backend renvoie dans le champ `detail`.

Tableau : Codes d'erreur de l'API (`ApiError`) {#tab-annexe-codes-api}

| Code | Statut HTTP | Situation | Message type |
|---|---|---|---|
| `BAD_REQUEST` | 400 | Requête mal formée, détectée par le routage | Requête invalide |
| `UNAUTHORIZED` | 401 | Jeton absent, invalide ou expiré, ou compte introuvable | Jeton d'accès manquant : se connecter avec `POST /auth/login` |
| `INVALID_CREDENTIALS` | 401 | E-mail inconnu ou mot de passe incorrect (même message dans les deux cas) | E-mail ou mot de passe incorrect |
| `FORBIDDEN` | 403 | Rôle non autorisé pour la route | Accès réservé au rôle : kine |
| `ACCOUNT_DISABLED` | 403 | Compte désactivé | Ce compte est désactivé |
| `NOT_FOUND` | 404 | Ressource inexistante, ou appartenant à un autre utilisateur (son existence n'est pas révélée) | Vidéo introuvable |
| `METHOD_NOT_ALLOWED` | 405 | Méthode non prévue pour l'adresse | Méthode non autorisée pour cette adresse |
| `CONFLICT` | 409 | Rattachement de patient impossible | Ce patient vous est déjà rattaché |
| `EXERCISE_NOT_IN_PROGRAM` | 409 | Exercice absent du programme du patient | Cet exercice ne fait pas partie de votre programme : demandez-le à votre kinésithérapeute. |
| `VIDEO_TOO_LARGE` | 413 | Vidéo de plus de 50 Mo | Vidéo trop lourde : 50 Mo au maximum |
| `UNSUPPORTED_FORMAT` | 415 | Ni MP4 ni MOV, ou fichier illisible | Format non accepté : vidéos .mp4, .mov uniquement |
| `VIDEO_TOO_LONG` | 422 | Vidéo de plus de 60 s | Vidéo de `<durée>` s : 60 s au maximum |
| `VALIDATION_ERROR` | 422 | Champ invalide ou absent ; commentaire vide ; période incorrecte | Requête invalide, suivie des trois premiers problèmes relevés |
| `INTERNAL_ERROR` | 500 | Erreur inattendue du serveur | Erreur interne du serveur |

# Chronologie du projet {.annex}

Cette annexe reconstitue le déroulement du projet à partir des plans de sprint (`docs/sprints/`), des journaux des membres (`docs/journal/`) et de l'historique Git, dont le premier commit date du 2 novembre 2026. Le dépôt n'établit pas de correspondance entre les numéros de jour (J1 à J30) du plan et les dates du calendrier : les jours servent ici à désigner les sprints, et les dates sont toujours celles des journaux ou des fusions. Toutes les dates se rapportent à l'année 2026. L'état est arrêté au 21 décembre.

Le tableau suivant rappelle le découpage en sprints tel que prévu et l'état de chacun.

Tableau : Sprints prévus et état au 21 décembre 2026 {#tab-annexe-sprints}

| Sprint | Jours | Objectif prévu | Jalon prévu | État |
|---|---|---|---|---|
| 0 | J1 à J2 | Écrire et figer les contrats | Contrats figés et stubs | Toutes les lignes du plan sont cochées |
| 1 | J3 à J10 | Composants autonomes, sur stubs et données publiques | Démo interne 1 | Revue de fin rédigée le 18 novembre : objectif atteint pour l'essentiel |
| 2 | J11 à J18 | Fonctionnalités complètes, chacun de son côté | Tout fonctionne sur stubs ; premier déploiement | Revue préparée le 13 décembre ; une ligne ouverte (M1.9, démo interne) ; premier déploiement complet le 14 décembre |
| 3 | J19 à J24 | Intégration : remplacer les stubs par les vrais composants | Application intégrée en ligne | Huit lignes cochées sur dix-neuf (dont quatre reportées du Sprint 2) ; revue « à compléter » |
| 4 | J25 à J30 | Évaluation, rapport, démonstration | Soutenance | Pas de fichier `sprint-4.md` (tâche M1.22 ouverte) |

Le plan du Sprint 3, proposé par Aymane le 13 décembre, fixait comme critère de fin qu'une vidéo envoyée depuis l'interface en ligne soit analysée par le vrai modèle et que sa vidéo annotée s'affiche. La première partie du critère est remplie depuis le 20 décembre ; la seconde ne l'est pas, car la vidéo annotée n'est pas servie par l'API (tâches M4.16 et M5.14 ouvertes). Le tableau suivant situe dans le temps les jalons techniques et organisationnels.

Tableau : Jalons datés du projet {#tab-annexe-jalons}

| Date | Événement | Source |
|---|---|---|
| 2 novembre | Premier commit ; squelette du dépôt ; décisions 0001 à 0007 (monolithe modulaire, contrats figés, journaux, un modèle par exercice, Next.js, plan de déploiement, n8n en réserve) | Journal M1, fiches de décision |
| 6 novembre | Boîte à outils commune (M2.1) ; format des points clés validé (M2.2) ; codes d'erreur du squat validés (M2.3) ; relecture de C4 et premier stub (M3.1) ; comptes de démonstration validés (C7) | Journaux M2, M3, M5 |
| 9 novembre | Décision 0008 (interface des modules d'exercice) ; SonarQube Cloud branché, 15 alertes triées | Journal M1, fiche 0008 |
| 10 novembre | Extraction de pose `pose.py` (M2.5) ; comptage des répétitions du squat et baseline par règles (M2.8) | Journal M2 |
| 14 novembre | Frontend en mode mock, connexion, espaces patient et version téléphone (M5.3 à M5.8) ; alertes SonarQube traitées ; protection de `main` reportée (M1.30) | Journaux M5, M1 |
| 15 novembre | Backend : schéma de base, connexion, envoi des vidéos, CORS et démonstration (M4.1, M4.3 à M4.8) ; `analyze()` de bout en bout (M3.6) | Journaux M4, M3 |
| 16 et 17 novembre | Machine virtuelle Azure créée et testée (M1.8) ; décision 0010 ; décisions 0011 et 0012 sur les vidéos réelles du bras et du squat | Journaux M1, M2, M3 |
| 18 novembre | Revues de fin des Sprints 0 et 1 ; Compose local et tests du backend et de l'IA dans la CI (M1.6, M1.7, M1.10) ; Random Forest du bras (M3.10) | Journal M1, `sprint-1.md` |
| 19 novembre | Random Forest du squat (M2.11) | Journal M2 |
| 24 novembre | Analyse en tâche de fond, détail d'une vidéo, programmes et commentaires (M4.9 à M4.11) ; modèle branché dans le module du squat (M2.13) ; vidéo annotée (M2.14) | Journaux M4, M2 |
| 25 et 26 novembre | Espace kinésithérapeute : commentaires et programme (M5.10) ; bascule du mode mock vers l'API réelle (M5.11) | Journal M5 |
| 27 novembre | Plan de test de charge JMeter ; stub de l'IA ajouté à l'image du backend ; modèle du bras publié dans le registre MLflow, DagsHub n'étant pas encore ouvert (M3.11) | Journaux M1, M3 |
| 28 novembre | Modèle du squat publié sur DagsHub (M2.12) ; comptes DagsHub et Vercel (M1.12), premier déploiement de l'interface en mode démonstration ; quota Azure refusé et port 22 limité (M1.13) ; CI en pipeline d'étapes | Journaux M2, M1, `infra/README.md` |
| 1er décembre | Dépôt DagsHub passé en public ; modèle du bras publié sur DagsHub ; évaluation finale du bras sur la vidéo de test (p2) ; statistiques administrateur (M4.12) | Journaux M1, M3, M4 |
| 2 et 4 décembre | Vidéos sur le volume de la VM, tables sur son PostgreSQL, bloc `ai/` dans l'image (M4.13) ; fusion des pull requests n° 83, 84 et 85 | Journaux M4, M1 |
| 13 décembre | Machine virtuelle prête (M1.11) ; déploiement continu par l'exécuteur GitHub, décision 0013 (M1.14) ; révision de C1 et de C4, décisions 0011 et 0012 acceptées (M1.15, M1.17) ; revue du Sprint 2 préparée, plan du Sprint 3 proposé | Journal M1 |
| 14 décembre | Premier déploiement complet : interface Vercel branchée sur l'API de la VM en `AI_MODE=stub`, comptes de démonstration retirés (M1.16) ; commande de création de comptes (M4.14) ; suivi MLflow et porte champion / challenger du squat | Journaux M1, M2 |
| 15 et 16 décembre | Règle `p_correct` et seuil du squat (M2.15) ; refonte de l'interface par Othmanno (M5), fusionnée le 16 ; vidéo annotée dans `analyze()` (M3.13) ; décision 0015 (M3.14) ; port SSH ouvert à toutes les adresses, décision 0014 | Journaux M2, M5, M3, M1 |
| 20 décembre | VM en `AI_MODE=local` (M1.19) ; intégration des pull requests n° 94, 96, 97 et 98 ; chaîne de contrôle du TP intégrateur (jobs `model`, `performance`, `sonarqube`) et surveillance Prometheus et Grafana, décision 0016 ; route `/metrics` (M4.24) | Journaux M1, M4 |
| 21 décembre | Fusion de la correction du déploiement de Caddy (n° 104), de la couverture des tests du frontend (M5.20, n° 105) et de la vérification de l'e-mail sans expression régulière (n° 106) ; état arrêté pour le rapport | Historique Git, journaux M1, M5 |

Les fusions du 20 et du 21 décembre se succèdent à un rythme soutenu : douze pull requests en deux jours, dont plusieurs préparées par Aymane à l'intention des propriétaires des blocs concernés, ce qui reflète la concentration de l'intégration en fin de projet plutôt qu'un étalement régulier. Le tableau suivant isole les incidents qui ont modifié le cours du travail ; chacun est repris et analysé dans le chapitre consacré aux difficultés.

Tableau : Incidents notables et traitement retenu {#tab-annexe-incidents}

| Date | Incident | Traitement |
|---|---|---|
| 9 au 14 novembre | Première analyse SonarQube : 15 alertes ; protection de la branche `main` inopérante sur un dépôt privé gratuit | Alertes triées par propriétaire, corrigées ou acceptées avec un commentaire, aucune alerte ouverte sur `main` ; protection reportée (tâche M1.30) |
| 27 novembre | Test de charge JMeter : toutes les analyses se terminent en `failed`, l'image du backend ne contenant pas le module `ai` | Copie de `ai/stub.py` dans l'image ; sans ce correctif, le premier déploiement aurait échoué |
| 28 novembre | Quota Azure des machines standard à 0 vCPU, demande d'augmentation refusée | Machine virtuelle Spot, accès SSH limité à l'adresse d'Aymane |
| 13 décembre | Pull request « contrat » n° 88 fusionnée sans l'approbation préalable des consommateurs | Règle d'équipe : l'auteur ajoute les relecteurs et attend leur accord ; levée formelle non faite (M1.21) |
| 16 décembre | Adresse d'Aymane changeante, d'où des accès SSH interrompus | Port 22 ouvert à toutes les adresses, connexion par clé seule et `fail2ban` (décision 0014) |
| 20 décembre | La machine virtuelle tournait encore en `AI_MODE=stub` : toute analyse en ligne renvoyait l'exemple fixe du contrat ; un retour silencieux aux règles a aussi été constaté | Bascule en `AI_MODE=local` ; étiquette `source` des métriques et alerte « modèle non chargé » (décision 0016) |
| 20 décembre | Deux pull requests sans conflit Git, mais incompatibles une fois réunies (`ImportError`) | Repéré avant fusion lors des tests de l'intégration ; corrigé par Adil dans la pull request n° 98 |
| 20 décembre | Première analyse de `main` par SonarQube refusée : couverture du nouveau code de 65,1 %, frontend à 0 % | Seuil de 80 % maintenu et Quality Gate non contournée ; couverture du frontend ajoutée (M5.20) ; déploiement retardé d'une fusion |
| 21 décembre | `/metrics` répondait 200 depuis Internet au lieu de 404 : Caddy gardait l'ancienne configuration | Le job `deploy` compare l'empreinte du Caddyfile avant et après la copie et recrée le conteneur si elle change |

# Fiches de décision {.annex}

Une fiche de décision est écrite dès qu'un choix concerne plus d'un bloc : elle note le contexte, le choix retenu et ses conséquences, de sorte qu'aucun membre n'ait à redemander les raisons d'une orientation. Le dépôt en compte seize, numérotées sans réutilisation de numéro, dans `docs/decisions/`. Le tableau ci-dessous reprend leur titre, leur date, leur auteur et leur état, tel qu'il figure dans l'index du dossier, en ajoutant en une ligne le choix qu'elles consignent.

Tableau : Fiches de décision du dépôt au 21 décembre 2026 {#tab-annexe-decisions}

| N° | Titre | Date (2026) | Auteur | État | Choix consigné |
|---|---|---|---|---|---|
| 0001 | Architecture en monolithe modulaire | 2 novembre | Aymane (M1) | Proposée | Un seul backend contient la logique métier et l'analyse IA, appelée comme une fonction ; blocs aux frontières nettes |
| 0002 | Contrats figés à J2 dans un package partagé | 2 novembre | Aymane (M1) | Proposée | Formats C1 à C8 en modèles Pydantic, un exemple valide chacun, tests en CI, modification par pull request validée |
| 0003 | Journal obligatoire et contexte pour les assistants IA | 2 novembre | Aymane (M1) | Proposée | Un journal par membre ; `docs/CONTEXT.md` et `AGENTS.md` ; la CI refuse du code sans entrée de journal |
| 0004 | Un modèle par exercice, une boîte à outils commune | 2 novembre | Adil (M2), Achraf (M3) | Proposée | Un module et un modèle par exercice ; fonctions communes écrites une fois dans `ai/core/toolkit.py` |
| 0005 | Frontend en Next.js au lieu de Streamlit | 2 novembre | Aymane (M1) | Acceptée | Next.js, TypeScript et Tailwind CSS ; types générés depuis les contrats ; remplacement approuvé par le professeur |
| 0006 | Plan de déploiement : plateformes gratuites | 2 novembre | Aymane (M1) | Remplacée en partie par la 0010 | Vercel, Space Hugging Face, Supabase, DagsHub, GitHub Actions |
| 0007 | n8n en réserve | 2 novembre | Aymane (M1) | Acceptée | Aucune automatisation n8n tant que le professeur ne la demande pas |
| 0008 | Interface des modules d'exercice et contrôles communs de l'analyse | 9 novembre | Achraf (M3), Adil (M2) | Acceptée | Signature commune des modules, contrôles de personne et de visibilité faits par `analyze()`, seuils fixés a priori |
| 0009 | Analyse de la qualité du code avec SonarQube Cloud | 9 novembre | Aymane (M1) | Acceptée ; analyse par la CI proposée (M1.38) | Analyse automatique de `main` et des pull requests, puis job `sonarqube` dans la CI |
| 0010 | API, base et vidéos sur une machine virtuelle Azure | 16 novembre | Aymane (M1) | Acceptée | Machine virtuelle Spot en France Central, Docker Compose et Caddy ; remplace en partie la 0006 |
| 0011 | Vidéos réelles du bras : vidéos libres de droits | 16 novembre | Achraf (M3) | Acceptée | Vidéos Pexels pour la calibration et le test, jamais pour l'entraînement |
| 0012 | Vidéos réelles du squat : vidéos libres de droits | 17 novembre | Adil (M2) | Acceptée | Même règle que la 0011, appliquée au squat |
| 0013 | Déploiement continu par un exécuteur GitHub sur la VM | 13 décembre | Aymane (M1) | Proposée | Exécuteur auto-hébergé, connexion sortante, aucun port à ouvrir |
| 0014 | Port SSH ouvert à toutes les adresses, connexion par clé seule et `fail2ban` | 16 décembre | Aymane (M1) | Proposée | Mots de passe et `root` refusés, bannissement des adresses qui accumulent les échecs |
| 0015 | Règle de décision de `classify` : une par exercice | 16 décembre | Achraf (M3), Adil (M2) | Proposée | Seuil sur P(`CORRECT`) pour le squat, règle actuelle pour le bras ; seuil rangé avec le modèle |
| 0016 | Surveillance de l'API en ligne avec Prometheus et Grafana | 20 décembre | Aymane (M1) | Proposée | Prometheus et Grafana sur la VM, `/metrics` jamais public, alertes visibles dans Grafana |

Huit fiches sur seize portent encore le statut « Proposée », parmi lesquelles les quatre premières, pourtant appliquées dès le début du projet, ainsi que les décisions 0013 à 0016, plus récentes. Ce statut indique qu'aucune acceptation formelle n'est consignée (tâche M1.21 non cochée pour la 0013) ; il ne dit rien de la mise en œuvre, déjà visible dans le dépôt. Les décisions 0006 et 0009 illustrent à l'inverse le caractère évolutif de ces fiches : la première a été remplacée en partie par la 0010 après la découverte des limites des plateformes gratuites, la seconde a été révisée le 20 décembre pour déplacer l'analyse SonarQube dans la chaîne d'intégration.

# Variables d'environnement et configuration de déploiement {.annex}

Le principe posé par le contrat C1 est que toute adresse et tout secret proviennent de variables d'environnement, jamais du code : c'est ce qui permet au même code de tourner en local sous Docker Compose et en ligne, sur la machine virtuelle Azure, sur Vercel et sur DagsHub. Cette annexe recense les variables par leur nom et leur rôle, à partir de `.env.example`, de `backend/app/config.py` et de `infra/README.md`. Aucune valeur secrète n'est reproduite, et les valeurs qui ne le sont pas se limitent à des réglages publics. Les secrets sont signalés dans la colonne des remarques ; ils ne sont saisis que dans le fichier `.env` de la machine virtuelle, dans les secrets GitHub ou dans les variables de la plateforme concernée.

Tableau : Variables d'environnement du projet {#tab-annexe-variables}

| Variable | Rôle | Remarques |
|---|---|---|
| `POSTGRES_USER`, `POSTGRES_DB` | Utilisateur et nom de la base PostgreSQL | `.env` local et `.env` de la VM |
| `POSTGRES_PASSWORD` | Mot de passe de la base | Secret ; généré sur la VM |
| `DATABASE_URL` | Adresse de connexion du backend à la base | Secret, car elle contient le mot de passe ; obligatoire, l'API refuse de démarrer sans elle |
| `JWT_SECRET` | Clé de signature des jetons (HS256) | Secret ; 32 caractères au moins, sinon l'API refuse de démarrer |
| `JWT_EXPIRE_MINUTES` | Durée de validité d'un jeton | Valeur par défaut : 120 minutes |
| `DEMO_MODE` | Charge les comptes de démonstration (C7) au démarrage | 1 en local, 0 en ligne depuis le 14 décembre |
| `ALLOWED_ORIGINS` | Origines autorisées par CORS, séparées par des virgules | En ligne : l'adresse Vercel du frontend |
| `AI_MODE` | Choix du composant d'analyse : `stub` ou `local` | `local` (vrais modèles) en ligne depuis le 20 décembre |
| `AI_ANNOTATED_VIDEO` | Valeur 0 : coupe le rendu de la vidéo annotée | Coupée en ligne, la vidéo annotée n'étant pas servie par l'API |
| `AI_POSE` | Valeur `fake` : squelette synthétique à la place de la détection réelle | Tests de bout en bout et démonstrations uniquement, jamais en ligne |
| `AI_POSE_MODEL` | Chemin du fichier modèle de MediaPipe Pose | Fixé par Compose dans l'image du backend |
| `KINE_DATASETS` | Dossier des jeux de données publics, hors du dépôt | Poste d'Adil et d'Achraf pour l'entraînement |
| `STORAGE_BACKEND` | Stockage des vidéos : `local` ou `supabase` | `local` en ligne ; `supabase` relève de l'ancien plan (décision 0006) |
| `STORAGE_DIR` | Dossier des vidéos | Volume `videos` de Docker |
| `SUPABASE_URL`, `SUPABASE_SERVICE_KEY`, `SUPABASE_BUCKET` | Accès à Supabase Storage | Exigés seulement si `STORAGE_BACKEND=supabase` ; la clé de service est un secret ; inutilisés en ligne |
| `MLFLOW_TRACKING_URI` | Adresse du serveur de suivi des modèles | Conteneur `mlflow` en local, DagsHub en ligne ; variable (et non secret) dans GitHub Actions |
| `MLFLOW_TRACKING_USERNAME`, `MLFLOW_TRACKING_PASSWORD` | Identifiants DagsHub | Le mot de passe est un secret (jeton personnel) ; la lecture du registre public n'en demande pas, l'écriture oui |
| `MLFLOW_HTTP_REQUEST_TIMEOUT`, `MLFLOW_HTTP_REQUEST_MAX_RETRIES` | Délai et nombre d'essais du client MLflow | Posés par défaut par `ai/core/analyze.py` (60 s, un nouvel essai) ; l'environnement garde le dernier mot |
| `N8N_WEBHOOK_URL` | Adresse du webhook de n8n | Vide : aucun envoi (n8n en réserve) |
| `GRAFANA_ADMIN_PASSWORD` | Mot de passe administrateur de Grafana | Secret ; obligatoire sur la VM, Compose refusant de démarrer sans lui ; vide en local, ce qui donne le mot de passe par défaut |
| `API_DOMAIN` | Nom DNS de la VM, pour le certificat HTTPS de Caddy | Obligatoire sur la VM, inutile en local |
| `NEXT_PUBLIC_API_URL` | Adresse de l'API vue par le navigateur | Figée à la construction du frontend ; en `https` en ligne |
| `NEXT_PUBLIC_MOCK` | 1 : mode démonstration sans API ; 0 : API réelle | 0 en Production depuis le 14 décembre, 1 en Preview ; lisible dans le navigateur, donc jamais déclarée comme secret |
| `SONAR_TOKEN` | Jeton de SonarQube Cloud pour le job `sonarqube` | Secret GitHub |
| `TEST_DATABASE_URL` | Rejoue les tests du backend sur PostgreSQL | Facultative ; par défaut, SQLite en mémoire |
| `SMOKE_ORIGIN` | Origine testée par `frontend/scripts/smoke-api.mjs` pour CORS | Facultative |

Le tableau fait ressortir deux familles de variables. Les secrets (mot de passe de la base, clé des jetons, jeton DagsHub, mot de passe de Grafana, jeton SonarQube) sont peu nombreux et ne vivent que dans des emplacements dédiés, ce qui limite la surface d'exposition. Les variables `NEXT_PUBLIC_*`, à l'inverse, sont publiques par construction, puisque Next.js les incorpore au code envoyé au navigateur : elles ne contiennent que l'adresse de l'API et le mode de fonctionnement. Les variables liées à Supabase subsistent dans le code et dans `.env.example` comme trace de l'ancien plan de déploiement ; elles ne sont plus utilisées en ligne.

Les services lancés par Docker Compose diffèrent entre le poste de développement et la machine virtuelle. Le tableau suivant les compare ; les images et versions sont celles que déclarent `docker-compose.yml` et `infra/docker-compose.prod.yml`.

Tableau : Services Docker Compose en local et sur la machine virtuelle {#tab-annexe-services}

| Service | Image | En local | Sur la VM |
|---|---|---|---|
| `postgres` | `postgres:16` | Port 5432 publié ; volume `pgdata` | Non exposé ; volume `pgdata` |
| `mlflow` | `ghcr.io/mlflow/mlflow:v3.18.0` | Port 5000 ; volume `mlflow` | Absent : le suivi est hébergé par DagsHub |
| `backend` | Construite par `infra/backend.Dockerfile` | Port 8000 publié ; volume `videos` | Non exposé, derrière Caddy ; volume `videos` |
| `caddy` | `caddy:2` | Absent | Ports 80, 443 et 443 en UDP : seul service exposé ; volumes `caddy_data`, `caddy_config` |
| `prometheus` | `prom/prometheus:v3.17.0-busybox` | Profil `monitoring`, `127.0.0.1:9090` | `127.0.0.1:9090`, 512 Mo de mémoire au plus ; conservation de 15 jours et 2 Go |
| `grafana` | `grafana/grafana:13.3.3` | Profil `monitoring`, `127.0.0.1:3001` | `127.0.0.1:3001`, 512 Mo de mémoire au plus ; tableau de bord et alertes chargés depuis des fichiers versionnés |

Le frontend ne figure pas dans Compose : il est lancé par `npm run dev` en local et construit par Vercel en ligne. Prometheus et Grafana, liés à l'adresse locale de la machine virtuelle, ne se consultent que par un tunnel SSH, ce qui explique qu'aucune notification d'alerte ne soit envoyée : elles restent visibles dans Grafana. Le tableau suivant décrit enfin les plateformes sur lesquelles repose la mise en ligne.

Tableau : Plateformes de déploiement et configuration retenue {#tab-annexe-plateformes}

| Plateforme | Rôle | Configuration retenue |
|---|---|---|
| Machine virtuelle Azure `coach-kine-vm` | API, base PostgreSQL, vidéos, Caddy, surveillance | France Central ; `Standard_D2as_v7` (2 vCPU, 8 Go) en Spot ; Ubuntu Server 24.04 LTS ; SSD Standard de 30 Go ; adresse IP statique ; ports 22, 80 et 443 ; arrêt automatique à 23:00 UTC ; connexion SSH par clé seule avec `fail2ban` |
| Vercel (offre Hobby) | Interface Next.js | Projet `coach-kine` relié au dépôt, dossier racine `frontend` ; mise en production à chaque fusion sur `main`, préversions en mode démonstration |
| DagsHub (offre gratuite) | MLflow hébergé : essais, registre des modèles | Dépôt public depuis le 1er décembre, le plan gratuit limitant un dépôt privé à deux personnes |
| GitHub Actions | Intégration et déploiement continus | Exécuteur auto-hébergé sur la VM (utilisateur `deploy` sans `sudo`) ; job `deploy` limité à `main` ; 2 000 minutes par mois pour un dépôt privé |
| SonarQube Cloud | Analyse statique et Quality Gate | Analyse par le job `sonarqube` de la CI, avec couverture ; seuil de 80 % sur le code nouveau |

# Informations non disponibles dans le dépôt {.annex}

Le rapport s'appuie sur le dépôt Coach-Kine et sur les documents de l'équipe, à la date du 21 décembre 2026. Certaines informations n'y figurent pas, d'autres y sont contradictoires, et plusieurs mesures ou validations n'ont pas été faites. Plutôt que de les supposer, cette annexe les rassemble en deux tableaux : le premier concerne les renseignements administratifs et documentaires que l'équipe doit fournir avant le dépôt du rapport, le second les mesures, validations et travaux dont le dépôt ne garde aucune trace ou qui n'ont pas été réalisés.

Tableau : Informations administratives et documentaires à renseigner {#tab-annexe-manquants-admin}

| Information | Situation dans le dépôt | À faire |
|---|---|---|
| Noms complets des membres M2 à M6 | Seuls les prénoms et les identifiants GitHub apparaissent ; le nom d'Aymane figure sur la page de garde | Chaque membre fournit son nom |
| Encadrant pédagogique (nom et fonction) et remerciements personnels | Absents ; seule est établie l'approbation par le professeur du remplacement de Streamlit par Next.js (décision 0005) | À compléter sur la page de garde et dans les remerciements |
| Identité d'Ilias (M6) et contribution réelle | Le dépôt parle de cinq rôles (`docs/CONTEXT.md`, `README.md`, `CODEOWNERS`) ; aucun commit, journal `M6.md` ni ligne `CODEOWNERS` ne le concerne | Ajouter M6 à `docs/CONTEXT.md`, créer `docs/journal/M6.md` et une ligne `CODEOWNERS` ; faire confirmer la répartition par l'équipe |
| Format, date et durée de la soutenance | Absents | À indiquer |
| Source et licence de REHAB26 | L'adresse de l'enregistrement Zenodo est donnée dans `docs/INSTALLATION.md`, sans référence complète ni licence dans la documentation du projet ; `infra/README.md` demande de vérifier la licence, car le dépôt DagsHub public diffuse des tableaux par personne | Le rapport cite le jeu d'après sa page Zenodo [@Janosova2026a] (licence CC BY-NC 4.0, projet académique) ; confirmer que la diffusion de ces tableaux est compatible avec cette licence, sinon repasser le dépôt DagsHub en privé |
| Capture de la version en ligne | La documentation cite des fichiers `vercel-*.png` qui n'existent pas ; les 33 captures du dépôt proviennent du mode démonstration ou d'une API lancée en local | Réaliser une capture depuis l'adresse Vercel, avec des comptes créés par `app.create_user` |
| Documents en retard sur le code | C2 (routes non réalisées, lecture du programme absente) ; C3 (Supabase) ; `plan-tp-integrateur.md` (tâches M4.24 et M5.20 non cochées alors que leurs pull requests sont fusionnées) ; `espace-patient.md` (composants supprimés par la refonte) | Mettre à jour ces documents |
| Revue de fin de Sprint 3, plan du Sprint 4 et démonstration interne de J24 | `sprint-3.md` indique « à compléter à J24 » ; `sprint-4.md` n'existe pas (tâche M1.22) | Rédiger la revue et le plan du Sprint 4 |

Les deux premières lignes relèvent d'une simple omission, les suivantes d'un écart entre le dépôt et la réalité de l'équipe. La ligne consacrée à la licence appelle une vigilance particulière : elle conditionne la diffusion publique de résultats tirés du jeu de données, et le dépôt lui-même la signale comme non vérifiée.

Tableau : Mesures, validations et travaux non documentés ou non réalisés {#tab-annexe-manquants-mesures}

| Élément | Situation | Conséquence pour la lecture du rapport |
|---|---|---|
| Temps d'analyse d'une vidéo de 60 s et mémoire sur la VM (tâche M1.20) | Tâche non cochée ; rien dans la décision 0010. Mesure disponible : 46,6 s pour 30 s de vidéo en 720p, sur le PC d'Achraf (2 cœurs), sans vidéo annotée ni premier chargement du modèle | Les temps de réponse en ligne ne sont pas connus ; les 512 Mo prévus pour Prometheus et Grafana restent « à revoir » |
| Test utilisateur | Rôle attribué à Othmanno (M5) ; ni protocole, ni participants, ni résultats dans le dépôt ; la documentation du frontend renvoie à un test sur téléphone réel et avec lecteur d'écran « à faire » | Aucune conclusion d'utilisabilité n'est avancée |
| Expériences de la partie 11 du TP intégrateur (tâche M1.39) | Procédure décrite dans `docs/sprints/experiences-tp-partie-11.md` : neuf expériences (six dans la CI, trois sur Grafana). Cinq des six expériences de la CI ont été jouées le 21 décembre 2026 sur une demande de fusion d'essai jamais fusionnée (journal de M1) ; restent l'expérience sur la mise en forme, qui attend la tâche M1.36 (le contrôle `ruff format --check` est absent du job `lint` de `main`), et les expériences sur Grafana (deux sur la machine virtuelle, une facultative en local) | La capacité de la chaîne à bloquer une faute est démontrée pour cinq jobs ; elle ne l'est ni pour la mise en forme ni pour les alertes de surveillance |
| Résultat du test de charge de la CI | Aucun chiffre du run JMeter de GitHub n'est consigné ; essai local du 20 décembre : 90 requêtes, 0 erreur, P95 de 8 à 16 ms, avec le stub, sous SQLite | Ces durées ne mesurent pas l'IA |
| Relecture des messages de correction par un kinésithérapeute | Le champ `validated_by_kine` vaut `false` pour les dix codes | Aucun contenu n'est présenté comme validé cliniquement |
| Vidéos de l'équipe, tournées avec consentement | Non tournées ; remplacées par des vidéos libres de droits (décisions 0011 et 0012) ; pour le bras : 3 vidéos, 2 personnes, 15 répétitions, toutes `LOW_ABDUCTION` | Ces vidéos vérifient la chaîne complète, sans mesurer une précision |
| Évaluations de l'IA restantes | Évaluation finale du squat sur les personnes de test, republication du modèle du squat après la tâche M2.15, état de `arm-abduction-classifier` en version 2 (challenger) après le 20 décembre, reprise de `LIFTED_HEELS` (tâche M2.16) | Les résultats cités sont ceux consignés au dépôt |
| Fonctionnalités du Sprint 3 non livrées | Modèles chargés au démarrage (M4.15), vidéo annotée servie (M4.16, M5.14), gestion des comptes par l'administrateur (M4.17, M5.13), ajout d'un patient par l'interface (M5.15) | Elles sont présentées comme non réalisées |
| Conformité RGPD et données de santé | Aucun document ; consentement, effacement et export absents ; un compte n'est jamais supprimé | Aucune conformité n'est affirmée ; seules des données de démonstration sont concernées |
| Nombre de tests automatisés | Backend : 229 tests, lancés par défaut sous SQLite ; 199 puis 218 documentés sous PostgreSQL, les 229 non confirmés ; IA : 251 collectés quand OpenCV est absent, 289 sinon, 279 réussis d'après le journal | Chaque effectif est daté et son mode de comptage est précisé dans le corps du rapport |
| Éviction réelle de la VM Spot, montant du crédit Azure | Non confirmés | Le risque d'interruption est présenté comme possible, non comme constaté |

L'ensemble de ces lacunes ne remet pas en cause les résultats établis, mais il en précise la portée : Coach-Kine est un projet pédagogique de démonstration, dont l'IA a été évaluée sur cinq participants et dont aucun usage clinique n'a été validé.

# Sources internes du dépôt {.annex}

Les faits techniques du rapport proviennent presque tous de documents internes du dépôt, versionnés avec le code et datés par l'historique Git. Ils sont regroupés ici plutôt que dans la bibliographie, car ils ne constituent pas des références publiées : ils attestent de ce qui a été fait et décidé pendant le projet. Les références scientifiques et les documentations officielles figurent dans la bibliographie du rapport.

Tableau : Sources internes du dépôt Coach-Kine consultées, état au 21 décembre 2026 {#tab-annexe-sources}

| Source | Chemin | Contenu |
|---|---|---|
| Contexte du projet et règles des assistants IA | `docs/CONTEXT.md`, `AGENTS.md`, `.github/CODEOWNERS` | Périmètre, rôles, propriété des dossiers, règles de travail |
| Contrats d'interface | `docs/contrats/C1` à `C8`, `contracts/coach_contracts/` | Formats partagés, historique des révisions |
| Fiches de décision | `docs/decisions/0001` à `0016` | Contexte, choix et conséquences de chaque décision |
| Journaux des membres | `docs/journal/M1.md` à `M5.md` | Entrées datées : travail fait, décisions, contrats touchés, prochaine étape, part de l'assistant IA |
| Plans et revues de sprint | `docs/sprints/` | Tâches numérotées, dépendances, revues, plan du TP intégrateur, procédure des expériences de la partie 11 |
| Documentation par bloc | `ai/README.md`, `backend/README.md`, `frontend/docs/`, `infra/README.md` | Fonctionnement, installation, déploiement, surveillance |
| Installation et jeux de données | `docs/INSTALLATION.md` | Poste de travail, téléchargement de REHAB26 et du modèle de pose |
| Configuration | `.env.example`, `docker-compose.yml`, `infra/docker-compose.prod.yml`, `infra/Caddyfile` | Variables, services, exposition des ports |
| Chaîne d'intégration | `.github/workflows/ci.yml` | Jobs `lint`, `contracts`, `frontend`, `backend`, `ai`, `model`, `performance`, `sonarqube`, `journal`, `deploy` |
| Catalogues | `data/catalogs/squat.csv`, `data/catalogs/arm_abduction.csv` | Codes d'erreur et messages de correction |
