Titre : M1 - Clôture du Sprint 2 (revue préparée) et proposition du Sprint 3

## Quoi et pourquoi

Prépare la clôture du Sprint 2 et le lancement du Sprint 3. La revue de fin de sprint est rédigée ; ses lignes ⏳ (démo
de J18, M1.16, alerte SonarQube) seront complétées après J18. `sprint-3.md` est une **proposition** à valider ensemble
à la réunion de lancement de J19.

## Ce qui a changé

- **`docs/sprints/sprint-2.md`** :
  - **M4.14** ajoutée : commande de création de comptes, nécessaire pour `DEMO_MODE=0` en ligne ; elle bloque M1.16.
  - **M2.14** ajoutée et cochée : vidéo annotée, livrée par la #57 mais absente du plan.
  - **Revue de fin de sprint** préparée : livré par bloc, tests sur `main`, critères de fin, réserves, à améliorer.
- **`docs/sprints/sprint-3.md`** (nouveau) : reste du Sprint 2 (M4.14, M1.16, M5.12, M1.9), tâches proposées pour
  chacun (`AI_MODE=local` en ligne, vidéo annotée de bout en bout, `/admin/users`, seuils du squat), dépendances et
  critère de fin.
- **`.github/CODEOWNERS`**, **`docs/contrats/README.md`**, **`docs/sprints/README.md`** (M1.30) : sur ce dépôt privé
  d'un compte gratuit, GitHub n'applique pas `CODEOWNERS`. Il ne demande aucune relecture et n'impose aucune
  approbation, et c'est ainsi que la #88 a été fusionnée sans approbation. L'auteur d'une PR ajoute lui-même les
  relecteurs.
- **`docs/journal/M1.md`** : entrée de clôture.

## Tests

Documentation et `CODEOWNERS` seulement, aucun code. Les chiffres de la revue viennent de la CI de `main` du
2026-12-13 : 199 tests pour le backend, 224 pour le bloc IA, 20 pour les contrats.

## Pour l'équipe

- **Tous** : relire `docs/sprints/sprint-3.md` avant J19. Les tâches et identifiants sont provisoires : proposez les
  vôtres.
- **Tous** : relire la #88 après coup (C1, C4, décisions 0011 et 0012). M1.15 et M1.17 sont cochées sous réserve de
  votre accord.
- **Tous** : pour une PR « contrat », ajoutez vous-mêmes les relecteurs (GitHub ne le fait pas).
- **M4** : M4.14 bloque la mise en ligne de J18.

## Vérifications

- [x] Je n'ai modifié que mes propres dossiers (voir `.github/CODEOWNERS`) : `.github/`, `docs/`
- [x] J'ai ajouté une entrée dans `docs/journal/M1.md`
- [x] Les tests passent en local (`pytest`) et `ruff check .` ne signale rien : aucun code modifié
- [ ] Aucune nouvelle alerte SonarQube Cloud sur la PR (ou alerte acceptée avec un commentaire, décision 0009)
- [x] Contrat modifié ? Non (`docs/contrats/README.md` : règle de relecture précisée, aucun contrat changé)
- [x] Décision structurante ? Non
