# Mobile, accessibilité et qualité

## Mobile d'abord

Le patient se filme et envoie sa vidéo depuis son téléphone : chaque écran est conçu pour 360–414 px de large,
puis s'élargit (tablette, ordinateur) avec les préfixes `sm:` de Tailwind.

| Choix | Où |
|---|---|
| `viewport` `width=device-width`, hauteur `min-h-dvh` (barres du navigateur mobile) | `app/layout.tsx` |
| Marges `px-4` sur téléphone, `sm:px-6` au-delà ; contenu limité à `max-w-4xl` (formulaires `max-w-sm` / `max-w-xl`) | layouts et pages |
| Zones tactiles ≥ 44 px : boutons et liens autonomes `min-h-11` (44 px) ou `min-h-12` (48 px), lignes de liste `min-h-16`, cases et radios dans un grand label cliquable | tous les composants |
| Champs à `text-base` (16 px) : pas de zoom automatique d'iOS au focus | connexion |
| Clavier adapté : `inputMode="email"`, `autoComplete`, `autoCapitalize="none"` | connexion |
| « Filmer maintenant » (`capture="environment"`) seulement sur écran tactile (`pointer-coarse:`) | envoi |
| Vidéos `w-full`, `playsInline` (pas de plein écran forcé sur iPhone), `aspect-video` | aperçu, vidéo annotée |
| Textes longs (e-mails, noms de fichier) : `break-all` / `truncate` ; durée insécable dans les listes | listes, connexion |
| Nom de l'utilisateur masqué dans l'en-tête sous 640 px, bouton « Se déconnecter » toujours visible | `AppHeader` |

## Accessibilité de base

- `lang="fr"` ; un `h1` par page, titres de section `h2` reliés par `aria-labelledby`.
- Chaque champ a un `label` ; erreurs reliées par `aria-describedby` et signalées par `aria-invalid`.
- Messages : `role="alert"` pour les erreurs, `role="status"` pour les informations (chargement, envoi,
  confirmation) ; barre de progression `role="progressbar"` avec `aria-valuenow`.
- **Le statut n'est jamais indiqué par la seule couleur** : badges « ◷ En attente », « ↻ Analyse en cours »,
  « ✓ Analyse terminée », « ! Échec » ; répétitions « ✓ Correcte » / « ⚠ À corriger » (symboles en `aria-hidden`).
- Contrastes AA : texte d'erreur en `warn-dark` (#a8400f) et non `warn` (#eb6834, environ 3:1) ; textes
  secondaires en `slate-600` ; bouton principal blanc sur `brand` (#1b7f79, environ 4,9:1).
- Focus clavier toujours visible : règle globale `:focus-visible` (contour 2 px `brand`) dans `globals.css`.
- Animations : la roue de chargement s'arrête avec `prefers-reduced-motion` ; le saut dans la vidéo n'est pas
  animé dans ce cas.
- Aucune image `<img>` : les symboles sont du texte ; les vidéos ont un `aria-label`.

## Vérification (2026-11-14)

Faite avec Playwright 1.65 et Chromium, **installés hors du dépôt** (aucune dépendance ajoutée), sur le build de
production en mode démo (`npm run build && npx next start`).

| Contrôle | Résultat |
|---|---|
| Audit de 8 pages (connexion ; patient : liste, envoi, détails terminé, échec, en attente ; kiné ; admin) à 360, 390, 414, 768 et 1280 px : défilement horizontal, cibles tactiles < 44 px, champs sans libellé, images sans `alt` | **aucun problème** |
| Connexion des 4 comptes, accès croisés, déconnexion (`auth-check`) | 19 / 19 |
| Envoi : contrôles, consentement, progression, liste (`upload-check`, 390 × 844 tactile) | 16 / 16 |
| Liste et détail des 4 états, rafraîchissement automatique, repli de feedback (`results-check`, iPhone 12) | 21 / 21 |
| Focus visible au clavier sur la page de connexion | 8 / 8 éléments |

Captures relues à la main (iPhone 12 et 1280 px) ; elles ne sont pas versionnées (pas d'images lourdes dans le
dépôt). Limites : pas de test sur un vrai téléphone ni avec un lecteur d'écran ; à faire lors du test utilisateur.

## Commandes de qualité

Depuis `frontend/` :

| Commande | Attendu | En CI |
|---|---|---|
| `npm run typecheck` | 0 erreur (TypeScript `strict`) | oui |
| `git diff --exit-code src/types/contracts.ts` après `npm run gen:types` | aucune différence | oui |
| `npm run build` (avec `NEXT_PUBLIC_MOCK=1`) | build réussi | oui |
| `npm run lint` | 0 problème | **non** (à ajouter par M1) |
| `npm test` | 70 tests réussis | **non** (à ajouter par M1) |

Le code ne contient ni `any`, ni `@ts-ignore`, ni `eslint-disable`. Les seules conversions de type (`as`) sont
documentées : JSON des exemples des contrats (`contractExample`) et corps des réponses de l'API.
