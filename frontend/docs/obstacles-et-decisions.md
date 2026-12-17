# Obstacles rencontrés et décisions (frontend, M5)

Chaque entrée : le problème, sa cause, la solution retenue. Les points qui demandent l'avis de l'équipe sont
regroupés à la fin.

## Obstacles

### 1. Pas de script `lint` (M5.3)

**Cause :** Next.js 16 a supprimé `next lint` ; le squelette n'avait pas d'ESLint.
**Solution :** ajout de `eslint@9` et `eslint-config-next@16.4.3` (configuration « flat », `eslint.config.mjs`,
recommandée par la documentation de Next.js 16). ESLint 10 est écarté : certains plugins de `eslint-config-next`
ne le déclarent pas encore, et `npm ci` pourrait échouer sur les dépendances « peer ».

### 2. `react-hooks/set-state-in-effect` sur `useSession` (M5.3)

**Cause :** la nouvelle règle de React 19 refuse un `setState` appelé directement dans un `useEffect`.
**Solution :** la session devient un petit store externe (`subscribeSession`, `readSession`) lu avec
`useSyncExternalStore`. Côté serveur et pendant l'hydratation, la session vaut `undefined` (inconnue) :
pas d'écart d'hydratation, et pas de redirection avant d'avoir lu le stockage du navigateur.

### 3. Alerte `npm audit` modérée apportée par ESLint (M5.3)

**Cause :** `typescript-eslint` 8.72.2 (dernière version au 2026-11-14), dépendance de `eslint-config-next`,
utilise une version de `minimatch` concernée par GHSA-g3hv-75wg-m249 (déni de service par motif de fichier).
**Solution :** acceptée pour l'instant : dépendance de développement seulement (absente du build), motifs fixés
par notre configuration. `npm audit --omit=dev` : 0 vulnérabilité. À revoir à la prochaine version de
`typescript-eslint` ; SonarQube peut la signaler dans « Dependency risks » (M1, décision 0009).

### 4. Adresse de l'API écrite en dur (M5.3)

**Cause :** `config.ts` utilisait `http://localhost:8000` comme valeur par défaut, contraire à la règle « aucune
adresse dans le code ».
**Solution :** aucune valeur par défaut ; en mode réel sans variable, erreur `CONFIG_ERROR` explicite.

### 5. Vitest « failed to find the runner » sous Windows (M5.4)

