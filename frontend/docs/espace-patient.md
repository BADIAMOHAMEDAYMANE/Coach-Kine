# Espace patient

Routes réservées au rôle `patient` (garde : `app/patient/layout.tsx`).

| Route | Contenu |
|---|---|
| `/patient` | liste de mes vidéos, bouton « Envoyer une vidéo » |
| `/patient/upload` | envoi d'une vidéo |

## Envoi d'une vidéo (`/patient/upload`, M5.6)

Composant [`UploadForm`](../src/components/upload/UploadForm.tsx), en 4 étapes sur une seule page :

1. **Exercice** ([`ExercisePicker`](../src/components/upload/ExercisePicker.tsx)) : Squat (`squat`) ou Abduction du
   bras (`arm_abduction`), en grands boutons radio.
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
(trop lourde 413, refusée 415/422 avec le détail de l'API, réseau, serveur, annulation).

Après succès : retour sur `/patient?sent=<id>`, message « Vidéo envoyée », la vidéo apparaît « En attente ».

**Mode mock :** progression factice (1,5 s), vidéo ajoutée au `sessionStorage` de l'onglet (sans le fichier) ;
elle passe « Analyse en cours » après 6 s, puis « Terminée » après 15 s avec le résultat de l'exemple officiel.

### Vérifié dans un navigateur (Chromium, 390 × 844, écran tactile)

Bouton désactivé au départ ; extension refusée ; fichier de 51 Mo refusé ; vidéo de 75 s refusée ;
désactivé sans consentement ; activé avec ; barre de progression ; confirmation ; vidéo « En attente » dans la liste.
