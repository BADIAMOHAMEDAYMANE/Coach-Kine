# Espace kiné (M5.9)

Le kinésithérapeute voit **ses patients, les vidéos de chacun et le résultat de chaque vidéo, en lecture seule**.
Écrire un commentaire, consulter ou modifier le programme et ajouter un patient sont prévus en **M5.10** : la
mise en page leur laisse la place, sous la carte « Vidéos du patient », sans bouton factice.

## Parcours et routes

| Route | Ordinateur (≥ 768 px) | Téléphone |
|---|---|---|
| `/kine` | vue d'ensemble + colonne « Mes patients » + aperçu du patient qui a des nouvelles vidéos (sinon le premier) | vue d'ensemble puis liste des patients |
| `/kine/patients/[patientId]` | colonne des patients + fiche du patient (tableau des vidéos dès 1024 px, cartes en dessous) | fiche seule (cartes), lien « ← Mes patients » |
| `/kine/patients/[patientId]/videos/[videoId]` | colonne des patients + résultat complet | résultat seul, lien « ← nom du patient » |

Parcours téléphone : liste des patients → page du patient → page de la vidéo. La route de la vidéo est imbriquée
sous le patient : le lien retour et le nom du patient viennent de l'adresse, et l'on vérifie que la vidéo
appartient bien à ce patient.

**Droits :** `app/kine/layout.tsx` garde la `RoleGuard` de M5.5 (patient → `/patient`, admin → `/admin`, non
connecté → `/login`). Le vrai contrôle reste celui de l'API : `GET /kine/patients` et `GET /videos` ne renvoient
que les patients du kiné et leurs vidéos. Un patient absent de la liste affiche « Patient introuvable » ; une
vidéo qui n'appartient pas au patient de l'adresse, « Vidéo introuvable ».

## Données (contrat C2)

| Donnée | Route | Où |
|---|---|---|
| Patients du kiné (`UserOut[]`) | `GET /kine/patients` (`api.listPatients`, ajouté en M5.9) | `KineDataProvider` |
| Vidéos de tous ses patients (`VideoOut[]`) | `GET /videos`, filtrées par `patient_id` dans le navigateur | `KineDataProvider` |
| Résultat d'une vidéo (`VideoDetail`) | `GET /videos/{id}` | résumés du tableau, page de la vidéo |