**Cause :** VS Code ouvre le terminal sur `c:\Users\…` (lecteur en minuscule) ; Vitest charge alors deux fois son
propre module (`c:` et `C:`). Sous Linux (CI) le problème n'existe pas.
**Solution :** lancer `npm test` depuis un terminal dont le chemin commence par `C:\` (`cd C:\Users\…\frontend`).
Aucun contournement dans le code.

### 6. Code du mock présent dans le build réel (M5.4)

**Cause :** Turbopack ne propage pas la constante `MOCK` (importée de `config.ts`) d'un module à l'autre : l'import
dynamique du mock restait dans le build, avec les mots de passe de démo, même avec `NEXT_PUBLIC_MOCK=0`.
**Solution :** `api.ts` lit `process.env.NEXT_PUBLIC_MOCK` à l'endroit même de l'import ; Next.js la remplace par
sa valeur et l'import disparaît du build réel (vérifié dans `.next/static`).

### 7. Tests du frontend absents (M5.4)

**Cause :** `AGENTS.md` demande des tests pour chaque bloc modifié ; le frontend n'en avait aucun.
**Solution :** Vitest 5 (dépendance de développement, environnement Node, sans navigateur) pour la logique :
client mock, erreurs, validations. Les composants React sont vérifiés à la main et par captures (M5.8).

### 8. `useSearchParams` et pré-rendu de `/login` (M5.5)

**Cause :** Next.js exige une frontière `Suspense` autour d'un composant client qui lit `useSearchParams` dans une
page pré-rendue, sinon le build échoue.
**Solution :** le formulaire (`LoginForm`) est rendu dans `<Suspense>` ; la page reste statique.

### 9. Texte d'alerte orange peu contrasté (M5.5)

**Cause :** `--color-warn` (#eb6834) sur fond blanc donne un contraste d'environ 3:1, insuffisant pour du petit texte.
**Solution :** nouvelle couleur `--color-warn-dark` (#a8400f, contraste supérieur à 4,5:1) pour les textes
d'erreur ; `warn` reste réservé aux surfaces et aux bordures.

### 10. « Session expirée » affiché après une déconnexion volontaire (M5.5)

**Cause :** trouvé par la vérification dans le navigateur. Si l'on se déconnecte pendant qu'un appel est en cours
(page patient : liste puis détail), l'appel suivant part sans jeton, reçoit un 401 et déclenchait le gestionnaire
de session expirée.
**Solution :** le gestionnaire ne fait rien s'il n'y a plus de session (`AuthProvider`) : un 401 sans session
n'est pas une expiration.

### 11. Pas de vidéo de test pour vérifier l'envoi (M5.6)

**Cause :** aucune vidéo dans le dépôt (`*.mp4` ignorés par Git) ni sur le poste ; le Chromium de Playwright
n'encode pas le H.264 (fichier vide malgré `isTypeSupported`).
**Solution :** vidéo de 2,5 s fabriquée dans le navigateur (canvas + `MediaRecorder`, VP9 dans un conteneur MP4),
gardée hors du dépôt ; la durée de plus de 60 s est simulée en remplaçant `HTMLMediaElement.duration` dans le
navigateur de test. Playwright est installé hors du dépôt (aucune dépendance ajoutée au projet).

### 12. Audit mobile faussé par la session par onglet (M5.8)

**Cause :** le premier audit ouvrait un nouvel onglet par page ; la session étant dans le `sessionStorage` de
l'onglet (choix voulu, M5.5), chaque page protégée redirigeait vers `/login` et l'audit ne contrôlait que la
connexion, en affichant « aucun problème ».
**Solution :** l'audit garde un onglet par rôle et vérifie l'URL de chaque page avant de la contrôler.
Conséquence à connaître : ouvrir un lien dans un nouvel onglet demande de se reconnecter.

### 13. Serveur de développement instable pendant les vérifications (M5.8)

**Cause :** `ERR_NETWORK_IO_SUSPENDED` sur `next dev` après plusieurs builds lancés en parallèle.
**Solution :** vérifications finales sur le build de production (`npm run build && npx next start`), plus
proche de Vercel et sans l'indicateur de développement.

### 14. Quality gate SonarQube en échec sur la PR M5.5

**Cause :** « Reliability Rating C on New Code » : l'import dynamique des comptes de démo (`/login`) était une
promesse sans gestion d'échec, la même règle que celle corrigée par M5.19.
**Solution :** `.catch()` ajouté (la liste est facultative, la connexion reste possible) sur la branche M5.5, puis
M5.6 à M5.8 rejouées dessus (`git rebase --update-refs`) et poussées avec `--force-with-lease`.
**À retenir :** toute promesse lancée dans un effet ou un gestionnaire d'événement a un `.catch` ou est attendue
dans un `try`.

### 15. « The last analysis has failed » sur SonarQube (PR M5.7 et M5.8)

**Cause :** plusieurs branches de la pile poussées en même temps : l'analyse automatique de Sonar échoue alors sur
l'une d'elles (ce n'est pas une alerte du code). GitHub ne permet pas de relancer ce contrôle à la main.
**Solution :** nouveau SHA sans changement de contenu (`git commit --amend --no-edit`, contenu vérifié identique),
poussé **seul** avec `--force-with-lease` : l'analyse passe. À l'avenir, pousser les branches d'une pile une par
une et attendre l'analyse.

### 16. Build refusé : version de Next.js visée par des avis de sécurité (M5.9)

**Cause :** Next.js 16.4.3 est concerné par des avis de sécurité modérés (plage 16.0.0 – 16.4.4, `npm audit`) ;
`next build` s'arrêtait une fois sur deux sur `SecurityFatalError`, ce qui aurait aussi cassé la CI.
**Solution :** mise à jour de correctif vers **16.4.6** (même version majeure et mineure, `package.json` passe de
`^16.0.0` à `^16.4.6`). `npm audit --omit=dev` : 0 vulnérabilité ; build stable. React, Tailwind et les autres
dépendances ne bougent pas.

### 17. Les résultats ne sont pas dans `GET /videos` (M5.9)

**Cause :** `VideoOut` ne contient ni le nombre de répétitions, ni le nombre de correctes, ni les erreurs ; le
tableau du kiné en a besoin pour chaque vidéo.
**Solution :** `GET /videos/{id}` seulement pour les vidéos terminées affichées, 3 requêtes au plus en même temps,
cache sans rechargement (`lib/video-details.ts`). Coût : une requête par vidéo terminée à la première ouverture.
**Proposition à M4 (C2 v1.1, rétrocompatible) :** ajouter à `VideoOut` deux champs facultatifs, remplis quand
l'analyse est terminée : `repetitions: int | None = None` et `correct: int | None = None` (éventuellement
`error_codes: list[str] = []`). Le tableau se passerait alors des appels de détail.

### 18. Pas d'information « vue / non vue » dans l'API (M5.9)

**Cause :** T-03 demande de signaler les nouvelles vidéos au kiné ; C2 ne prévoit rien.
**Solution :** identifiants des vidéos terminées déjà consultées, par kiné et par patient, dans le `localStorage`
(`lib/seen-videos.ts`). Limites : propre à l'appareil, perdu si l'on efface les données du site (détail :
espace-kine.md). **Proposition à M4 :** un champ `seen_by_kine: bool` dans `VideoOut` (côté kiné) et une route
`POST /videos/{id}/seen`, ou une date `analyzed_at` pour au moins comparer à la dernière visite.

### 19. Ni programme, ni date de suivi, ni pathologie lisibles par le kiné (M5.9)

**Cause :** `GET /kine/patients` renvoie `UserOut` (nom, e-mail, rôle, actif). C2 n'a pas de `GET` du programme
d'un patient pour le kiné (seulement `PUT /kine/patients/{id}/program` et `GET /me/program` pour le patient), ni
de date de début de suivi ; la pathologie n'existe nulle part (et relève d'une donnée médicale hors périmètre).
**Solution :** rien n'est inventé ; ligne secondaire = dernière vidéo, sinon e-mail. **Proposition à M4 pour
M5.10 :** `GET /kine/patients/{id}/program` → `Program` ; éventuellement `linked_at` (date du rattachement) dans
la réponse de `GET /kine/patients`.

### 20. Défilement horizontal de l'espace kiné à 360 et 768 px (M5.9)

**Cause :** trouvé par l'audit. À 360 px, la colonne `aside` de la grille gardait la largeur de son contenu
tronqué (`min-width: auto`) ; à 768 px, le tableau à 6 colonnes ne tenait pas à côté de la colonne des patients.
**Solution :** `min-w-0` sur la colonne ; tableau à partir de 1024 px seulement (cartes en dessous), dans un
conteneur `overflow-x-auto` par sécurité.

### 21. Alerte SonarQube S6819 (`role="status"`) (M5.9)

**Cause :** Sonar demande l'élément `<output>` plutôt que `role="status"`.
**Solution :** remplacement dans tout le frontend (8 endroits, même rôle pour les lecteurs d'écran) ; ternaire
imbriqué de `resolveMediaUrl` (S3358) réécrit au passage.

### 22. Le kiné ne peut pas lire le programme actuel d'un patient (M5.10)

**Cause :** C2 v1.0 n'a que `PUT /kine/patients/{id}/program` côté kiné (et `GET /me/program` pour le patient).
Le formulaire « Programme » ne peut donc pas montrer ce qui est en place, et un `PUT` remplace tout le programme.
**Solution, sans inventer de route :** une seule fonction du client, `api.getPatientProgram(patientId)`, renvoie
`{ kind: "program" | "none" | "unknown" }` :
- **mock** : programme courant du mock (`seed.json`, puis ceux enregistrés dans l'onglet), comme le ferait une
  future route ;
- **réel** : dernier `Program` renvoyé par un `PUT` dans cet onglet et cette session (mémoire seulement), sinon
  `unknown` : formulaire vide et avertissement « Le programme actuel du patient ne peut pas être affiché ;
  l'enregistrement remplacera son programme. »
Le jour où la route existe, seule `getPatientProgram` de `lib/api-http.ts` change (`NOT_FOUND` → `none`).

**Proposition à M4 (PR « contrat », C2 v1.1, ajout compatible) :**

> **C2 v1.1 — lecture du programme d'un patient par son kiné.** Ajout de la route
> `GET /kine/patients/{id}/program` → `Program` (rôle kiné ; patient rattaché au kiné connecté, sinon `NOT_FOUND`
> comme les autres routes du kiné ; `NOT_FOUND` aussi si le patient n'a pas encore de programme). Aucun modèle
> nouveau ni modifié : réponse identique à `GET /me/program`. Motif : le kiné doit voir le programme qu'il
> modifie (M5.10) ; aujourd'hui un `PUT` écrase un programme qu'il ne peut pas relire. Consommateur : M5.
> Historique C2 : « 1.1 — ajout de `GET /kine/patients/{id}/program` ».

### 23. Une ligne au plus par exercice dans le programme (M5.10)

**Cause :** le contrat accepte plusieurs `ProgramItem` du même exercice ; « Squat 3 × 10 » et « Squat 4 × 8 »
en même temps seraient ambigus pour le patient.
**Décision :** le formulaire propose une ligne par exercice (`squat`, `arm_abduction`) : « + Ajouter » n'apparaît
que pour un exercice absent. Le mock, lui, accepte les doublons comme l'API (règle du contrat, pas de l'interface).
La liste vide est permise par le contrat (`items` sans minimum) : on peut tout retirer ; un message prévient que le
patient n'aura plus d'exercice.

### 24. Pas de modification ni de suppression d'un commentaire (M5.10)

**Cause :** C2 n'a que `POST /videos/{id}/comments`.
**Décision :** aucun bouton « Modifier » ou « Supprimer » ; le texte est vérifié avant l'envoi (obligatoire,
espaces seuls refusés, 2000 caractères au plus comptés comme l'API, en caractères Unicode). Le commentaire est
permis quel que soit le statut de la vidéo (le contrat ne l'interdit pas) : sur une vidéo en cours, une simple
mention le signale. Si l'équipe le demande, une route `DELETE /videos/{id}/comments/{comment_id}` serait à
ajouter dans C2.

### 25. Routes M4.11 pas encore livrées ; « Mon programme » absent de l'espace patient (M5.10)

**Cause :** le backend a les tables `comments` et `programs` mais pas encore les routes (M4.11) : en mode réel,
`POST /videos/{id}/comments`, `PUT /kine/patients/{id}/program` et `GET /me/program` répondent `NOT_FOUND`.
Par ailleurs, la carte « Mon programme » du patient n'existait pas (reportée en M5.3–M5.8).
**Solution :** le mode mock sert de référence (mêmes règles et erreurs : 401, 403, 422, 404, dans l'ordre de
FastAPI) ; carte « Mon programme » ajoutée sur `/patient` (`GET /me/program`, `NOT_FOUND` affiché comme « pas
encore d'exercice »), avec un lien « Filmer cet exercice » qui présélectionne l'exercice à l'envoi. À vérifier
sur l'API réelle en M5.11 : code renvoyé quand le patient n'a pas de programme (supposé `NOT_FOUND`).

### 26. API en Docker : analyses en échec et messages génériques ; `.env` racine non créé (M5.11)

**Constat (lecture de `infra/backend.Dockerfile`) :** l'image du backend ne copie ni `ai/` ni `data/catalogs/`. Dans
le Compose, chaque analyse finit donc `failed` (`INTERNAL_ERROR`, module d'analyse introuvable) et tous les messages
de correction sont génériques. M1 l'a noté comme prochaine étape (journal M1 du 25 novembre).
**Pour M5.11 :** l'API a été lancée **sans Docker** (méthode de `backend/README.md` : uvicorn, SQLite,
`AI_MODE=stub`, `DEMO_MODE=1`), configuration et environnement Python hors du dépôt. Le parcours Compose complet
n'a pas été rejoué : la création du `.env` racine (avec une clé JWT générée) a été refusée par le contrôle des
permissions de la session ; à refaire par M5 ou M1 une fois l'image corrigée.

### 27. Envoi refusé pour un exercice hors programme (409 `EXERCISE_NOT_IN_PROGRAM`) (M5.11)

**Cause :** règle de l'API ajoutée en M4.11 (« le kiné prescrit d'abord ») ; C2 ne la décrit pas (le code reste
libre dans `ApiError`).
**Solution :** la page d'envoi lit `GET /me/program` : les exercices absents sont grisés « (pas dans votre
programme) », le seul exercice prescrit est choisi d'office, et sans programme l'envoi est bloqué avec un message.
Le 409 reste traduit (« Cet exercice ne fait pas partie de votre programme… ») au cas où le programme change entre-
temps. Le mock applique la même règle. Si le programme ne peut pas être lu, rien n'est grisé : l'API décide.
**Pour M4 :** inscrire cette règle et le code dans C2 (texte de la route `POST /videos`).

### 28. Identifiant de vidéo mal formé : 422 au lieu de 404 (M5.11)

**Cause :** `GET /videos/{id}` valide l'UUID avant la route : `/patient/videos/abc` reçoit 422
`VALIDATION_ERROR` (« video_id : Input should be a valid UUID… »), message technique affiché tel quel.
**Solution :** `videoLoadErrorMessage` (page de résultat) traduit 404 et 422 par « Cette vidéo est introuvable, ou
vous n'y avez pas accès. ». Comportement acceptable côté API ; rien à demander.

### 29. Session expirée : le message « session expirée » se perdait (M5.11)

**Cause :** invisible en mode démo (jetons qui n'expirent pas). Sur un 401, l'AuthProvider effaçait la session puis
allait vers `/login?expired=1`, mais la garde d'accès (`RoleGuard`), réveillée par la disparition de la session,
remplaçait aussitôt l'adresse par `/login`.
**Solution :** `clearSession("expired")` retient la raison avant de prévenir les abonnés ; `loginPath()` donne la
même adresse aux deux (`/login?expired=1`). Test ajouté ; vérifié dans le navigateur avec un jeton invalide.

### 30. Vidéo annotée pas encore servie par l'API (M5.11)

**Cause :** `annotated_video_url` vaut toujours `null` (M4.10).
**Solution :** emplacement « La vidéo annotée n'est pas encore disponible pour cette analyse. » (déjà prévu). Un
chemin relatif ou une URL complète seront gérés sans changement (`resolveMediaUrl`).
**Pour M4 :** une balise `<video>` ne peut pas envoyer `Authorization: Bearer`. Servir la vidéo par une **URL
signée temporaire** (jeton court dans l'adresse) ou une route qui accepte ce jeton ; sinon le frontend devra
télécharger tout le fichier avant de le lire.

### 31. `GET /admin/usage` pas encore livré (M5.11)

**Cause :** route de C2 absente de l'API (prochaine étape de M4) ; la page admin affichait « Ressource
introuvable » sans bouton.
**Solution :** page admin sur `usePolledData` : « Les statistiques d'utilisation ne sont pas encore disponibles sur
ce serveur. » + « Réessayer ». Les autres erreurs suivent les messages communs.

### 32. `GET /kine/patients/{id}/program` existe dans l'API mais pas dans C2 (M5.11)

**Cause :** ajoutée par M4.11 (« à inscrire dans C2 par une PR contrat validée par M5 »).
**Décision :** le frontend ne l'utilise pas tant que C2 ne la décrit pas (règle des contrats figés) : en mode réel,
le kiné voit l'avertissement « programme actuel illisible » jusqu'au premier enregistrement. M5 valide la
proposition de l'obstacle 22 : dès que la PR « contrat » C2 v1.1 est fusionnée, seule `getPatientProgram` de
`lib/api-http.ts` change (`request<Program>` ; `NOT_FOUND` → `none`).

### 33. L'API de la VM est hors ligne : vérifications en ligne reportées (M5.12)

**Constat (29 novembre 2026) :** `https://coach-kine.francecentral.cloudapp.azure.com/health` ne répond pas (délai
dépassé sur 443 et 80) alors que le nom DNS répond (20.111.27.123) : VM Spot arrêtée (arrêt automatique à 23:00 UTC,
ou reprise par Azure) ou API pas encore déployée (M1.11, M4.13, M1.16 non faits).
**Conséquence :** `openapi.json`, `smoke-api.mjs`, CORS depuis l'origine Vercel et parcours en ligne non faits.
**Solution :** tout ce qui ne dépend pas de l'API est vérifié (builds, en-têtes, build réel servi en local avec
l'adresse HTTPS de la VM) ; la liste des vérifications en ligne est prête (`deploiement-vercel.md`) et sera faite
quand M1 aura démarré la VM et basculé `NEXT_PUBLIC_MOCK=0`.

