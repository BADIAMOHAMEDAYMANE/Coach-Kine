# Espace patient

Routes réservées au rôle `patient` (garde : `app/patient/layout.tsx`).

| Route | Contenu |
|---|---|
| `/patient` | « Mes séances » : sélecteur de séances, séance choisie (`?seance=<id>`), mot du kiné, « Cette semaine » |
| `/patient/programme` | « Mon programme » |
| `/patient/upload` | « Nouvelle vidéo » (`?exercise=squat` ou `arm_abduction` présélectionne l'exercice) |
| `/patient/videos/[id]` | ancienne adresse du résultat : redirige vers `/patient?seance=<id>` |

> **Refonte v0.2** ([refonte-interface.md](refonte-interface.md)) : la liste des vidéos et la page de résultat sont
> réunies dans « Mes séances » ; le résultat se lit sur une chronophotographie (une silhouette schématique par
> répétition) avec le détail de la répétition choisie (`RepDetail`), à la place des cartes chiffrées, de la frise et de
> la liste des répétitions décrites plus bas pour M5.7. « Mon programme » a sa propre page. Les règles (contrôles,
> envoi, rafraîchissement, échecs, commentaires, vidéo annotée) sont inchangées.

## Envoi d'une vidéo (`/patient/upload`, M5.6)

Composant [`UploadForm`](../src/components/upload/UploadForm.tsx), en 4 étapes sur une seule page :

1. **Exercice** ([`ExercisePicker`](../src/components/upload/ExercisePicker.tsx)) : Squat (`squat`) ou Abduction du
   bras (`arm_abduction`), en grands boutons radio. **Seuls les exercices du programme** (`GET /me/program`) sont
   proposés, les autres sont grisés « (pas dans votre programme) » : l'API refuse les autres (409
   `EXERCISE_NOT_IN_PROGRAM`, M4.11). Un seul exercice prescrit : il est choisi d'office. Aucun programme : envoi
   bloqué avec un message. Programme illisible (erreur réseau) : rien n'est grisé, l'API décide (M5.11).
2. **Consignes de cadrage** ([`FramingTips`](../src/components/upload/FramingTips.tsx), textes dans
   [`lib/framing.ts`](../src/lib/framing.ts)) : corps entier visible, téléphone posé à hauteur de hanche à 2–3 m,
   bonne lumière, une seule personne, 60 s au maximum ; plus une consigne propre à l'exercice choisi
   (squat : de face, légèrement de biais, 10 à 30°, **proposition de M2 à valider** ; bras : de face).
3. **Vidéo** ([`VideoPicker`](../src/components/upload/VideoPicker.tsx)) :
   - « Choisir une vidéo » : `accept="video/mp4,video/quicktime,.mp4,.mov"` ;
   - « Filmer maintenant » (écrans tactiles seulement, `pointer: coarse`) : même champ avec `capture="environment"`,
     qui ouvre directement la caméra arrière du téléphone ;
   - contrôles immédiats ([`lib/video-checks.ts`](../src/lib/video-checks.ts)) : extension `.mp4` / `.mov`,
     fichier non vide, **taille ≤ 50 Mo**, puis **durée ≤ 60 s** lue par un élément `<video>` invisible
     (`loadedmetadata`, puis `URL.revokeObjectURL`) ;
   - aperçu de la vidéo (`<video controls playsInline>`) ; son URL locale est libérée au changement de fichier.
4. **Consentement** : case à cocher obligatoire (vidéo = donnée de santé, utilisée uniquement pour l'analyse,
   visible par le patient et son kiné ; pas de diagnostic).

Le bouton « Envoyer la vidéo » reste **désactivé** tant qu'une étape manque ; la liste de ce qui manque est
affichée dessous (`missingSteps`).

### Règles des contrôles

| Contrôle | Règle | Source |
|---|---|---|
| Format | extension `.mp4` ou `.mov` (casse ignorée) ; le type MIME n'est pas exigé (souvent vide sur Android) | C1 `ACCEPTED_VIDEO_EXTENSIONS` |
| Taille | ≤ 50 × 1024 × 1024 octets | C1 `MAX_VIDEO_MB` |
| Durée | durée **arrondie au dixième** ≤ 60 s, comme `ai/core/analyze.py` (60,04 s accepté, 60,05 s refusé) | C1 `MAX_VIDEO_SECONDS`, C4 |

