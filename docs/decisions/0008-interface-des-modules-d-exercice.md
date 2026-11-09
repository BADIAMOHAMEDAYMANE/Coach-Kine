# 0008 — Interface des modules d'exercice et contrôles communs de l'analyse

**Statut :** Acceptée · **Date :** 2026-11-09 · **Auteur :** M3, M2 · **Blocs concernés :** ai

## Contexte

`analyze()` (M3) appelle le module de chaque exercice : squat (M2) et bras (M3). Le squelette du projet ne
fixait que `fn(world, fps)`, sans dire qui charge le modèle entraîné, qui décide qu'il n'y a personne ou que
le corps est mal visible, ni si le module reçoit les points de l'image (le comptage du squat utilise la hauteur
des hanches dans l'image, M2.7).

## Décision

- Chaque module d'exercice expose `REQUIRED_POINTS`, les noms C8 des points dont il a besoin, et une fonction
  enregistrée par `@register` : `fn(world, image, fps, model=None) -> list[Repetition]`.
- `world` et `image` sont les tableaux bruts de `pose.extract()` (float32, (images, 33, 4), NaN sans personne) ;
  le module les nettoie lui-même (`toolkit.clean`), pour éviter un double nettoyage.
- `analyze()` fait le travail commun : contrôle de la vidéo, `pose.extract()`, NO_PERSON_DETECTED et
  LOW_VISIBILITY calculés sur `REQUIRED_POINTS`, appel du module, construction de l'`AnalysisResult`, et
  INTERNAL_ERROR pour toute erreur inattendue.
- `analyze()` chargera le modèle `<modèle>@production` (C8) et le passera en `model` au Sprint 3 ; d'ici là,
  `model=None` et `model_version` reste vide.
- Seuils (M3), fixés a priori et jamais réglés sur nos vidéos de test : personne absente sur plus de 50 % des
  images → NO_PERSON_DETECTED ; sur les images avec personne, moins de 50 % où tous les points utiles ont une
  visibilité ≥ 0,5 (le seuil de `toolkit.clean`) → LOW_VISIBILITY. Pour comparaison, REHAB26 compte 1,2 %
  d'images sans personne et une visibilité moyenne de 0,91.

## Alternatives écartées

- Chaque module décide seul NO_PERSON_DETECTED et LOW_VISIBILITY : deux règles différentes pour le patient
  selon l'exercice.
- `analyze()` nettoie les points avant d'appeler le module : double nettoyage, et le module ne choisit plus
  ses paramètres.
- Chaque module charge lui-même son modèle : l'accès à MLflow serait écrit deux fois.

## Conséquences

- M2 (PR #13, squat) et M3 (M3.4, bras) adaptent leur module ; un test par module vérifie la signature.
- La vidéo doit montrer tous les points utiles : pour le bras, la tête et les hanches aussi (consignes de
  cadrage, M5).
- Les seuils seront vérifiés sur REHAB26 quand le jeu sera sur le poste de M3 (M3.7), jamais sur nos vidéos
  de test.
