Titre : M1.16 - Premier déploiement : Vercel branché sur l'API de la VM, sans comptes de démo

## Quoi et pourquoi

Mise en ligne complète, faite le 2026-12-14 : `https://coach-kine.vercel.app` appelle l'API de la VM en HTTPS
(`AI_MODE=stub`, `DEMO_MODE=0`, comptes réels). Cette PR consigne la procédure suivie, ajoute à `check.sh` le contrôle
des comptes en ligne et met à jour les sprints et le journal.

## Ce qui a changé

- **`infra/vm/check.sh`** : section « Comptes ». Elle donne des nombres, jamais d'e-mail.
  - Échec si des comptes `@demo.local` restent alors que `DEMO_MODE` n'est pas `1`.
  - Point d'attention s'il n'y a ni admin ni kiné actif avec mot de passe.
  - Point d'attention si des patients n'ont pas de mot de passe.
- **`infra/README.md`** : nouvelle section « Mise en ligne (M1.16) ».
  - Procédure : CORS, sauvegarde, `DEMO_MODE=0` avec base et vidéos de test vidées, comptes, contrôle, Vercel.
  - Retour arrière et ce qu'il faut savoir.
  - Contournement tant que l'espace kiné ne sait pas ajouter un patient (page `/docs` de l'API).
  - Variables Vercel à jour : `NEXT_PUBLIC_MOCK` à `0` en Production et `1` en Preview, type « Config ».
- **`docs/sprints/sprint-2.md`** : M1.16 et M5.12 cochées, M5.12 sous réserve (vérifications en ligne faites par M1,
  pas encore par M5). Revue du Sprint 2 mise à jour.
- **`docs/sprints/sprint-3.md`** : M1.16 et M5.12 cochées. Proposition de M5.15 (ajouter un patient depuis l'espace
  kiné). Nouveau point à décider à J19 : comment les patients reçoivent leur mot de passe en ligne.
- **`docs/journal/M1.md`** : entrée M1.16, avec les incidents de la mise en ligne.

## Tests

- `check.sh`, section « Comptes » : essayée en local sur PostgreSQL 16 dans 5 états (tables absentes, comptes de démo
  avec `DEMO_MODE` à `1` puis à `0`, base vide, comptes réels avec un patient sans mot de passe) ; `bash -n` OK.
- En ligne, avant la bascule : `smoke-api.mjs` avec l'origine Vercel, 20/20.
- En ligne, après la bascule :
  - services sains, « Base OK », « Stockage OK » ;
  - côté site, plus de bandeau démo, aucun `@demo.local`, adresse HTTPS de la VM dans le code servi, CORS accepté ;
  - parcours complet fait par M1 : admin, kiné, patient de test, programme, vidéo analysée, commentaire,
    statistiques.
- Après la fusion : `sudo infra/vm/check.sh` sur la VM (la section « Comptes » n'y arrive qu'avec cette PR).

## Vérifications

- [x] Je n'ai modifié que mes propres dossiers (voir `.github/CODEOWNERS`)
- [x] J'ai ajouté une entrée dans `docs/journal/Mx.md`
- [x] Les tests passent en local (`pytest`) et `ruff check .` ne signale rien (aucun fichier Python modifié)
- [ ] Aucune nouvelle alerte SonarQube Cloud sur la PR (ou alerte acceptée avec un commentaire, décision 0009)
- [x] Contrat modifié ? Non
- [x] Décision structurante ? Non : exploitation de la VM, décrite dans `infra/README.md`

## Pour les autres

- **Tous** : le site public est `https://coach-kine.vercel.app`, jamais l'adresse ouverte par le bouton **Visit** de
  Vercel (CORS refusé). Il n'y a plus de comptes de démo en ligne : demander un compte à M1.
- **M5** : M5.15 est proposée au Sprint 3. Refaire les vérifications de `frontend/docs/deploiement-vercel.md` pour
  lever la réserve sur M5.12.
- **M4** : l'API en ligne tourne en `DEMO_MODE=0`. Le mot de passe des patients est donné par M1 avec
  `app.create_user`.