Les constantes sont recopiées dans [`lib/constants.ts`](../src/lib/constants.ts) : elles ne figurent pas dans le
schéma JSON des contrats, donc pas dans les types générés.

**Durée illisible :** certains navigateurs ne savent pas lire certains fichiers (ex. MOV en HEVC sur un ordinateur
Windows). Dans ce cas, l'envoi reste possible avec un avertissement : l'API et l'IA contrôlent la durée
(`VIDEO_TOO_LONG`). Bloquer empêcherait d'envoyer une vidéo valide depuis un ordinateur.

### Envoi

`api.uploadVideo(file, exercise, { onProgress, signal })` : `FormData` envoyé **directement du navigateur vers
l'API** (`POST {NEXT_PUBLIC_API_URL}/videos`), jamais par une route Next.js. Barre de progression
(`XMLHttpRequest.upload.onprogress`), bouton « Annuler l'envoi ». Erreurs traduites par `uploadErrorMessage`
(trop lourde 413, refusée 415/422 avec le détail de l'API, hors programme 409, serveur injoignable ou en train de
démarrer, erreur serveur, annulation).

Après succès : retour sur `/patient?sent=<id>`, message « Vidéo envoyée », la vidéo apparaît « En attente ».

**Mode mock :** progression factice (1,5 s), vidéo ajoutée au `sessionStorage` de l'onglet (sans le fichier) ;
elle passe « Analyse en cours » après 6 s, puis « Analyse terminée » après 15 s avec le résultat de l'exemple officiel.

### Vérifié dans un navigateur (Chromium, 390 × 844, écran tactile)

Bouton désactivé au départ ; extension refusée ; fichier de 51 Mo refusé ; vidéo de 75 s refusée ;
désactivé sans consentement ; activé avec ; barre de progression ; confirmation ; vidéo « En attente » dans la liste.

## Mon programme (`/patient`, M5.10)

Carte [`MyProgram`](../src/components/patient/MyProgram.tsx), au-dessus de la liste : `GET /me/program`, en
lecture seule. Pour chaque exercice : « 3 séries × 10 répétitions, 3 fois par semaine », consignes du kiné, lien
« Filmer cet exercice » (page d'envoi avec l'exercice présélectionné, modifiable) ; date « Mis à jour le … ».
`NOT_FOUND` ou liste vide : « Votre kinésithérapeute n'a pas encore prescrit d'exercice. » (pas une erreur). Le
programme enregistré par le kiné apparaît au chargement suivant de la page (pas de rafraîchissement automatique :
un programme change rarement). Captures : [ordinateur](captures/patient-programme-ordinateur.png),
[téléphone](captures/patient-programme-telephone.png).

## Liste des vidéos (`/patient`, M5.7)

