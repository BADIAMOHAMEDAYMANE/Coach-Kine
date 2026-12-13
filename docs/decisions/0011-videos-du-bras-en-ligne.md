# 0011 — Vidéos réelles du bras : vidéos libres de droits en attendant celles de l'équipe

**Statut :** Acceptée
**Date :** 2026-11-16 · **Auteur :** M3 · **Blocs concernés :** ai

## Contexte

Le cahier des charges (§ 6) prévoit des vidéos de l'équipe pour les deux exercices, avec consentement, séparées par
personne : une personne pour la calibration (réglage des seuils sur vidéos réelles), les autres pour le test final,
jamais pour l'entraînement (tâches M2.9 et M3.9 du Sprint 1). L'équipe ne tourne pas ces vidéos pour l'instant ; elles
pourront venir plus tard. Sans vidéos réelles, le module du bras n'est vérifié que sur les squelettes de REHAB26. Le
cahier des charges demande une fiche de décision pour tout autre jeu de données, et aucun nouveau jeu après J10.

## Décision

- Pour le bras, les vidéos réelles de calibration et de test sont, en attendant celles de l'équipe, des vidéos libres
  de droits trouvées en ligne (Pexels : utilisation et modification permises, sans attribution obligatoire). Leur
  vérité terrain est dans `data/ground_truth/arm_abduction.csv` : personne, groupe, répétitions comptées image par
  image, erreur, page d'origine et extrait gardé.
- Mêmes règles que pour les vidéos de l'équipe : jamais pour l'entraînement (REHAB26 reste le seul jeu
  d'entraînement) ; séparées par personne ; une seule personne en calibration, les autres en test ; les vidéos de test
  ne servent jamais au réglage, et l'outil de contrôle n'en montre pas les résultats avant l'évaluation finale.
- Les vidéos restent hors du dépôt (`datasets/videos_test/`) : téléchargées telles quelles dans `sources/`, puis
  coupées pour commencer et finir bras au repos, comme une vidéo de patient. La vérité terrain suffit à les refaire.
- Ce n'est pas un jeu d'entraînement de plus, mais le jeu de test prévu, venu d'une autre source ; les vidéos de
  l'équipe s'y ajouteront avec la source « équipe ».

## Alternatives écartées

- Attendre les vidéos de l'équipe : aucune vérification sur de vraies vidéos avant le Sprint 3.
- Prendre des vidéos de plateformes comme YouTube : licences incompatibles.
- Se contenter de REHAB26 : les squelettes y sont déjà extraits ; la chaîne complète (vidéo, MediaPipe, module) ne
  serait jamais essayée sur des personnes inconnues.

## Conséquences

- Premier jeu (M3.9) : 3 vidéos de 2 personnes (une en calibration avec 2 vidéos, une en test), 15 répétitions,
  toutes des élévations latérales avec haltères arrêtées vers l'horizontale (LOW_ABDUCTION) : les vidéos en ligne
  montrent surtout des mouvements de salle de sport. Une quatrième, filmée du côté gauche de la personne (−18°), a été
  écartée par le contrôle de qualité. Ce jeu mesure le comptage et la détection de LOW_ABDUCTION sur de vraies
  vidéos ; les autres erreurs et les fausses alertes restent mesurées sur REHAB26. Le rapport le dira.
- Cadrage et lumière ne sont pas choisis : chaque vidéo passe le contrôle de qualité de
  `ai/training/arm_abduction/real_videos.py` ; celles qui échouent sont écartées, pas corrigées.
- M2 peut faire de même pour le squat (`data/ground_truth/squat.csv`, même format).
- Acceptée par M1 le 2026-12-13 (M1.17). `data/ground_truth/arm_abduction.csv` n'avait pas de ligne dans
  `.github/CODEOWNERS` (il revenait à M1 par défaut) : ligne ajoutée pour M3, comme `squat.csv` pour M2.