### 34. Contenu mixte : l'API doit être en HTTPS (M5.12)

**Cause :** une page servie en HTTPS (Vercel) ne peut pas appeler une API en `http://` : le navigateur bloque la
requête, ce qui ressemblerait à un serveur injoignable.
**Solution :** `configProblem` refuse une adresse en `http://` hors machine locale (`localhost`, `127.x`, `[::1]`
restent permis pour le développement) et affiche le bandeau « doit commencer par https:// » dès l'ouverture. Tests
ajoutés.

### 35. Mots de passe de démo visibles et valables sur l'API publique (M5.12)

**Cause :** en mode démo (`NEXT_PUBLIC_MOCK=1`, aujourd'hui en production, et sur les préversions avec l'option a),
la page de connexion affiche les comptes de `seed.json` avec leurs mots de passe, ce qui est voulu pour une démo sans
API. Si l'API de la VM tourne avec `DEMO_MODE=1`, ces mots de passe ouvrent les comptes de l'API publique.
**Solution :** en mode réel, le build ne contient ni les comptes ni les mots de passe (vérifié). Côté VM : `DEMO_MODE=0`
ou d'autres mots de passe (M1, M4 ; déjà relevé par M1 dans `infra/README.md`).

### 36. Préversions Vercel et CORS (M5.12)

