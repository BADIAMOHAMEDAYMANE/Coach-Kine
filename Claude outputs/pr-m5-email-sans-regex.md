Titre : M5 — Vérification de l'e-mail sans expression régulière (alerte de sécurité SonarQube ; préparée par M1, relecture M5)

## Quoi et pourquoi

SonarQube Cloud refuse la PR #102 (« Security Rating on New Code » à C) à cause de `EMAIL_PATTERN` dans
`frontend/src/lib/auth.ts` : sur une saisie longue pleine de points, le temps de `^[^@\s]+@[^@\s]+\.[^@\s]+$` croît
comme le carré de la longueur (retours arrière). La fonction `isEmail` applique exactement la même règle (un seul @,
aucun espace, un point dans le domaine avec au moins un caractère avant et après), en un temps proportionnel à la
longueur.

**À fusionner avant la PR #102**, puis relancer l'analyse de #102.

## Vérifications

- [x] Je n'ai modifié que mes propres dossiers (voir `.github/CODEOWNERS`) : `frontend/` (M5), plus le journal de M5
- [x] J'ai ajouté une entrée dans `docs/journal/Mx.md` : `docs/journal/M5.md`, 2026-12-20
- [x] Les tests passent en local : `auth.test.ts` (35 tests, dont 18 cas pour `isEmail` et un test de durée) ;
      `typecheck` et `lint` sans alerte
- [x] Mêmes réponses que l'ancienne expression sur les 349 525 chaînes de 0 à 9 caractères ; saisie piégée de
      40 000 caractères : 1,3 s avant, 0,01 ms après
- [x] Contrat modifié ? Non : même règle que `EMAIL_PATTERN` de C2
- [x] Décision structurante ? Non
