# Tâches M5.3 à M5.8 (Sprint 1)

Une tâche = une branche = une pull request, empilées : chaque branche part de la précédente
(M5.3 → M5.4 → M5.5 → M5.6 → M5.7 → M5.8). Plan du sprint : [docs/sprints/sprint-1.md](../../docs/sprints/sprint-1.md).

## M5.3 — Squelette Next.js en mode mock

| | |
|---|---|
| Branche | `m5/M5.3-squelette-mock` (base : `main`) |
| Critère | `npm run dev` affiche l'application sur mock ; `typecheck`, `lint` et `build` au vert |

**État de départ :** le squelette existait déjà (M1.1, M5.2, M5.19) : pages `/`, `/patient`, `/kine`, `/admin`,
Tailwind 4, `sync-contracts.mjs`, `typecheck` et `build` au vert. Manquaient : la route `/login`, le bandeau démo,
le script `lint`, et une adresse d'API écrite en dur restait dans `config.ts`.

**Fait :**
- `/` redirige vers `/login` (composant serveur, `redirect`) ; la connexion passe de `/` à `src/app/login/page.tsx`.
- `layout.tsx` : bandeau « Mode démo (données fictives) » (`components/layout/DemoBanner.tsx`), en-tête et zone de
  contenu responsives (`px-4` sur téléphone, `sm:px-6`), `viewport` mobile, `lang="fr"`.
