# Déploiement sur Vercel, branché sur l'API HTTPS de la VM (M5.12)

M1 met en place les plateformes (compte et projet Vercel, variables, VM, HTTPS, déploiement continu) ; M5 est
responsable de ce qui tourne sur Vercel : le contenu du frontend, sa configuration et sa vérification.

| | |
|---|---|
| Interface | `https://coach-kine.vercel.app` (projet `coach-kine`, plan Hobby, compte de M1 : `infra/README.md`) |
| API | `https://coach-kine.francecentral.cloudapp.azure.com` (VM Azure Spot, Caddy en HTTPS : décision 0010) |
| État au 29 novembre 2026 | interface en ligne **en mode démo** (`NEXT_PUBLIC_MOCK=1`) ; API de la VM **hors ligne** (aucune réponse sur 80 et 443 : VM arrêtée ou pas encore déployée, M1.11 et M1.16 en cours) |
| Mode de déploiement retenu | **déploiement Git par Vercel** (option A) : préversion à chaque branche poussée, production à chaque fusion sur `main`. Aucun déploiement par la CLI |

## Architecture en ligne

```mermaid
flowchart LR
  N[Navigateur] -- pages, JS, CSS --> V[Vercel<br/>coach-kine.vercel.app]
  N -- "API JSON + envoi des vidéos (multipart)<br/>Authorization: Bearer" --> C[Caddy HTTPS<br/>VM Azure]
  C --> B[API FastAPI<br/>+ PostgreSQL + vidéos]
```

Vercel ne sert que l'interface : **aucune donnée ni vidéo ne passe par Vercel**. Le navigateur appelle directement
l'API de la VM en HTTPS ; l'envoi d'une vidéo part directement vers `POST {NEXT_PUBLIC_API_URL}/videos` (Vercel
limite les requêtes à 4,5 Mo, la vidéo peut faire 50 Mo). L'API autorise l'origine Vercel par `ALLOWED_ORIGINS`
(CORS).

## Réglages Vercel (à vérifier avec M1 dans le tableau de bord)

| Réglage | Valeur | Pourquoi |
|---|---|---|
| Root Directory | `frontend` | un seul projet, pas d'import « Services » |
| Framework Preset | Next.js | détection standard |
| Install Command | `npm ci` (à saisir : le défaut de Vercel est `npm install`) | installe exactement les versions de `package-lock.json`, comme la CI |
| Build Command | `npm run build` (défaut) | lance d'abord `npm run sync` (prebuild) |
| Output | défaut Next.js | `output: "standalone"` est ignoré par Vercel |
| Node.js Version | 22.x | `engines.node >= 22`, comme la CI |
| Include files outside the Root Directory in the Build Step | **activé** | `sync` lit `../contracts/` (exemples, schéma) et `../data/catalogs/` |
| Production Branch | `main` | production à chaque fusion |
| `vercel.json` | aucun | rien à configurer de plus que l'interface de Vercel |

**Pourquoi garder `sync` au build plutôt que commiter `src/mocks/` :** `src/mocks/` (exemples, catalogues, bornes
du contrat) est recopié à chaque build depuis `contracts/` et `data/catalogs/` : il ne peut jamais être périmé, et
un changement de contrat se voit au premier build. M1 a déjà activé l'option « fichiers hors du dossier racine » et
le premier déploiement (28 novembre, 35 s) a réussi avec elle. Si elle était désactivée, le build échouerait
clairement (`ENOENT … contracts/examples`), sans déployer de version cassée. `src/types/contracts.ts`, lui, est
versionné : le build n'en a pas besoin de copie.

### Variables d'environnement

Les variables `NEXT_PUBLIC_*` sont **figées au moment du build** : après un changement dans Vercel, il faut
**redéployer** (Deployments → … → Redeploy, sans cache de build). Elles sont lisibles dans le navigateur : jamais de
secret, et inutile de les marquer « Sensitive ».

| Variable | Production | Preview, option (a) recommandée | Preview, option (b) |
|---|---|---|---|
| `NEXT_PUBLIC_MOCK` | `0` | `1` | `0` |
| `NEXT_PUBLIC_API_URL` | `https://coach-kine.francecentral.cloudapp.azure.com` (sans « / » final) | inutile (même valeur sans effet) | même valeur que Production |

- **Option (a), préversions en mode démo** : chaque branche donne une démo complète sans API, quel que soit l'état
  de la VM (arrêtée la nuit, Spot). Pas de problème CORS : les adresses de préversion changent à chaque
  déploiement (`coach-kine-<hash>-<compte>.vercel.app`) et ne sont pas dans `ALLOWED_ORIGINS`. Les préversions
  affichent les comptes de démo de `seed.json` : voir la remarque C7 plus bas.
- **Option (b), préversions sur l'API réelle** : utile pour tester une branche sur les vraies données, mais
  `ALLOWED_ORIGINS` devrait accepter chaque adresse de préversion (liste à tenir à jour, ou motif côté backend,
  qui n'existe pas aujourd'hui) ; à défaut, la préversion affiche « Le serveur ne répond pas » (CORS refusé).

