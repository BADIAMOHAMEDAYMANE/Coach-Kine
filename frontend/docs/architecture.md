# Architecture du frontend

Next.js 16 (App Router, Turbopack), React 19, TypeScript strict, Tailwind CSS 4. Toutes les pages qui lisent des
données sont des **composants client** : l'API est appelée depuis le navigateur, avec le jeton de l'utilisateur.
Aucune route API Next.js, aucun Route Handler, aucune Server Action : le serveur Next.js ne fait que servir l'interface.

## Arborescence de `src/`

```
src/
├── app/                         routes (App Router)
│   ├── layout.tsx               lang="fr", lien « Aller au contenu », bandeau de configuration ; icon.svg (logo)
│   ├── page.tsx                 « / » → redirection vers /login
│   ├── login/page.tsx           connexion (panneau illustré, comptes de démo en un clic en mock)
│   ├── patient/                 espace patient : page.tsx (Mes séances), programme/, upload/, videos/[id] (redirection) ;
│   │                            layout.tsx = garde du rôle + AppShell, comme kine/ et admin/
│   ├── kine/                    espace kiné : page.tsx (vue d'ensemble), patients/[patientId]/page.tsx,
│   │                            patients/[patientId]/videos/[videoId]/page.tsx ; layout.tsx = garde + AppShell + KineShell
│   └── admin/                   espace admin : page.tsx (statistiques agrégées), comptes/ (en attente de M4.17)
├── components/
│   ├── auth/                    AuthProvider (useAuth), RoleGuard
│   ├── kine/                    KineShell, KineDataProvider, PatientSidebar, PatientVideosPanel, KineVideoTable,
│   │                            KineVideoPage, NotFound, SessionReview, ErrorMatrix, ProgramEditor
│   ├── patient/                 SessionPicker, WeekBlock, MyProgram (page « Mon programme »)
│   ├── layout/                  AppShell (barre latérale, onglets en bas sur téléphone), ConfigBanner
│   ├── upload/                  envoi de vidéo (UploadForm, ExercisePicker, FramingTips, VideoPicker)
│   ├── video/                   résultat, partagé patient / kiné : VideoDetailView, SessionTimeline (chronophotographie),
│   │                            RepDetail, PoseFigure, RepBarcode, AnnotatedVideo, FailureNotice, CommentList,
│   │                            CommentForm, StatusBadge
│   └── ui/                      communs : Icon, Wordmark, button.ts, TapeProgress, LoadingState, ProgressBar, Avatar,
│                                Skeleton, ErrorMessage, LeaveGuard
├── lib/
│   ├── config.ts                NEXT_PUBLIC_API_URL, NEXT_PUBLIC_MOCK
│   ├── api.ts                   client unique de l'API (contrat C2) : seul point d'entrée des pages
│   ├── api-backend.ts           interface commune aux implémentations réelle et mock
│   ├── api-http.ts              implémentation réelle (fetch, XMLHttpRequest pour l'envoi)
│   ├── api-error.ts             ApiRequestError, gestion du 401
│   ├── mock/                    implémentation mock (data.ts, api-mock.ts, state.ts, tab-store.ts) et ses tests
│   ├── session.ts               session du navigateur (jeton + utilisateur)
│   ├── auth.ts                  validation de la connexion, messages, espace de chaque rôle
│   ├── constants.ts, framing.ts, format.ts, video-checks.ts   envoi de vidéo
│   ├── results.ts, usePolledData.ts                           résultats et rafraîchissement
│   ├── kine.ts, seen-videos.ts, video-details.ts              espace kiné : regroupement, nouvelles vidéos, résumés
│   ├── comments.ts, program.ts, contract-limits.ts            commentaires et programme : règles, bornes du contrat
│   ├── my-program.ts            programme du patient et exercices autorisés à l'envoi (M5.11)
│   ├── sessions.ts, pose.ts, useReplay.ts   refonte : séances, semaine, matrice, silhouette, animation
│   ├── admin.ts, navigation.ts  refonte : calculs de l'admin (UsageStats), navigation de chaque espace
│   └── labels.ts                libellés français des valeurs des contrats
├── mocks/                       copie de contracts/examples, catalogs.json (data/catalogs, C5) et contract-limits.json
│                                (bornes du schéma C2), générés par npm run sync, hors Git
└── types/contracts.ts           types générés depuis contracts/schemas (ne jamais modifier)
```

## Routes par rôle

| Route | Qui | Contenu |
|---|---|---|
| `/` | tous | redirige vers `/login` |
| `/login` | non connecté | formulaire de connexion |
| `/patient` | patient | « Mes séances » : sélecteur, séance choisie (`?seance=`), mot du kiné, « Cette semaine » |
| `/patient/programme` | patient | « Mon programme » (GET /me/program) |
| `/patient/upload` | patient | « Nouvelle vidéo » (`?exercise=` présélectionne l'exercice) |
| `/patient/videos/[id]` | patient | ancienne adresse : redirige vers `/patient?seance=<id>` |
| `/kine` | kiné | vue d'ensemble, liste de ses patients, aperçu du patient qui a des nouvelles vidéos |
| `/kine/patients/[patientId]` | kiné | vidéos d'un patient (tableau ou cartes) avec résumés, commentaire d'une séance, programme |
| `/kine/patients/[patientId]/videos/[videoId]` | kiné | résultat complet d'une vidéo, commentaires et formulaire d'ajout |
| `/admin` | admin | statistiques d'usage agrégées, jamais de vidéo ni de résultat |
| `/admin/comptes` | admin | gestion des comptes : en attente du contrat (M4.17, M5.13) |

## Flux de données

```mermaid
flowchart LR
  P[Page / composant client] --> A[src/lib/api.ts]
  A -- NEXT_PUBLIC_MOCK=1 --> M[mock : exemples des contrats<br/>src/mocks/*.json]
  A -- NEXT_PUBLIC_MOCK=0 --> F[fetch / XHR vers NEXT_PUBLIC_API_URL]
  F --> B[(API FastAPI, M4)]
```

Les composants n'importent jamais de JSON ni d'URL : ils appellent `api.ts`, qui choisit l'implémentation.

## Configuration

| Variable | Valeurs | Effet |
|---|---|---|
| `NEXT_PUBLIC_MOCK` | `1` / `0` | `1` : données des exemples des contrats, sans backend |
| `NEXT_PUBLIC_API_URL` | adresse de l'API | utilisée seulement en mode réel ; aucune valeur par défaut dans le code ; vide ou invalide → bandeau « Configuration incomplète » |

Les deux sont **figées au build** : une image Docker ou un déploiement Vercel se reconstruit après un changement.
Hors machine locale, l'adresse doit être en `https://` (contenu mixte bloqué depuis une page HTTPS).

## En ligne

Vercel sert l'interface (`https://coach-kine.vercel.app`) ; le navigateur appelle directement l'API HTTPS de la VM
(données et envoi des vidéos), jamais par Vercel. En-têtes de sécurité dans `next.config.ts`. Détail :
[deploiement-vercel.md](deploiement-vercel.md).