- `config.ts` : plus d'adresse par défaut ; en mode réel sans `NEXT_PUBLIC_API_URL`, le client renvoie `CONFIG_ERROR`.
- `.env.example` commenté (`NEXT_PUBLIC_MOCK=1` par défaut).
- ESLint 9 + `eslint-config-next` (Core Web Vitals + TypeScript), script `npm run lint`, `engines.node >= 22`.
- Session lue avec `useSyncExternalStore` (la règle React 19 `set-state-in-effect` refusait l'ancien `useSession`).

**Vérifier :** `npm ci && cp .env.example .env.local && npm run dev` → http://localhost:3000 redirige vers
`/login`, bandeau démo visible ; `npm run lint && npm run typecheck && npm run build`.

**Reste :** CI — ajouter `npm run lint` au job frontend (fichier de M1, voir obstacles).

## M5.4 — Client de l'API typé, mode mock

| | |
|---|---|
| Branche | `m5/M5.4-client-api-mock` (base : `m5/M5.3-squelette-mock`) |
| Critère | les pages appellent `api.ts` et affichent les faux résultats ; aucune donnée en dur dans les composants |

**Fait :**
- `api.ts` : client unique (`login`, `getMe`, `uploadVideo`, `listVideos`, `getVideo`, plus `addComment` et
  `getUsage` pour le Sprint 2), jeton lu dans la session, 401 → gestionnaire de session expirée.
- `api-http.ts` (réel) : `fetch` + `Authorization: Bearer`, envoi par `XMLHttpRequest` avec avancement et annulation.
- `api-error.ts` : `ApiRequestError` (`code`, `detail`, `status`), lecture des réponses `ApiError` et FastAPI.
- `mock/` : 5 vidéos construites depuis les exemples officiels (4 états pour Patient Un), filtre par rôle,
  envoi simulé qui progresse `pending` → `processing` → `done` ; chargé à la demande, absent du build réel.
- Vitest (`npm test`) : 24 tests (erreurs, comptes de démo, rôles, 4 états, envoi, annulation, cohérence C4).

**Vérifier :** `npm test` ; `npm run dev` → se connecter en `patient1@demo.local` : 4 vidéos dans la liste.
Détail : [api-client-et-mock.md](api-client-et-mock.md).

**Reste :** M4 — confirmer les champs multipart `file` / `exercise` et le format `ApiError` des erreurs 422.

## M5.5 — Connexion, session et redirection selon le rôle

| | |
|---|---|
| Branche | `m5/M5.5-connexion-roles` (base : `m5/M5.4-client-api-mock`) |
| Critère | les 4 comptes de démo se connectent et arrivent dans le bon espace ; accès croisé impossible depuis l'interface |

**Fait :**
- `/login` : validation (e-mail, mot de passe ≥ 8), messages français, comptes de démo cliquables (mock seulement),
  message « session expirée ».
- `lib/session.ts` (`{ token, user }` dans le `sessionStorage`) et `components/auth/AuthProvider.tsx` (`useAuth`) :
  connexion = `POST /auth/login` puis `GET /me` ; compte inactif refusé ; 401 → retour à `/login?expired=1`.
- `components/auth/RoleGuard.tsx` dans les layouts `/patient`, `/kine`, `/admin`.
- En-tête `AppHeader` : nom et rôle de l'utilisateur, « Se déconnecter » (zone tactile ≥ 44 px).
- `lib/auth.ts` (validation, messages, `ROLE_HOME`) ; 17 nouveaux tests (41 au total).

**Vérifier :** sur `/login`, toucher chaque compte de démo puis « Se connecter » → bon espace ; connecté en
patient, ouvrir `/kine` ou `/admin` → retour sur `/patient` ; « Se déconnecter » → `/login` ; ouvrir `/patient`
déconnecté → `/login`. Détail : [authentification.md](authentification.md).

**Reste :** M4 — codes d'erreur d'un compte désactivé ; durée du jeton.

## M5.6 — Espace patient : envoi de vidéo

| | |
|---|---|
| Branche | `m5/M5.6-envoi-video` (base : `m5/M5.5-connexion-roles`) |
| Critère | impossible d'envoyer sans consentement, ni un fichier > 50 Mo, > 60 s ou d'un autre format ; en mock la vidéo apparaît dans la liste |

**Fait :**
- `/patient/upload` : `UploadForm` (exercice, consignes de cadrage, vidéo, consentement, envoi avec progression et
  annulation) ; composants `ExercisePicker`, `FramingTips`, `VideoPicker`, `ui/ProgressBar`.
- `lib/video-checks.ts` (format, taille, durée, étapes manquantes, messages), `lib/constants.ts` (limites C1),
  `lib/framing.ts` (consignes), `lib/format.ts` (durées, tailles, dates en français).
- `/patient` : bouton « Envoyer une vidéo » et confirmation après envoi.
- 21 nouveaux tests (62 au total) ; vérification dans Chromium en taille téléphone.

**Vérifier :** connecté en `patient1@demo.local`, « Envoyer une vidéo » : le bouton reste gris tant que
l'exercice, une vidéo valide et le consentement manquent ; un fichier `.avi`, de plus de 50 Mo ou de plus de 60 s
est refusé ; après l'envoi, la vidéo apparaît « En attente ». Détail : [espace-patient.md](espace-patient.md).

**Reste :** valider en réunion la consigne de cadrage du squat (M2) et le texte du consentement (M1).

## M5.7 — Espace patient : liste et résultat des vidéos

| | |
|---|---|
| Branche | `m5/M5.7-liste-resultats` (base : `m5/M5.6-envoi-video`) |
| Critère | en mock, les 4 états (pending, processing, done, failed) s'affichent correctement |

**Fait :**
- `/patient` : liste triée, badges de statut, états chargement / vide / erreur, rafraîchissement toutes les 5 s
  tant qu'une analyse est en cours (`lib/usePolledData.ts`).
- `/patient/videos/[id]` : `VideoDetailView` (résumé, vidéo annotée, répétitions avec feedback et saut au bon
  moment, échec traduit, commentaires du kiné, version du modèle), rafraîchi lui aussi.
- Composants réutilisables par le kiné : `StatusBadge`, `VideoList`, `RepetitionList`, `FeedbackItem`,
  `AnnotatedVideo`, `FailureNotice`, `CommentList`, `VideoDetailView`.
- `lib/results.ts` (tri, polling, résumé, feedback par répétition avec repli, messages d'échec, URL des vidéos).
- 70 tests ; 21 vérifications dans Chromium (iPhone 12).

**Vérifier :** connecté en `patient1@demo.local`, ouvrir chacune des 4 vidéos ; envoyer une vidéo puis ouvrir son
détail : il passe seul à « Analyse en cours » puis « Terminée » (15 s). Détail : [espace-patient.md](espace-patient.md).

**Reste :** M4 — accès à la vidéo annotée depuis `<video>` (URL signée) ; espace kiné au Sprint 2 (réutilise ces composants).

## M5.8 — Version téléphone et vérification des types

| | |
|---|---|
| Branche | `m5/M5.8-mobile-typecheck` (base : `m5/M5.7-liste-resultats`) |
| Critère | toutes les commandes frontend de la CI passent ; l'espace patient est confortable sur téléphone |

**Fait :**
- Audit automatique de 8 pages à 5 largeurs (360 à 1280 px) : aucun défilement horizontal, aucune cible < 44 px,
  aucun champ sans libellé ; captures relues.
- Focus clavier visible partout (règle globale), `prefers-reduced-motion` respecté, durée insécable dans les listes.
- Liste du kiné : badges de statut et tri partagés avec l'espace patient.
- `typecheck`, `lint`, `test` (70), `build` au vert ; `gen:types` sans différence ; ni `any` ni `@ts-ignore`.
- Documentation [mobile-et-qualite.md](mobile-et-qualite.md).

**Vérifier :** ouvrir l'application dans les outils de développement du navigateur en mode téléphone (360 px),
parcourir connexion → liste → envoi → détail ; lancer les 4 commandes de qualité.

**Reste :** test sur de vrais téléphones (Android, iPhone) pendant le test utilisateur ; M1 — ajouter `lint` et
`test` à la CI.

## Récapitulatif des pull requests

| Tâche | Branche | Base | Ordre de fusion |
|---|---|---|---|
| M5.3 | `m5/M5.3-squelette-mock` | `main` | 1 |
| M5.4 | `m5/M5.4-client-api-mock` | `m5/M5.3-squelette-mock` | 2 |
| M5.5 | `m5/M5.5-connexion-roles` | `m5/M5.4-client-api-mock` | 3 |
| M5.6 | `m5/M5.6-envoi-video` | `m5/M5.5-connexion-roles` | 4 |
| M5.7 | `m5/M5.7-liste-resultats` | `m5/M5.6-envoi-video` | 5 |
| M5.8 | `m5/M5.8-mobile-typecheck` | `m5/M5.7-liste-resultats` | 6 |

Après la fusion d'une PR dans `main`, la suivante est rebasée sur `main` et sa base changée en `main`.

## Pour le Sprint 2 et 3

- Espace kiné : patients, détail d'une vidéo (`VideoDetailView` avec un formulaire de commentaire), programmes.
- Espace admin : statistiques détaillées, gestion des comptes.
- Programme du patient (`GET /me/program`) sur `/patient`, exercice pré-sélectionné à l'envoi.
- Bascule sur la vraie API (`NEXT_PUBLIC_MOCK=0`) dès que M4.4 et M4.6 sont fusionnés ; déploiement Vercel (J18).
- Tests de bout en bout (Playwright) intégrés au dépôt et à la CI, si l'équipe le décide.
