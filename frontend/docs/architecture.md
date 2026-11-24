# Architecture du frontend

Next.js 16 (App Router, Turbopack), React 19, TypeScript strict, Tailwind CSS 4. Toutes les pages qui lisent des
données sont des **composants client** : l'API est appelée depuis le navigateur, avec le jeton de l'utilisateur.
Aucune route API Next.js, aucun Route Handler, aucune Server Action : le serveur Next.js ne fait que servir l'interface.

## Arborescence de `src/`

```
src/
├── app/                         routes (App Router)
│   ├── layout.tsx               mise en page commune : bandeau démo, en-tête, zone de contenu, lang="fr"
│   ├── page.tsx                 « / » → redirection vers /login
│   ├── login/page.tsx           connexion
│   ├── patient/                 espace patient (layout.tsx = garde du rôle, comme kine/ et admin/)
│   ├── kine/                    espace kiné : page.tsx (vue d'ensemble), patients/[patientId]/page.tsx,
│   │                            patients/[patientId]/videos/[videoId]/page.tsx ; layout.tsx = garde + KineShell
│   └── admin/                   espace admin (statistiques agrégées, Sprint 2)
├── components/
│   ├── auth/                    AuthProvider (useAuth), RoleGuard
│   ├── kine/                    KineShell, KineDataProvider, PatientSidebar, PatientVideosPanel, KineVideoTable,
│   │                            KineVideoPage, NotFound
│   ├── layout/                  AppHeader (onglet, rôle, initiales), DemoBanner
│   ├── upload/                  envoi de vidéo (UploadForm, ExercisePicker, FramingTips, VideoPicker)
│   ├── video/                   liste et résultat, partagés patient / kiné (StatusBadge, VideoList, VideoDetailView,
│   │                            AnalysisStats, RepDots, ErrorSummary, RepetitionList, FailureNotice, CommentList…)
│   └── ui/                      petits composants communs (LoadingState, ProgressBar, Avatar, Skeleton, ErrorMessage)
├── lib/
│   ├── config.ts                NEXT_PUBLIC_API_URL, NEXT_PUBLIC_MOCK
│   ├── api.ts                   client unique de l'API (contrat C2) : seul point d'entrée des pages
│   ├── api-backend.ts           interface commune aux implémentations réelle et mock
│   ├── api-http.ts              implémentation réelle (fetch, XMLHttpRequest pour l'envoi)
│   ├── api-error.ts             ApiRequestError, gestion du 401
│   ├── mock/                    implémentation mock (data.ts, api-mock.ts, uploads.ts) et ses tests
│   ├── session.ts               session du navigateur (jeton + utilisateur)
│   ├── auth.ts                  validation de la connexion, messages, espace de chaque rôle
│   ├── constants.ts, framing.ts, format.ts, video-checks.ts   envoi de vidéo
│   ├── results.ts, usePolledData.ts                           résultats et rafraîchissement
│   ├── kine.ts, seen-videos.ts, video-details.ts              espace kiné : regroupement, nouvelles vidéos, résumés
│   └── labels.ts                libellés français des valeurs des contrats
├── mocks/                       copie de contracts/examples et catalogs.json (data/catalogs, C5), générés par npm run sync, hors Git
└── types/contracts.ts           types générés depuis contracts/schemas (ne jamais modifier)
```

## Routes par rôle

| Route | Qui | Contenu |
|---|---|---|
| `/` | tous | redirige vers `/login` |
| `/login` | non connecté | formulaire de connexion |
| `/patient` | patient | ses vidéos (statut, rafraîchissement) |
| `/patient/upload` | patient | envoi d'une vidéo |
| `/patient/videos/[id]` | patient | résultat d'une vidéo |
| `/kine` | kiné | vue d'ensemble, liste de ses patients, aperçu du patient qui a des nouvelles vidéos |
| `/kine/patients/[patientId]` | kiné | vidéos d'un patient (tableau ou cartes) avec résumés des résultats |
| `/kine/patients/[patientId]/videos/[videoId]` | kiné | résultat complet d'une vidéo (lecture seule) |
| `/admin` | admin | statistiques d'usage agrégées, jamais de vidéo ni de résultat |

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
| `NEXT_PUBLIC_API_URL` | adresse de l'API | utilisée seulement en mode réel ; aucune valeur par défaut dans le code |

Les deux sont **figées au build** : une image Docker ou un déploiement Vercel se reconstruit après un changement.