**Cause :** l'adresse d'une préversion change à chaque déploiement ; `ALLOWED_ORIGINS` ne contient que des origines
exactes.
**Proposition à M1 :** option (a), préversions en mode démo (`NEXT_PUBLIC_MOCK=1` en Preview) : démo complète sans API
ni CORS. Option (b), préversions sur l'API réelle : il faudrait ajouter chaque adresse à `ALLOWED_ORIGINS`.

### 37. Pas de Content-Security-Policy pour l'instant (M5.12)

**Cause :** une CSP doit autoriser l'API (`connect-src`, `media-src`) et se tester en vrai ; l'API n'est pas en ligne.
**Décision :** en-têtes simples seulement (`nosniff`, `Referrer-Policy`, `X-Frame-Options: DENY`,
`Permissions-Policy`) ; CSP à ajouter après la vérification en ligne, construite depuis `NEXT_PUBLIC_API_URL`.

### 38. Maquettes hors du dossier prévu (refonte)

**Constat :** `refonte-design/maquettes/` était vide ; les 5 maquettes portant les noms attendus étaient dans le
dossier Téléchargements. **Solution :** utilisées depuis Téléchargements, en lecture seule, avec l'accord de M5 ;
rien n'est copié dans le dépôt.

### 39. Prototype non conforme aux contrats (refonte)