## Respect des contrats en production

| Contrat | Comment c'est respecté en production | Comment c'est vérifié |
|---|---|---|
| **C1** — configuration | adresse et mode lus uniquement dans `NEXT_PUBLIC_API_URL` et `NEXT_PUBLIC_MOCK` (`src/lib/config.ts`) ; aucune adresse de la VM ni domaine Vercel dans `src/` ; adresse vide, invalide ou en `http://` hors machine locale → bandeau « Configuration incomplète / invalide » | recherche dans `src/` ; tests `real-api.test.ts` ; build réel : l'adresse de l'API n'apparaît qu'une fois, en `https://` |
| **C1** — vidéos | MP4 / MOV, ≤ 60 s, ≤ 50 Mo contrôlés avant l'envoi avec les valeurs de `conventions.py` (recopiées dans `lib/constants.ts` : elles ne sont pas dans le schéma JSON ; à suivre si la PR « contrat » M1.15 sur la taille les change) ; Caddy accepte jusqu'à 100 Mo, l'API répond `VIDEO_TOO_LARGE` au-delà de 50 Mo | tests `video-checks.test.ts` ; valeurs identiques à `conventions.py` (60, 50, `.mp4`, `.mov`) ; `infra/Caddyfile` (`max_size 100MB`) |
| **C1** — dates, énumérations | ISO 8601 UTC de l'API affichées en heure locale (`Intl`, fr-FR) ; `Role`, `Exercise`, `Status`, `RepLabel` des types générés | tests `format.test.ts` ; types générés |
| **C2** — routes | seulement les routes du contrat ; `GET /kine/patients/{id}/program` (hors contrat) n'est pas utilisée | `api-http.ts` ; comparaison route par route (`bascule-api-reelle.md`) |
| **C2** — authentification, erreurs | `Authorization: Bearer` ; erreurs lues au format `ApiError {code, detail}` ; 401 → `/login?expired=1` | tests du client ; parcours M5.11 |
| **C2** — envoi direct | `POST {NEXT_PUBLIC_API_URL}/videos` en multipart par le navigateur (XHR), jamais par Vercel ou une route Next.js (le projet n'a aucune route API) | vérification réseau : la connexion part vers l'API HTTPS de la VM, rien vers Vercel (section Vérifications) |
| **C2** — CORS | décidé par `ALLOWED_ORIGINS` de l'API (= `https://coach-kine.vercel.app`) | requête `OPTIONS` avec `Origin: https://coach-kine.vercel.app` (`smoke-api.mjs`, `SMOKE_ORIGIN`) : **à faire quand l'API sera en ligne** |
| **C2** — admin | l'espace admin n'affiche que `UsageStats` (statistiques agrégées) ; jamais de vidéo, résultat, commentaire ni nom de patient | `app/admin/page.tsx` ; garde d'accès |
| **C4** — résultat de l'IA | affichage conforme à `AnalysisResult` (répétitions, correctes, codes, `failure.code` du contrat) ; aucune donnée inventée | tests `results.test.ts`, `data.test.ts` |
| **C5** — messages | en mode réel, messages du `feedback` renvoyé par l'API, jamais réécrits ; repli générique seulement si le feedback manque | parcours M5.11 (message du catalogue produit par le backend) |
| **C7** — démonstration | en mode réel, la page de connexion n'affiche aucun compte et le build ne contient ni e-mail ni mot de passe de démo (le code du mock n'est pas dans le build) | build réel : `demo.local` 0 fichier, `demo-*-2026` 0 fichier dans `.next/static` ; page de connexion vérifiée dans le navigateur |
| **Types** | `src/types/contracts.ts` généré, jamais modifié | `npm run gen:types` sans différence (CI) |

