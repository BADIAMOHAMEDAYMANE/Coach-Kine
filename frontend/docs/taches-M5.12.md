# Tâche M5.12 — Déploiement sur Vercel, branché sur l'adresse HTTPS de la VM (Sprint 2)

| | |
|---|---|
| Branche | `m5/M5.12-deploiement-vercel` |
| Dépend de | M5.11 ; M1.12 (projet Vercel, fait) ; API en ligne sur la VM (M1.11, M4.13, M1.16 : pas encore) |
| Débloque | M1.16 (premier déploiement complet) |
| Périmètre | ce qui tourne sur Vercel (contenu, configuration, vérification) ; plateformes et VM : M1 ; aucun déploiement par M5 |

Détail : [deploiement-vercel.md](deploiement-vercel.md) (architecture, réglages, variables, respect des contrats,
vérifications, dépannage, plan B). Obstacles : n° 33 à 37 de [obstacles-et-decisions.md](obstacles-et-decisions.md).

## Fait

- **État des lieux** : projet Vercel `coach-kine` en ligne (`https://coach-kine.vercel.app`, mode démo) ; API de la
  VM `https://coach-kine.francecentral.cloudapp.azure.com` **hors ligne** (aucune réponse sur 80 et 443, DNS OK).
- **Mode de déploiement** (décidé avec M5) : déploiement Git par Vercel (option A) ; aucun déploiement par la CLI.
- **Configuration** : une adresse d'API en `http://` hors machine locale est refusée (bandeau) : depuis une page
  HTTPS, le navigateur bloquerait les appels (contenu mixte).
- **En-têtes de sécurité** (`next.config.ts`) : `X-Content-Type-Options`, `Referrer-Policy`, `X-Frame-Options`,
  `Permissions-Policy` (caméra autorisée pour le site), sans `X-Powered-By`. Pas de CSP tant que l'API n'est pas
  testable en ligne.
- **`.vercel/` ignoré** (`frontend/.gitignore`) ; pas de `vercel.json`.
- **Build** : `sync` gardé au build (l'option Vercel « fichiers hors du dossier racine » est déjà activée par M1).
- **`.env.example`** : valeurs Vercel Production et Preview expliquées.
- **Documentation** : réglages Vercel complets, variables Production / Preview (options a et b), tableau de respect
  des contrats, vérifications, redéploiement, dépannage, plan B ; messages pour M1 et M4.

## Critères vérifiés

| Critère | Résultat |
|---|---|
| `npm run gen:types` sans différence ; `typecheck`, `lint` | au vert |
| `npm test` | 131 tests (130 avant) |
| `npm run build` mode démo ; mode réel avec l'adresse HTTPS de la VM | au vert |
| Build réel : mots de passe et e-mails de démo, liens `http://` vers l'API, `localhost` comme adresse | aucun |
| Build réel servi en local (Chromium) : en-têtes, pas de bandeau, pas de compte de démo, appels en HTTPS vers la VM, message « serveur injoignable », 360 px, console | 13 / 13 |
| Mode démo inchangé (parcours M5.10) | 44 / 44 |
| `https://coach-kine.vercel.app` en HTTPS | OK (mode démo) |
| API de la VM : `/health`, `openapi.json`, `smoke-api.mjs`, CORS depuis l'origine Vercel | **non vérifiable** : API hors ligne |
| Parcours en ligne (`NEXT_PUBLIC_MOCK=0` sur Vercel) | **à faire** quand M1 aura démarré la VM et basculé la variable |
| Seuls `frontend/` et `docs/journal/M5.md` modifiés ; dépendances inchangées ; aucun secret ni fichier d'environnement | OK |

## Fichiers principaux

`next.config.ts`, `src/lib/config.ts`, `src/lib/real-api.test.ts`, `.gitignore`, `.env.example`,
`docs/deploiement-vercel.md`.

## Reste à faire, et par qui

1. **M1** : démarrer la VM, finir M1.11 / M1.16 (API en ligne en HTTPS), `ALLOWED_ORIGINS=https://coach-kine.vercel.app`,
   `DEMO_MODE=0` ou d'autres mots de passe sur la VM ; dans Vercel : `NEXT_PUBLIC_MOCK=0` en Production, choix des
   préversions (option a recommandée), `npm ci`, Node 22, puis Redeploy.
2. **M5** : vérifications en ligne en lecture seule (section « À faire » de `deploiement-vercel.md`), captures
   `vercel-*.png`, puis, avec accord, envoi d'une vidéo de démonstration, commentaire et programme (remis comme dans
   `seed.json`).
3. **Équipe** : Content-Security-Policy éventuelle, une fois l'API en ligne et testable.
