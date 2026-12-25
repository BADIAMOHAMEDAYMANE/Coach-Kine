# Glossaire

| Terme | Définition retenue dans ce rapport |
|---|---|
| Adhésion thérapeutique | Degré auquel un patient suit les consignes de son thérapeute, en particulier la réalisation régulière des exercices prescrits |
| Angle articulaire | Angle formé au niveau d’une articulation par les deux segments osseux qui lui sont rattachés ; il est calculé ici à partir de trois points du squelette (par exemple hanche, genou, cheville) |
| Champion / challenger | Règle de promotion d’un modèle : un nouveau modèle (challenger) ne remplace le modèle en production (champion) que s’il le dépasse selon des critères chiffrés fixés à l’avance |
| Code d’erreur | Identifiant stable d’un défaut d’exécution (par exemple `LIFTED_HEELS`) produit par l’IA ; le texte affiché au patient est tiré d’un catalogue indexé par ces codes |
| Contrat d’interface | Spécification écrite et testée du format d’échange entre deux blocs du système (contrats C1 à C8), figée au deuxième jour du projet et modifiable seulement par une demande de fusion validée |
| Forêt aléatoire | Modèle d’apprentissage supervisé qui combine un grand nombre d’arbres de décision entraînés sur des échantillons différents des données et dont les prédictions sont agrégées |
| Fuite de données | Passage, dans l’ensemble d’évaluation, d’une information provenant de l’ensemble d’entraînement (par exemple des répétitions d’une même personne), qui rend le score mesuré trop optimiste |
| F1 macro | Moyenne, sans pondération, des scores F1 calculés séparément pour chaque classe ; elle donne le même poids aux erreurs rares et aux erreurs fréquentes |
| Point clé (*landmark*) | Position estimée d’une articulation ou d’un repère du corps (nez, épaule, genou…) dans une image ; MediaPipe Pose en fournit 33 |
| Monolithe modulaire | Architecture dans laquelle l’application est déployée comme un seul processus mais organisée en modules aux interfaces explicites |
| NaN | Valeur numérique « non définie » ; elle représente ici l’absence de mesure (aucune personne détectée) et ne doit jamais être remplacée par zéro |
| Pipeline | Chaîne ordonnée de traitements dans laquelle la sortie de chaque étape alimente la suivante |
| Quality Gate | Ensemble de seuils que le code nouveau doit respecter pour qu’une analyse SonarQube soit déclarée réussie |
| Répétition | Une exécution complète d’un mouvement (par exemple descendre puis remonter pour un squat) ; c’est l’unité sur laquelle le comptage et la classification sont réalisés |
| Repli (*fallback*) | Comportement de remplacement lorsqu’un composant est indisponible ; ici, le retour aux règles lorsque le modèle d’apprentissage ne peut pas être chargé |
| Stub | Simulation d’un composant non encore livré, qui renvoie un exemple officiel de résultat et permet aux autres blocs de progresser en parallèle |
| Validation croisée par participant | Méthode d’évaluation dans laquelle toutes les données d’une même personne sont placées soit dans l’entraînement, soit dans le test, afin de mesurer la capacité du modèle à généraliser à une personne inconnue |
| Visibilité | Estimation, comprise entre 0 et 1, de la probabilité qu’un point clé soit effectivement visible dans l’image |
