# 1. Méthode et constat d'ensemble

Cette analyse porte sur les 49 pages de la première version du rapport (`Rapport-Coach-Kine.pdf`, 10 169 mots extraits du PDF) et la confronte au rapport de référence SafeInvestAI (113 pages, environ 33 400 mots). Les numéros de page sont ceux du PDF de la première version. Chaque constat est suivi de la modification retenue dans la nouvelle version.

**Constat d'ensemble.** La première version est exacte sur les faits, mais elle se lit comme une documentation technique condensée plutôt que comme un rapport de Master. Elle comporte seize chapitres très courts (de 214 à 991 mots, hors le chapitre de répartition des rôles qui en compte 2 092), contre huit chapitres de 3 000 à 6 000 mots dans le rapport de référence. Elle ne contient ni état de l'art, ni explication scientifique des notions mises en œuvre (estimation de pose, angles articulaires, forêt aléatoire, validation par participant), ni extrait de code, et sa bibliographie se réduit à des fichiers internes et à des adresses de documentation non vérifiées. Les tableaux y portent la majorité du discours : 21 tableaux pour 10 000 mots, la plupart sans commentaire rédigé.

| Indicateur | Première version | Rapport de référence | Objectif de la révision |
|---|---|---|---|
| Mots (hors annexes) | environ 10 000 | environ 33 400 | environ 38 000 à 42 000 |
| Chapitres | 16, très courts | 5 chapitres + introduction et conclusion | 8 chapitres + introduction et conclusion |
| État de l'art | absent | chapitre de 14 pages | chapitre dédié et référencé |
| Extraits de code | 0 | présents | une dizaine, commentés |
| Références scientifiques | 0 | plus de 30 | références vérifiées une à une |
| Liste des figures et des tableaux, glossaire, abréviations | absents | présents | présents |

# 2. Passages insuffisamment développés

| Chapitre (page) | Problème | Modification retenue |
|---|---|---|
| 1. Introduction générale (p. 7) | 319 mots : présente le projet sans situer le domaine ni annoncer un plan argumenté | Introduction réécrite : contexte, problème, démarche, contributions, plan |
| 2. Contexte et problématique (p. 8) | 273 mots : une rééducation « répétée seul » est affirmée sans explication de la kinésithérapie, du suivi à distance ni de l'adhésion des patients ; aucune analyse des méthodes traditionnelles ni des solutions existantes | Chapitre 1 développé : domaine, méthodes traditionnelles (séances, carnet, vidéo), télérééducation, solutions existantes, limites, problématique scientifique et technique |
| 3. Objectifs (p. 9) | Objectifs en liste de puces, sans lien avec une démarche | Objectifs reformulés en paragraphes et rattachés à la problématique |
| 5. Technologies (p. 12-13) | 433 mots : un seul tableau de 16 lignes ; les choix sont donnés en une demi-ligne | Chapitre 4 : chaque technologie est présentée, son usage dans le projet est décrit, les alternatives écartées sont discutées |
| 7. UML (p. 17-22) | 566 mots pour 8 figures : une à deux phrases par diagramme | Pour chaque diagramme : objectif, éléments, fonctionnement, importance |
| 9. Implémentation (p. 31-33) | 991 mots pour tout le code, sans aucun extrait | Chapitre 5 : extraits de code commentés, pipeline expliqué étape par étape |
| 11. Difficultés (p. 39-40) | Un tableau de dates et de problèmes | Chapitre 8 : difficultés argumentées (problème, solutions envisagées, solution retenue, limite persistante) |
| 12. Tests (p. 41-42) | 569 mots, deux tableaux ; types de tests non distingués | Chapitre 7 : tests unitaires, d'intégration, fonctionnels, de performance, de sécurité, évaluation des modèles |
| 15. Conclusion (p. 46) | 214 mots, sans bilan critique | Conclusion générale reprenant objectifs, résultats, apports, limites, perspectives |

# 3. Répétitions et formulations artificielles