[`KineDataProvider`](../src/components/kine/KineDataProvider.tsx) charge patients et vidéos **une seule fois** pour
la colonne et la page affichée. La liste des vidéos est rafraîchie toutes les 5 s **tant qu'une vidéo est
`pending` ou `processing`**, puis plus du tout (même `usePolledData` que l'espace patient).

### Résumés dans le tableau

`VideoOut` ne contient ni le nombre de répétitions, ni le nombre de correctes, ni les erreurs. Les colonnes
Répétitions, Résultat et Erreurs détectées demandent donc `GET /videos/{id}` pour chaque vidéo terminée.
[`lib/video-details.ts`](../src/lib/video-details.ts) :

- seulement les vidéos **terminées** (`done`, `failed`) **affichées** ; rien pour `pending` et `processing` ;
- **3 requêtes au plus en même temps** (file d'attente `createLimiter`) ;
- **cache** par session, vidéo et statut : un résultat terminé ne change plus et n'est jamais rechargé (en
  passant d'un patient à l'autre ou à chaque rafraîchissement) ; une requête en échec est retirée du cache pour
  pouvoir réessayer.

Proposition à M4 (voir obstacles) : `repetitions` et `correct` facultatifs dans `VideoOut`.

### Contenu du tableau

| Colonne | Contenu |
|---|---|
| Date | date de l'envoi (lien vers le résultat) ; étiquette « Nouvelle » |
| Exercice | Squat / Abduction du bras |
| Statut | même badge que le patient : En attente, Analyse en cours, Analyse terminée, Échec |
| Répétitions | une pastille numérotée par répétition : pleine et verte si correcte, contour orange et point si à corriger |
| Résultat | « 2 / 3 correctes » ; « Non analysable » en cas d'échec ; « Analyse à venir » |
| Erreurs détectées | messages du `feedback` regroupés par code avec leur nombre (« Le squat n'est pas assez profond. (2) ») ; raison courte d'un échec |

### Ligne secondaire d'un patient

Le contrat ne donne **ni date de début de suivi, ni pathologie, ni programme lisible par le kiné**. Rien n'est
inventé : la ligne secondaire montre la dernière vidéo (« Dernière vidéo : Squat, 14 nov. 2026 »), sinon l'e-mail.
Un compte inactif (`active = false`) porte l'étiquette « Compte désactivé ».

## « Nouvelles vidéos » (T-03)

L'API ne dit pas si le kiné a déjà vu une vidéo. Approximation dans le navigateur
([`lib/seen-videos.ts`](../src/lib/seen-videos.ts)) :

- on retient, **par kiné et par patient**, les identifiants des vidéos terminées (`done` ou `failed`) déjà
  consultées, dans le `localStorage` (clé `coach-kine-seen:<id du kiné>`, aucune donnée de santé : seulement des
  identifiants) ;
- une vidéo terminée qui n'est pas dans cette liste est **nouvelle** : pastille orange avec leur nombre dans la
  colonne des patients, étiquette « Nouvelle » dans le tableau, sous-titre « 1 nouvelle vidéo analysée » ;
- ouvrir la **fiche du patient** marque comme vues ses vidéos terminées affichées ; ouvrir le **résultat** d'une
  vidéo la marque comme vue. L'aperçu de `/kine` ne marque rien. Pendant la visite de la fiche, les étiquettes
  « Nouvelle » restent visibles (état lu à l'ouverture).

On retient des identifiants plutôt qu'une date de dernière consultation : `VideoOut` ne donne que la date
d'envoi, pas la date de fin d'analyse ; une vidéo envoyée avant la visite mais analysée après serait sinon
manquée.

**Limites :** propre à un navigateur et un appareil (un autre ordinateur repart de zéro : tout est « nouveau ») ;
effacé avec les données du site ; à la toute première visite, toutes les vidéos terminées sont nouvelles ; une
vidéo en échec compte aussi (le kiné doit savoir que le patient doit la refaire). Une vraie solution demande une
information « vue » côté API (proposition à M4).

## Résultat d'une vidéo

[`KineVideoPage`](../src/components/kine/KineVideoPage.tsx) réutilise **`VideoDetailView` de l'espace patient**,
avec `audience="kine"` (textes adressés au kiné), le nom du patient et le retour à sa fiche. Composants partagés,
utilisés par les deux espaces :

| Composant | Rôle |
|---|---|
| `video/AnalysisStats` | cartes chiffrées : répétitions, correctes, à corriger |
| `video/RepDots` | frise des répétitions (pastilles), aussi dans le tableau |
| `video/ErrorSummary` | erreurs regroupées par type (liste « À corriger », colonne du tableau) |
| `video/RepetitionList`, `FeedbackItem` | détail par répétition, message et conseil |
| `video/AnnotatedVideo` | lecteur de la vidéo annotée |
| `video/FailureNotice` | échec expliqué selon le code C4 ; côté kiné : raison courte + « Conseil affiché au patient », sans « Refaire une vidéo » |
| `video/CommentList` | commentaires existants, en lecture seule |
| `video/StatusBadge` | badge de statut |

L'espace patient profite des mêmes ajouts (cartes chiffrées, frise, « À corriger ») sans changement de parcours.

## Mode mock

- `kine@demo.local` / `demo-kine-2026` voit Patient Un et Patient Deux (liens de `seed.json`), et seulement leurs
  vidéos ; `listPatients` refuse les autres rôles (403), comme l'API.
- 9 vidéos ([`lib/mock/data.ts`](../src/lib/mock/data.ts)) : chaque patient a plusieurs dates, un squat terminé,
  une abduction terminée, un échec et une analyse en cours (Patient Un a aussi une vidéo en attente).
  Construites à partir des exemples officiels ; les deux résultats ajoutés (squat de Patient Deux, échec
  `LOW_VISIBILITY`) respectent C4 par construction (`repetitions` et `correct` calculés). Le `feedback` vient des
  **catalogues C5** (`data/catalogs/*.csv`, convertis en `src/mocks/catalogs.json` par `npm run sync`), jamais
  recopiés à la main. `data.test.ts` vérifie ces règles.
- Une vidéo envoyée par un patient dans le **même onglet** (déconnexion puis connexion du kiné) apparaît chez le
  kiné : les envois du mock sont dans le `sessionStorage` de l'onglet.

## Captures (build de production, mode démo)

| Écran | Ordinateur (1280 px) | Téléphone (360 px) |
|---|---|---|
| `/kine` | [kine-accueil-ordinateur.png](captures/kine-accueil-ordinateur.png) | [kine-accueil-telephone.png](captures/kine-accueil-telephone.png) |
| Fiche patient | [kine-patient-ordinateur.png](captures/kine-patient-ordinateur.png) ; tablette 768 px : [kine-patient-tablette.png](captures/kine-patient-tablette.png) | [kine-patient-telephone.png](captures/kine-patient-telephone.png) |
| Résultat | [kine-resultat-ordinateur.png](captures/kine-resultat-ordinateur.png) | [kine-resultat-telephone.png](captures/kine-resultat-telephone.png) |