**Constat :** le prototype v0.2 suppose d'autres routes, d'autres codes d'erreur (minuscules), un exercice
`abduction`, une courbe d'angle échantillonnée, un objectif chiffré, des pathologies, des minutes par kiné et des
données de démo inventées. **Décision :** apparence reprise, code non copié ; chaque écart est traité dans le
tableau « élément du design → source → décision » de [refonte-interface.md](refonte-interface.md).

### 40. Gestion des comptes admin bloquée par le contrat (refonte)

**Cause :** C2 cite `GET` et `PATCH /admin/users` sans format ; M4 ne les a pas faites (journal M4, M4.12) car
`UserOut.full_name` donnerait le nom des patients, interdit sur `/admin/*`. **Décision :** page « Comptes »
d'attente, sans données simulées ; kinés désignés « Kiné 1, 2… » dans les statistiques. À faire avec M5.13 après
la PR « contrat » M4.17.

### 41. Rose et contraste (refonte)

**Cause :** du texte blanc sur le rose de la maquette (`#D63A6E`) n'atteint que 4,1:1. **Solution :** le rose clair
reste pour les bandes et les parties du corps ; tout texte sur rose (pastilles « Nouvelle », numéros, matrice)
utilise le rose foncé `#B02457` (≈ 6:1).