- `GET /videos`, triées **de la plus récente à la plus ancienne** (`sortByMostRecent`).
- Chaque ligne ([`VideoList`](../src/components/video/VideoList.tsx)) : exercice en français, date et heure locales
  (`Intl`, fr-FR), durée, **badge de statut** ([`StatusBadge`](../src/components/video/StatusBadge.tsx)) :
  `pending` « ◷ En attente », `processing` « ↻ Analyse en cours », `done` « ✓ Analyse terminée », `failed` « ! Échec »
  (texte + symbole + couleur : la couleur n'est jamais la seule information). Toute la ligne mène au détail.
- États gérés : chargement, liste vide (« Vous n'avez pas encore envoyé de vidéo » + bouton), erreur (+ « Réessayer »).
- Après un envoi (`?sent=<id>`) : message de confirmation et ligne surlignée.

### Rafraîchissement automatique

[`usePolledData`](../src/lib/usePolledData.ts) recharge toutes les **5 s** (`POLL_INTERVAL_MS`) **tant qu'une
vidéo est `pending` ou `processing`** (`needsPolling`), et s'arrête dès que tout est terminé. Le minuteur est
relancé après chaque réponse (jamais deux requêtes en parallèle) et annulé quand on quitte la page. Une erreur
passagère garde les dernières données affichées. Même mécanisme sur la page détail.

## Détail d'une vidéo (`/patient/videos/[id]`, M5.7)

`GET /videos/{id}` → `VideoDetail`, affiché par [`VideoDetailView`](../src/components/video/VideoDetailView.tsx)
(réutilisable par l'espace kiné au Sprint 2 : `backHref`, `uploadHref`). `params` est une promesse en Next.js 16 :
la page serveur l'attend puis passe `id` au composant client.

| Situation | Affichage |
|---|---|
| `pending` / `processing` (`analysis = null`) | statut + « Cette page se met à jour toute seule », sans erreur |
| `done` | résumé « N répétitions : X correctes, Y à corriger », vidéo annotée, répétitions |
| `failed` | [`FailureNotice`](../src/components/video/FailureNotice.tsx) : message et conseil selon `failure.code`, détail technique, bouton « Refaire une vidéo » |
| toujours | commentaires du kiné en lecture seule ([`CommentList`](../src/components/video/CommentList.tsx)), version du modèle en petit |

Messages des codes d'échec (C4, `FAILURE_MESSAGE` dans [`lib/results.ts`](../src/lib/results.ts)) :

| Code | Message | Conseil |
|---|---|---|
| `NO_PERSON_DETECTED` | Aucune personne n'a été détectée sur la vidéo. | Corps entier dans le champ, pièce éclairée |
| `LOW_VISIBILITY` | Votre corps n'était pas assez visible… | Éloigner le téléphone, lumière, tenue près du corps |
| `VIDEO_TOO_LONG` | La vidéo dépasse 60 secondes. | Vidéo plus courte |
| `UNSUPPORTED_FORMAT` | La vidéo n'a pas pu être lue. | MP4 / MOV de l'appareil photo |
| `INTERNAL_ERROR` | L'analyse a rencontré un problème technique. | Renvoyer plus tard, prévenir le kiné |

### Répétitions ([`RepetitionList`](../src/components/video/RepetitionList.tsx))

Pour chaque répétition : numéro, début–fin (s), « ✓ Correcte » (vert) ou « ⚠ À corriger » (orange), angle clé
(`key_angle_deg`, libellé selon l'exercice : genou au plus bas / bras-tronc au plus haut, d'après les journaux M2
et M3), puis pour chaque code d'erreur son **message et son conseil** ([`FeedbackItem`](../src/components/video/FeedbackItem.tsx)),
pris dans `feedback` par `rep_index` **et** `code`. Le frontend ne recopie pas le catalogue C5 : sans feedback
pour un code, il affiche un libellé de repli (« Mouvement à corriger sur cette répétition. »).

Bouton « Voir dans la vidéo (5,1 s) » : place la vidéo annotée au début de la répétition. Il n'apparaît que si
la vidéo est réellement chargée.

### Vidéo annotée ([`AnnotatedVideo`](../src/components/video/AnnotatedVideo.tsx))

`<video controls playsInline>`. `annotated_video_url` relative (« /videos/… ») est préfixée par
`NEXT_PUBLIC_API_URL` ; une URL absolue (URL signée de stockage) est gardée telle quelle. Messages : pas encore
disponible (`null`), mode démo (aucun serveur vidéo), échec de chargement.

**Point ouvert (M4) :** un élément `<video>` ne peut pas envoyer l'en-tête `Authorization`. Si la route de la
vidéo annotée exige le jeton, il faudra une **URL signée** temporaire (Supabase Storage) ou un jeton dans l'URL.

### Vérifié dans un navigateur (iPhone 12, mode démo)

Liste triée avec les 4 badges ; détail terminé (résumé, feedback, conseil, angle, commentaire, version du
modèle) ; échec traduit avec « Refaire une vidéo » ; attente et en cours sans erreur ; vidéo envoyée qui passe
seule « Analyse en cours » puis « Terminée » ; Patient Deux : libellé de repli pour les codes sans feedback.
Depuis M5.9, le libellé est « Analyse terminée », le mock fournit le feedback du bras (catalogue C5), et le détail
affiche aussi des cartes chiffrées, la frise des répétitions et la liste « À corriger » (composants partagés avec
l'espace kiné, voir [espace-kine.md](espace-kine.md)).