**Remarque C7 (pour M1 et M4) :** en mode démo (`NEXT_PUBLIC_MOCK=1`, aujourd'hui en production et, avec
l'option (a), sur les préversions), la page de connexion affiche les comptes de `seed.json` **avec leurs mots de
passe** : c'est voulu pour une démo sans API. Mais si l'API de la VM tourne avec `DEMO_MODE=1`, ces mêmes mots de
passe ouvrent les comptes de l'API publique. Il faut donc soit `DEMO_MODE=0` sur la VM, soit d'autres mots de passe
pour les comptes de la VM (déjà relevé par M1 dans `infra/README.md`).

## Vérifications

### Faites (29 novembre 2026)

| Vérification | Résultat |
|---|---|
| `gen:types` sans différence ; `typecheck`, `lint` | au vert |
| `npm test` | 131 tests |
| `npm run build` en mode démo | au vert |
| `npm run build` en mode réel avec `NEXT_PUBLIC_API_URL=https://coach-kine.francecentral.cloudapp.azure.com` | au vert ; dans `.next/static` : 0 mot de passe de démo, 0 e-mail `demo.local`, 0 lien `http://` vers l'API ; « localhost » n'apparaît que comme nom d'hôte comparé (code de Next.js qui analyse les URL, et la règle « HTTPS sauf machine locale »), jamais comme adresse |
| Build réel servi en local (`next start`), Chromium | 13 / 13 : en-têtes de sécurité, pas de bandeau démo ni de configuration, aucun compte de démo affiché, connexion envoyée en HTTPS vers l'API de la VM, message « Le serveur ne répond pas ; … en train de démarrer » (API hors ligne), 360 px sans défilement horizontal, aucune erreur console autre que réseau |
| Mode démo après les changements | parcours M5.10 : 44 / 44 |
| `https://coach-kine.vercel.app` | répond en HTTPS (200, servi par Vercel, HSTS), en mode démo |
| `https://coach-kine.francecentral.cloudapp.azure.com/health` | **aucune réponse** (délai dépassé sur 443 et 80 ; le nom DNS répond) |

### À faire quand l'API sera en ligne (lecture seule, puis écritures avec l'accord de M5)

1. `curl https://coach-kine.francecentral.cloudapp.azure.com/health` → `{"status":"ok","schema_version":"1.0"}`
   en HTTPS, certificat valide (pas de redirection vers HTTP).
2. `SMOKE_ORIGIN=https://coach-kine.vercel.app node scripts/smoke-api.mjs https://coach-kine.francecentral.cloudapp.azure.com`
   (santé, CORS pour l'origine Vercel, comptes de démo, droits) ; `openapi.json` comparé à C2.
3. Après `NEXT_PUBLIC_MOCK=0` et redéploiement : parcours en lecture seule sur `https://coach-kine.vercel.app`
   (patient 1, kiné, admin, patient 2 sans accès, jeton invalide, 360 px, console sans erreur CORS ni contenu
   mixte), captures `vercel-*.png`.
4. Avec l'accord de M5 : envoi d'une petite vidéo de démonstration (vérifier qu'elle part vers `<API>/videos`),
   commentaire, programme, puis programme remis comme dans `seed.json`.

## En-têtes de sécurité

`next.config.ts` ajoute à toutes les pages : `X-Content-Type-Options: nosniff`, `Referrer-Policy:
strict-origin-when-cross-origin`, `X-Frame-Options: DENY` (pas d'affichage dans un cadre d'un autre site),
`Permissions-Policy: camera=(self), microphone=(self), geolocation=(), payment=(), usb=()` (filmer reste possible),
et retire `X-Powered-By`. `Strict-Transport-Security` est ajouté par Vercel. **Pas de Content-Security-Policy** pour
l'instant : elle devrait autoriser l'API (`connect-src`, `media-src` pour la vidéo annotée) et ne peut être testée
qu'avec l'API en ligne ; à ajouter après la vérification en ligne si l'équipe le souhaite.

## Redéployer

- **Code** : fusion sur `main` → Vercel construit et publie la production ; chaque branche poussée → préversion.
- **Variables** : M1 change la valeur dans Vercel (Settings → Environment Variables), puis **Redeploy** du dernier
  déploiement de production (variables figées au build).
- **Retour arrière** : Vercel → Deployments → un déploiement précédent → « Promote to Production » (instantané).

## Dépannage

| Symptôme | Cause probable | Solution |
|---|---|---|
| « Le serveur ne répond pas ; … en train de démarrer » | VM Spot arrêtée (arrêt automatique à 23:00 UTC, ou reprise par Azure) ; API arrêtée ; ou CORS refusé (la console du navigateur l'indique) | démarrer la VM depuis le portail Azure (M1) ; `GET <API>/health` ; `ALLOWED_ORIGINS=https://coach-kine.vercel.app` sur la VM |
| Bandeau « doit commencer par https:// » ou console « Mixed Content » | `NEXT_PUBLIC_API_URL` en `http://` | adresse HTTPS de Caddy, puis Redeploy |
| Bandeau « Configuration incomplète » | `NEXT_PUBLIC_MOCK=0` sans `NEXT_PUBLIC_API_URL` | renseigner la variable, Redeploy |
| Le site reste en mode démo après le changement de variable | variables figées au build | Redeploy (sans cache) |
| Envoi refusé « trop lourde » (413) | fichier de plus de 50 Mo : refus de l'API (`VIDEO_TOO_LARGE`) ; au-delà de 100 Mo, refus de Caddy | le frontend refuse déjà avant l'envoi au-delà de 50 Mo |
| Envoi très lent ou coupé | connexion mobile ; délais du proxy | Wi-Fi conseillé ; l'envoi est annulable et sans délai côté navigateur |
| Build Vercel en échec `ENOENT … contracts/examples` | option « Include files outside the Root Directory » désactivée | la réactiver (M1) |
| « Votre session a expiré » | jeton expiré (`JWT_EXPIRE_MINUTES`, 120 min) ou `JWT_SECRET` changé au redéploiement de l'API | se reconnecter |

## Plan B de la démonstration

Si la VM n'est pas disponible le jour de la démo : `NEXT_PUBLIC_MOCK=1` dans Vercel puis Redeploy (démo complète
sans API, état gardé dans l'onglet), ou en local `npm run dev` avec `NEXT_PUBLIC_MOCK=1`, ou l'API locale en Docker
Compose (`README.md`, `bascule-api-reelle.md`).