### 42. Tableau caché trop large à 360 px (refonte)

**Cause :** l'audit a trouvé un défilement horizontal sur `/admin` à 360 px : une `<table class="sr-only">` ignore
la largeur de 1 px. **Solution :** tableau enveloppé dans un bloc `sr-only`.

## Décisions

| Sujet | Décision | Pourquoi |
|---|---|---|
| Copie des exemples des contrats | Garder `scripts/sync-contracts.mjs` → `src/mocks/` (hors Git), lancé avant `dev`, `build`, `typecheck` | Déjà en place (M5.2) ; Turbopack n'importe pas de fichier hors du projet de façon fiable ; la copie est toujours à jour |
| Choix de l'implémentation | Interface `ApiBackend` + deux implémentations, `api` comme façade | Les pages ne savent pas si elles parlent au mock ; même code dans les deux modes |
| Champs multipart | `file` et `exercise` | Seuls noms présents dans le squelette ; C2 ne les fixe pas (à confirmer par M4) |
| Stockage de la session | `sessionStorage`, jeton + `UserOut` | Pas de cookie possible sans changer C2 ; limité à l'onglet (téléphone partagé) ; voir authentification.md |
| Garde d'accès | Composant `RoleGuard` dans chaque layout, pas de `proxy.ts` | `proxy.ts` ne lit que les cookies |
| Taille maximale | 50 × 1024 × 1024 octets | « Mo » au sens des explorateurs de fichiers ; à aligner avec le contrôle de M4 (M4.6) |
| Durée illisible dans le navigateur | Envoi permis avec avertissement | L'API et l'IA contrôlent la durée ; bloquer empêcherait des vidéos valides (MOV HEVC sur ordinateur) |
| Bouton « Filmer maintenant » | Affiché seulement sur écran tactile | Sur ordinateur, `capture` est ignoré : deux boutons identiques prêteraient à confusion |
| Rafraîchissement | Polling 5 s par `setTimeout` relancé après chaque réponse, seulement si une vidéo est en cours | Simple, pas de requêtes empilées, s'arrête seul ; pas de WebSocket dans C2 |
| Feedback manquant | Libellé de repli générique, pas de copie du catalogue C5 | Les messages viennent du backend (C5) |
| Nom des branches | `m5/M5.x-description` | Format des autres membres (`m2/M2.8-comptage`) |
| Route du résultat côté kiné | `/kine/patients/[patientId]/videos/[videoId]` | Retour et nom du patient dans l'adresse ; vérification que la vidéo est bien à ce patient |
| Données de l'espace kiné | Un seul `KineDataProvider` (patients + vidéos) pour la colonne et la page | Pas de double chargement ; rafraîchissement commun |
| Nouvelles vidéos | Identifiants vus dans le `localStorage`, par kiné et par patient | L'API n'a pas l'information ; la date d'envoi ne suffit pas (analyse terminée après la visite) |
| Feedback du mock | Construit depuis les catalogues C5 convertis par `sync-contracts.mjs` | Une seule source pour les messages ; aucun texte recopié à la main |
| Largeur du contenu | `max-w-6xl` pour l'en-tête et le kiné, `max-w-4xl` gardé pour patient et admin | Le tableau du kiné a besoin de place ; les autres pages restent lisibles |
| Bornes de saisie (programme, commentaire) | Lues dans `contracts/schemas/` par `sync-contracts.mjs` (`src/mocks/contract-limits.json`), exposées par `lib/contract-limits.ts` | Une seule source : les nombres du contrat ne sont recopiés nulle part ; un test vérifie les valeurs |
| Lecture du programme par le kiné | `api.getPatientProgram` : mock = programme du mock, réel = dernier `PUT` de l'onglet, sinon avertissement | Pas de route dans C2 v1.0 (obstacle 22) ; un seul endroit à brancher |
| Programme : une ligne par exercice | Formulaire limité à une ligne `squat` et une ligne `arm_abduction` | Éviter deux prescriptions contradictoires (obstacle 23) |
| Modifications non enregistrées | `LeaveGuard` : `beforeunload` + boîte de dialogue `<dialog>` sur les liens internes | Next.js n'a pas d'événement de changement de page ; pas de `confirm()` (bloquant, peu accessible) |
| Commentaire depuis la fiche patient | Carte « Commenter la séance du … » avec choix de la séance, en plus de la page du résultat | Maquette de l'équipe ; même composant `CommentForm` aux deux endroits |
| Messages « serveur indisponible » | Un seul message pour réseau coupé, délai dépassé (20 s) et 502 / 503 / 504 : « Le serveur ne répond pas ; il est peut-être en train de démarrer… » (`commonErrorMessage`) | L'utilisateur ne peut pas distinguer ces cas ; une API qui redémarre sur la VM répond d'abord 502 |
| Délai des requêtes JSON | 20 s (`AbortSignal.timeout`), pas de délai pour l'envoi de vidéo | Éviter une attente sans fin ; un envoi lent mais en cours ne doit pas être coupé |
| Exercices proposés à l'envoi | Seulement ceux du programme (`GET /me/program`), sinon rien n'est restreint | Règle de l'API (409) ; le patient ne perd pas son envoi |
| Déploiement de l'interface | Déploiement Git par Vercel (préversion par branche, production à la fusion sur `main`), aucune CLI | Le projet est relié au dépôt par M1, seul membre du projet (plan Hobby) ; pas de jeton à gérer |
| Fichiers générés au build Vercel | `npm run sync` gardé au build (option « fichiers hors du dossier racine » activée) plutôt que commiter `src/mocks/` | Copie toujours à jour des contrats ; un build sans `contracts/` échoue clairement |
| En-têtes de sécurité | `nosniff`, `Referrer-Policy`, `X-Frame-Options: DENY`, `Permissions-Policy` (caméra pour le site), sans `X-Powered-By` ; pas de CSP | Protections simples sans risque de casser l'application ; CSP à tester avec l'API en ligne |
| Adresse de l'API | `https://` obligatoire hors machine locale | Contenu mixte bloqué par le navigateur depuis Vercel |
| Refonte v0.2 | Apparence du prototype appliquée au code existant ; aucune route, donnée ni authentification du prototype | Contrats figés ; architecture de M5.3 à M5.12 éprouvée en mock et en réel |
| Silhouettes | Schéma calculé depuis l'exercice, `key_angle_deg` et les codes C5, annoncé comme tel | Pas de pose réelle dans C4 ; aucune donnée inventée |
| Jauge de l'angle | Échelle neutre (bornes de l'articulation), sans objectif | Aucun seuil par exercice dans les contrats |
| Police | `@fontsource-variable/archivo` (seule dépendance ajoutée) | Police embarquée : pas d'appel à Google Fonts au build ni dans le navigateur |
| Route hors contrat | `GET /kine/patients/{id}/program` non utilisée tant que C2 ne la décrit pas | Contrats figés : la PR « contrat » d'abord |
| Configuration | Bandeau « Configuration incomplète » si `NEXT_PUBLIC_MOCK=0` sans adresse http(s) valide | Erreur visible dès l'ouverture au lieu d'échecs à chaque appel |
| État écrit par le mock | `sessionStorage` de l'onglet (`mock/tab-store.ts`) pour envois, commentaires et programmes | Le patient voit, dans le même onglet, ce que le kiné vient d'écrire ; rien ne persiste après fermeture |

