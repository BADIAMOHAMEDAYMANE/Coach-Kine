# Tâche M5.9 — Espace kiné : liste des patients, leurs vidéos et leurs résultats (Sprint 2)

| | |
|---|---|
| Branche | `m5/M5.9-espace-kine` |
| Dépend de | M5.8 ; M4.5 (`GET /kine/patients`, fusionné) ; M4.10 (`GET /videos/{id}`, pas encore livré : mode mock) |
| Débloque | M5.10 (commentaires et programme du patient) |
| Périmètre | lecture seule ; ajout de patient, commentaires et programme : M5.10 |

Suite des tâches M5.3 à M5.8 : [taches-M5.3-M5.8.md](taches-M5.3-M5.8.md). Détail fonctionnel : [espace-kine.md](espace-kine.md).

## Fait

- **Client** : `api.listPatients()` → `GET /kine/patients` (interface, implémentation réelle, mock).
- **Pages** : `/kine` (vue d'ensemble, aperçu), `/kine/patients/[patientId]`,
  `/kine/patients/[patientId]/videos/[videoId]`, avec « Patient introuvable » / « Vidéo introuvable ».
- **Composants kiné** (`src/components/kine/`) : `KineShell`, `KineDataProvider`, `PatientSidebar`,
  `PatientVideosPanel`, `KineVideoTable`, `KineVideoPage`, `NotFound`.
- **Composants partagés** : `AnalysisStats`, `RepDots`, `ErrorSummary` (nouveaux) ; `VideoDetailView`,
  `FailureNotice`, `CommentList` paramétrés par `audience` (patient ou kiné) ; `ui/Avatar`, `ui/Skeleton`,
  `ui/ErrorMessage`.
- **Logique** (`src/lib/`) : `kine.ts` (regroupement par patient, patient affiché, textes), `seen-videos.ts`
  (nouvelles vidéos), `video-details.ts` (résumés : 3 requêtes au plus, cache), `results.ts` (`errorSummary`,
  `isFinal`, `FAILURE_SHORT`), `format.ts` (`formatDate`, `initials`).
- **Mock** : 9 vidéos conformes à C4, feedback tiré des catalogues C5 (`scripts/sync-contracts.mjs` convertit
  `data/catalogs/*.csv`).
- **En-tête** : onglet de l'espace (« Mes patients »), badge du rôle, initiales et nom ; contenu élargi à
  `max-w-6xl` pour le tableau du kiné (patient et admin restent à `max-w-4xl`).
- **Libellé** du statut `done` : « Analyse terminée » (les deux espaces).
- **Accessibilité** : `<output>` au lieu de `role="status"` (règle SonarQube S6819) dans tout le frontend.
- **Dépendance** : Next.js 16.4.3 → 16.4.6 (correctif de sécurité, voir obstacle n° 16).

## Critères vérifiés

| Critère | Résultat |
|---|---|
| `npm run gen:types` sans différence ; `typecheck`, `lint`, `build` | au vert |
| `npm test` | 92 tests (11 nouveaux sur le mock, 11 sur l'espace kiné) |
| Parcours kiné → patient 1 → vidéo terminée → vidéo en échec → retour → patient 2 (Chromium, build de production) | 40 / 40 contrôles |
| Patient : espace intact (liste, détail) ; `/kine` → `/patient` ; admin : `/kine` → `/admin` | OK |
| Vidéo envoyée par le patient visible chez le kiné (même onglet, mock) | OK |
| Audit de 9 pages (patient, kiné, admin) à 360, 390, 768, 1024 et 1280 px : défilement horizontal, cibles < 44 px, champs sans libellé | aucun problème |
| Seuls `frontend/` et `docs/journal/M5.md` modifiés | OK |

## Fichiers principaux

`src/app/kine/**`, `src/components/kine/*`, `src/components/video/{AnalysisStats,RepDots,ErrorSummary,VideoDetailView,FailureNotice,CommentList}.tsx`,
`src/lib/{kine,seen-videos,video-details}.ts` et leurs tests, `src/lib/mock/data.ts`, `scripts/sync-contracts.mjs`,
`docs/espace-kine.md`, `docs/captures/`.

## Reste pour la suite

- **M5.10** : formulaire de commentaire (`POST /videos/{id}/comments`, `api.addComment` déjà prêt), programme du
  patient (`PUT /kine/patients/{id}/program` ; lecture à prévoir dans C2), ajout d'un patient (`POST /kine/patients`).
- **M5.11** : vérifier le parcours kiné sur l'API réelle dès que M4.10 (`GET /videos/{id}`) est fusionné.
- Si M4 ajoute `repetitions` / `correct` à `VideoOut` (v1.1), supprimer les appels de détail du tableau.
