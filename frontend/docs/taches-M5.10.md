# Tâche M5.10 — Espace kiné : commentaires et programme du patient (Sprint 2)

| | |
|---|---|
| Branche | `m5/M5.10-commentaires-programme` |
| Dépend de | M5.9 ; M4.11 (routes commentaires et programmes, **pas encore livrées** : mode mock) |
| Débloque | — (M5.11 : vérification sur l'API réelle) |
| Périmètre | le kiné commente une vidéo et définit le programme de son patient ; le patient voit les deux. Hors périmètre : ajout de patient, modification ou suppression de commentaire (aucune route), espace admin |

Détail fonctionnel : [espace-kine.md](espace-kine.md) (sections « Commentaires » et « Programme ») et
[espace-patient.md](espace-patient.md) (« Mon programme »). Obstacles : n° 22 à 25 de
[obstacles-et-decisions.md](obstacles-et-decisions.md).

## Fait

- **Client** : `api.getMyProgram` (`GET /me/program`), `api.updatePatientProgram` (`PUT /kine/patients/{id}/program`),
  `api.getPatientProgram` (programme actuel côté kiné, sans route dans C2 v1.0 : mock = programme du mock, réel =
  dernier `PUT` de l'onglet, sinon `unknown`) ; `api.addComment` branché sur l'interface.
- **Bornes du contrat** : lues dans `contracts/schemas/` par `scripts/sync-contracts.mjs`
  (`src/mocks/contract-limits.json`) → `lib/contract-limits.ts` ; aucun nombre recopié.
- **Commentaires** : `CommentForm` (texte obligatoire, espaces seuls refusés, compteur sur 2000, Ctrl/Cmd + Entrée,
  bouton désactivé pendant l'envoi, texte conservé en cas d'échec) sur la page du résultat (ajout immédiat à la
  liste) et dans la carte « Commenter la séance du … » de la fiche patient ; `CommentList` signe « Kiné Démo (vous) »
  côté kiné.
- **Programme** : `ProgramEditor` sur la fiche patient (une ligne par exercice, bornes du contrat, messages à côté
  du champ, focus sur l'erreur, « Mis à jour le … », « Annuler les modifications ») ; `LeaveGuard` avertit avant de
  quitter la page avec des modifications non enregistrées.
- **Patient** : carte « Mon programme » sur `/patient` (absente jusqu'ici) ; lien « Filmer cet exercice » qui
  présélectionne l'exercice sur `/patient/upload?exercise=…`.
- **Mock** : commentaires et programmes conservés dans le `sessionStorage` de l'onglet (`mock/state.ts`,
  `mock/tab-store.ts`), mêmes droits et erreurs que l'API (401, 403, 422, 404), programmes de `seed.json` au format
  `Program`.
- **Tests** : 20 nouveaux (`api-mock.test.ts` : commentaire valide, vide, trop long, droits, vidéo en cours ;
  programme lu, remplacé, liste vide, 5 valeurs hors bornes, droits ; `program.test.ts` : bornes, validation,
  brouillon, messages).

## Critères vérifiés

| Critère | Résultat |
|---|---|
| `npm run gen:types` sans différence ; `typecheck`, `lint`, `build` | au vert |
| `npm test` | 112 tests (92 avant) |
| Parcours en mock, build de production, Chromium : kiné → patient 1 → vidéo terminée → commentaire vide refusé, 2001 caractères refusé, valide accepté, Ctrl + Entrée → programme hors bornes refusé, enregistrement valide → avertissement en quittant → patient 1 voit commentaire et programme → patient 2 ne voit rien → admin renvoyé | 44 / 44 contrôles |
| 360 px : une colonne, boutons pleine largeur, cibles ≥ 44 px, pas de défilement horizontal | OK |
| Audit de 9 pages (patient, kiné, admin) à 360, 390, 768, 1024 et 1280 px | aucun problème |
| Espace patient et espace kiné en lecture (M5.6, M5.7, M5.9) | inchangés (audit et parcours) |
| Seuls `frontend/` et `docs/journal/M5.md` modifiés ; `package.json` et `package-lock.json` inchangés | OK |

## Fichiers principaux

`src/components/video/{CommentForm,CommentList,VideoDetailView}.tsx`,
`src/components/kine/{ProgramEditor,SessionCommentCard,PatientVideosPanel,KineVideoPage}.tsx`,
`src/components/patient/MyProgram.tsx`, `src/components/ui/LeaveGuard.tsx`,
`src/lib/{comments,program,contract-limits}.ts` et `program.test.ts`, `src/lib/api*.ts`,
`src/lib/mock/{api-mock,data,state,tab-store}.ts` et `api-mock.test.ts`, `scripts/sync-contracts.mjs`,
`docs/captures/{kine-commentaire,kine-programme,patient-programme}-*.png`.

## Reste pour la suite

- **M5.11** : vérifier commentaires et programme sur l'API réelle dès que M4.11 est fusionné (codes d'erreur,
  `GET /me/program` sans programme supposé `NOT_FOUND`).
- Si M4 ajoute `GET /kine/patients/{id}/program` (C2 v1.1, proposition dans l'obstacle 22) : remplacer
  `getPatientProgram` dans `lib/api-http.ts` ; plus d'avertissement « programme illisible ».
- Ajout d'un patient (`POST /kine/patients`) : pas encore planifié côté M5 (mot de passe des patients créés par le
  kiné à trancher dans C2).