## Points pour l'équipe

- **M3, M2, M4 (refonte)** — propositions : `angle_trace` facultatif par répétition (C4 v1.1) pour une vraie courbe ;
  seuil de référence par exercice, validé par un kiné, pour un objectif sur la jauge ; `minutes_analyzed` dans
  `KineUsage` et format de `/admin/users` avec le nom des kinés seulement (M4.17). Détail : `refonte-interface.md`.

- **M1 (M5.12)** — (1) démarrer la VM et mettre l'API en ligne (M1.11, M1.16) ; (2) sur la VM :
  `ALLOWED_ORIGINS=https://coach-kine.vercel.app` et `DEMO_MODE=0` (ou d'autres mots de passe) ; (3) dans Vercel :
  `NEXT_PUBLIC_MOCK=0` en Production, Preview en mode démo (option a), Install Command `npm ci`, Node 22, option
  « fichiers hors du dossier racine » activée, puis Redeploy. Détail : `deploiement-vercel.md`.
- **M4 (M5.12)** — `DEMO_MODE=0` en ligne (ou comptes de démo avec d'autres mots de passe) ; si une CSP est ajoutée,
  la vidéo annotée devra venir d'une adresse connue (URL signée sur le domaine de l'API).

- **M4 (M5.11)** — (1) inscrire `GET /kine/patients/{id}/program` dans C2 (PR « contrat », validée par M5) et la
  règle 409 `EXERCISE_NOT_IN_PROGRAM` de `POST /videos` ; (2) vidéo annotée : URL signée temporaire, une balise
  `<video>` ne peut pas envoyer `Authorization` ; (3) `GET /admin/usage` attendu par la page admin. Le reste de
  l'API correspond à C2 (tableau dans `bascule-api-reelle.md`).
- **M1 (M5.11)** — (1) `infra/backend.Dockerfile` : `COPY ai/` et `COPY data/catalogs/`, sinon toutes les analyses
  échouent dans le Compose ; (2) Vercel : `NEXT_PUBLIC_MOCK=0` et `NEXT_PUBLIC_API_URL=https://<API_DOMAIN>`
  (Production et Preview), `ALLOWED_ORIGINS` de l'API = adresse Vercel exacte ; (3) pas de Dockerfile du frontend :
  s'il est écrit, passer `NEXT_PUBLIC_*` en arguments de build, avec une adresse vue par le navigateur.

- **M4 (M5.10)** — M4.11 : `POST /videos/{id}/comments` (`CommentIn` → `CommentOut`), `PUT /kine/patients/{id}/program`
  (liste de `ProgramItem` → `Program`, remplace tout) et `GET /me/program` sont attendus tels que dans C2. Le
  frontend suppose : 403 `FORBIDDEN` pour un autre rôle, 404 `NOT_FOUND` pour une vidéo ou un patient qui n'est
  pas au kiné, 422 `VALIDATION_ERROR` hors bornes, 404 pour `GET /me/program` sans programme. PR « contrat »
  proposée : `GET /kine/patients/{id}/program` (obstacle 22).

- **M4 (M5.9)** — propositions C2 v1.1, toutes rétrocompatibles (champs facultatifs) : `repetitions` et `correct`
  dans `VideoOut` (obstacle 17) ; information « vue par le kiné » ou `analyzed_at` (obstacle 18) ;
  `GET /kine/patients/{id}/program` et `linked_at` pour M5.10 (obstacle 19). M5.9 fonctionne sans elles.
- **M4 (M5.9)** — `GET /videos/{id}` (M4.10) est attendu par la page résultat et par le tableau du kiné ; même
  format `VideoDetail` que l'exemple `video_detail.json`. `GET /videos` côté kiné doit garder le tri « plus
  récentes d'abord ».

- **M4** — `POST /videos` : confirmer les noms des champs multipart (`file`, `exercise`). Toutes les erreurs, y
  compris les 422 de validation de FastAPI, doivent suivre `ApiError` `{ code, detail }` (le client sait lire
  `{ detail }` en secours). Publier la liste des `code` utilisés (`INVALID_CREDENTIALS`, `ACCOUNT_DISABLED`…).
- **M1** — ajouter `npm test` au job « Frontend » de la CI.
- **M4** — taille maximale : le frontend refuse au-delà de 50 × 1024 × 1024 octets ; utiliser la même valeur dans
  `POST /videos` (sinon un fichier accepté ici pourrait être refusé par l'API, ou l'inverse). Durée : même règle
  que l'IA (arrondi au dixième).
- **M4** — vidéo annotée : `<video src>` ne peut pas envoyer `Authorization: Bearer`. Prévoir une URL signée
  temporaire dans `annotated_video_url` (Supabase Storage), ou une route publique à jeton dans l'URL.
- **Équipe (réunion)** — valider la consigne de cadrage du squat (« de face, légèrement de biais », M2) et le texte
  du consentement de l'écran d'envoi.

- **M1** — ajouter `npm run lint` au job « Frontend » de `.github/workflows/ci.yml` (je ne modifie pas `.github/`).
- **M1** — Docker (`infra/frontend.Dockerfile`, Sprint 2) : le build lance `npm run sync`, qui lit
  `../contracts/` ; le contexte de build doit donc être la racine du dépôt. Sur Vercel, garder l'option
  « Include files outside the Root Directory » activée (valeur par défaut) pour la même raison.