| Chapitre (page) | Constat | Modification |
|---|---|---|
| 8. Fonctionnalités (p. 23-30) et 13. Résultats (p. 43-44) | Les mêmes réalisations sont énumérées trois fois : au chapitre des fonctionnalités, de l'implémentation et des résultats | Chaque réalisation est décrite une seule fois (chapitre 5) et rappelée brièvement en conclusion |
| 1 à 3 (p. 7-9) et 15 (p. 46) | Les formules « périmètre volontairement étroit » et « contrats figés » reviennent en tête de nombreux chapitres | Reformulées ; le périmètre est expliqué une fois dans le chapitre 1 |
| 10. Répartition (p. 34-38) | Chaque membre est décrit avec la même grille : fichiers, rôle, livrable, « À savoir » | Présentation rédigée en paragraphes, adaptée à chaque rôle |
| Ensemble | Phrases courtes juxtaposées, parfois sans verbe (« Rôle : … ; périmètre : … ») | Paragraphes argumentés avec transitions |

# 4. Passages qui ressemblent à des consignes ou à des notes de préparation

| Chapitre (page) | Passage | Modification |
|---|---|---|
| 10. Répartition (p. 36, 37, 38) | Lignes « À savoir expliquer » dans les tableaux par membre : consignes de préparation à la soutenance, sans place dans un rapport | Supprimées |
| 10. Répartition (p. 36 à 38) | Lignes « Tâches à reprendre » et « Livrables » en grille identique pour chaque membre | Remplacées par des paragraphes sur les responsabilités, les livrables et les interactions |
| 7 (p. 11), 10 (p. 34), 44 | Encadrés « Note de méthode », « Limite à ne pas masquer », « Lecture prudente » : ton d'avertissement adressé à l'équipe | Les réserves sont intégrées au texte (chapitre 6 pour les contributions, chapitre 7 pour les limites) |
| 1 (p. 1), 6 (p. 6), 34 | Mentions « à compléter » adressées aux membres | Conservées uniquement pour les informations réellement absentes du dépôt (noms complets, encadrant), regroupées sur une page de renseignements en annexe |
| 16 (p. 47) | « Adresses non rouvertes à la rédaction : à vérifier avant le dépôt » | Références vérifiées ; les adresses sont accompagnées de la date de consultation |

# 5. Parties qui relèvent de la documentation technique

| Chapitre (page) | Constat | Modification |
|---|---|---|
| 5 (p. 12-13), 9 (p. 31-33) | Noms de fichiers et de fonctions cités comme dans un README (`ai/core/pose.py`, `check_models.py`…) sans que le principe soit expliqué | Le principe est expliqué d'abord, le fichier est cité ensuite entre parenthèses |
| 12 (p. 41-42) | Liste de commandes et de seuils (≥ 80 %, P95 ≤ 500 ms) sans discussion de leur signification | Chaque indicateur est défini, son choix justifié, et son résultat commenté |
| 10 (p. 34-35) | Tableau de frontière M1 / M6 écrit comme un règlement intérieur | Déplacé dans un paragraphe d'organisation, avec les raisons de la séparation |
| 7 (p. 17-22) | Diagrammes reproduits avec une légende d'une ligne | Texte d'introduction et de commentaire autour de chaque diagramme |

# 6. Tableaux à transformer en explications rédigées

