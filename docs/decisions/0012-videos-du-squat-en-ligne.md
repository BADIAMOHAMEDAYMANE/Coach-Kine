# 0012 — Vidéos réelles du squat : vidéos libres de droits en attendant celles de l'équipe

**Statut :** Acceptée
**Date :** 2026-11-17 · **Auteur :** M2 · **Blocs concernés :** ai

## Contexte

Le cahier des charges (§ 6) prévoit des vidéos de l'équipe pour la calibration (réglage des seuils sur vidéos
réelles) et le test final, jamais pour l'entraînement (tâche M2.9 du Sprint 1). L'équipe ne tourne pas ces vidéos pour
l'instant. Pour le bras, la décision 0011 (M3) les remplace par des vidéos libres de droits trouvées en ligne et
propose que le squat fasse de même.

## Décision

- Même règle que la décision 0011, appliquée au squat : en attendant les vidéos de l'équipe, les vidéos réelles de
  calibration et de test du squat sont des vidéos Pexels (utilisation et modification permises, sans attribution
  obligatoire). Vérité terrain : `data/ground_truth/squat.csv`, même format que le bras.
- Jamais pour l'entraînement (REHAB26 reste le seul jeu d'entraînement) ; séparées par personne ; une seule personne
  en calibration, les autres en test ; les résultats du module sur les vidéos de test restent cachés jusqu'à
  l'évaluation finale.
- Vidéos hors du dépôt (`datasets/videos_test/squat/`) ; vidéo d'origine téléchargée en 720p dans `sources/`, puis
  coupée pour commencer et finir debout. Répétitions comptées en regardant la vidéo, jamais avec le module.
- Contrôle de qualité avec les seuils du module squat (M2.8, réglés sur REHAB26) : rien n'est réglé sur ces vidéos.
  Une vidéo qui échoue est écartée, pas corrigée. L'angle de vue n'écarte pas de vidéo : le module squat juge un
  squat de profil, sans les erreurs latérales.
- Le code commun au squat et au bras est dans `ai/core/real_videos.py` (M2 et M3) ; chaque exercice garde ses propres
  contrôles dans `ai/training/<exercice>/real_videos.py`.

## Alternatives écartées

- Attendre les vidéos de l'équipe : aucune vérification sur de vraies vidéos avant le Sprint 3.
- Vidéos de plateformes comme YouTube : licences incompatibles.
- Un outil de contrôle séparé pour le squat, copié de celui du bras : deux copies de la même logique à maintenir.

## Conséquences

- Premier jeu (M2.9) : 4 vidéos de 4 personnes, 17 squats, tous corrects (squats sans charge, profonds, genoux dans
  l'axe, talons au sol). p1 en calibration (1 vidéo de face, 5 squats) ; p2 à p4 en test (12 squats, de face, de
  biais et presque de profil). Les vidéos en ligne montrent des squats bien faits : ce jeu mesure le comptage et les
  fausses alertes ; la détection des erreurs reste mesurée sur REHAB26. Le rapport le dira.
- Une cinquième vidéo (`pexels_8402111`) a été écartée par le contrôle : entre deux squats, la personne se redresse
  moins qu'au départ et la profondeur ne repasse pas sous le seuil « debout » (DEPTH_LOW).
- Premier constat de calibration (p1) : 5 squats comptés sur 5, mais la règle `LIFTED_HEELS` se déclenche sur les 5
  alors que les talons restent au sol. À reprendre au Sprint 3 (réglage sur la calibration).
- Acceptée par M1 le 2026-12-13 (M1.17), avec les lignes de `.github/CODEOWNERS` ajoutées par M2.9
  (`ai/core/real_videos.py` pour M2 et M3, `data/ground_truth/squat.csv` pour M2).