| Chapitre (page) | Tableau | Traitement |
|---|---|---|
| 5 (p. 12-13) | Technologies : 16 lignes d'une phrase chacune | Conservé comme synthèse (chapitre 4, fin), mais précédé de sections rédigées pour chaque technologie |
| 10 (p. 35-38) | Sept tableaux de responsabilités | Un tableau récapitulatif conservé ; chaque membre décrit en paragraphes |
| 11 (p. 39-40) | Tableau des difficultés par date | Remplacé par des paragraphes thématiques ; la chronologie passe en annexe |
| 13 (p. 43-44) | Tableaux de résultats sans analyse | Résultats commentés en prose, avec une figure comparative pour les métriques |
| 4 (p. 10-11) | Besoins fonctionnels et non fonctionnels : 25 lignes | Conservés en tableau (c'est leur place) mais introduits et commentés ; l'état de réalisation est discuté dans le texte |

# 7. Informations manquantes pour comprendre le projet

| Manque | Où l'ajouter |
|---|---|
| Notion de kinésithérapie, de rééducation, d'adhésion aux exercices | Chapitre 1 |
| Principe de l'estimation de pose, de MediaPipe Pose, des angles articulaires, du comptage de répétitions, de la classification des erreurs | Chapitre 2 |
| Pourquoi la forêt aléatoire, pourquoi le F1 macro, pourquoi la validation par participant | Chapitre 2 et chapitre 5 |
| Description du jeu de données REHAB26 (participants, exercices, caméras, étiquettes) | Chapitres 2, 5 et 7 |
| Méthodologie de conduite du projet (sprints, journaux, décisions, revues) | Chapitre 1 |
| Choix de la forme du retour au patient (codes d'erreur et messages d'un catalogue) | Chapitres 3 et 5 |
| Mesure de la qualité du comptage (écart d'une répétition) | Chapitre 7 |
| Glossaire, liste des abréviations, liste des figures et des tableaux | Pages liminaires |

# 8. Incohérences entre les chapitres

| Constat | Pages | Traitement |
|---|---|---|
| Les effectifs de tests de l'IA sont donnés sous forme de fourchette (« de 251 à 289 », 279 réussis) sans présentation unifiée des modes de comptage | 41 | Chaque chiffre est daté et son mode de comptage est précisé (chapitre 7) |
| Le nombre de tests de l'IA varie (251, 274, 279, 289, environ 290) selon les passages et les méthodes de comptage | 41, 42 | Une seule présentation : chaque chiffre est daté et son mode de comptage est précisé |
| Le rôle de M5 est qualifié de « frontend et test utilisateur », mais le test utilisateur n'est pas documenté | 37, 42 | Le rapport présente M5 comme responsable du frontend et signale que le test utilisateur n'est pas documenté |
| M6 est présenté dans le tableau des rôles comme propriétaire de jobs de CI construits avant son arrivée | 34, 38 | Distinction explicite entre responsabilité reprise et contribution réalisée |
| L'écart entre l'objectif (F1 > 0,80) et le résultat (0,43 à 0,44) est constaté (p. 9, 43, 46) mais jamais analysé : taille du jeu de données, validation par participant, matrice des erreurs | 9, 43, 46 | Analyse développée au chapitre 7 et reprise en conclusion |

# 9. Références bibliographiques incomplètes

| Constat | Modification |
|---|---|
| Aucune référence scientifique (pas de MediaPipe/BlazePose, ni de Random Forest, ni de validation croisée) | Bibliographie scientifique vérifiée, citée par numéros dans le texte |
| REHAB26 : référence « à compléter » | Recherche de la source ; si elle reste introuvable, le rapport l'écrit explicitement |
| Webographie « non rouverte » | Adresses vérifiées avec date de consultation |
| Sources internes présentées comme bibliographie | Déplacées en annexe « Sources internes du dépôt » |

# 10. Captures d'écran et diagrammes manquants

| Manque | Traitement |
|---|---|
| Seules sept captures sont intégrées alors que le dépôt en contient 33 | Sélection élargie, chaque capture accompagnée d'un titre et d'un commentaire |
| Aucune capture de l'application en ligne (Vercel) : le dépôt n'en contient pas | Signalé dans le texte ; aucune capture inventée |
| Aucun diagramme d'états (cycle de vie d'une vidéo), ni de topologie des 33 points MediaPipe, ni de schéma des angles | Figures ajoutées à partir du code et de la documentation |
| Aucune figure de résultats (comparaison des modèles) | Graphique construit à partir des seules valeurs du dépôt |
| Aucune planification (calendrier des sprints) | Figure construite à partir des plans de sprint |
