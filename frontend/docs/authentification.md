# Authentification, session et accès par rôle

## Connexion (`/login`)

1. Le formulaire vérifie les champs avant tout appel ([`src/lib/auth.ts`](../src/lib/auth.ts)) : e-mail au format
   de `EMAIL_PATTERN` (C2), mot de passe d'au moins 8 caractères (`LoginRequest.password`). Les messages s'affichent
   sous chaque champ (`aria-invalid`, `aria-describedby`).
2. `POST /auth/login` → `TokenResponse`, puis `GET /me` avec ce jeton → `UserOut`.
3. Si `active` vaut `false`, la connexion est refusée (« compte désactivé ») et rien n'est enregistré.
4. La session `{ token, user }` est enregistrée, puis redirection : `patient → /patient`, `kine → /kine`,
   `admin → /admin` (`ROLE_HOME`).

Messages d'erreur ([`loginErrorMessage`](../src/lib/auth.ts)) :

| Cas | Message |
|---|---|
| 401 ou `INVALID_CREDENTIALS` | E-mail ou mot de passe incorrect. |
| 403, `ACCOUNT_DISABLED`, `INACTIVE_USER` | Ce compte est désactivé. Contactez votre kinésithérapeute ou l'administrateur. |
| `NETWORK_ERROR` (pas de réponse, CORS) | Le serveur est injoignable. Vérifiez votre connexion Internet puis réessayez. |
| `CONFIG_ERROR` | Application mal configurée : adresse de l'API manquante. |
| 422 | E-mail ou mot de passe au mauvais format. |
| 5xx | Le serveur a rencontré une erreur. Réessayez dans un instant. |

C2 ne fixe pas la liste des codes d'erreur : les codes du compte désactivé sont à confirmer par M4.

**Mode mock uniquement :** la page affiche les 4 comptes de `seed.json` ; toucher un compte remplit le formulaire.
Cette liste est chargée par import dynamique et n'existe pas dans le build réel.

## Session

[`src/lib/session.ts`](../src/lib/session.ts) est le module unique : `saveSession`, `readSession`, `clearSession`,
`subscribeSession`. [`AuthProvider`](../src/components/auth/AuthProvider.tsx) (dans `app/layout.tsx`) l'expose
aux composants par `useAuth()` : `session`, `login(email, password)`, `logout()`.

`session` vaut `undefined` côté serveur et pendant l'hydratation (pas encore lue), `null` si personne n'est
connecté. React la lit avec `useSyncExternalStore` : pas d'écart d'hydratation, pas de redirection prématurée.

### Choix du stockage : `sessionStorage`

| Option | Pour | Contre | Retenue |
|---|---|---|---|
| `sessionStorage` | propre à l'onglet, effacé à sa fermeture ; jamais envoyé automatiquement (pas de CSRF) | lisible par un script injecté (XSS) ; une session par onglet | **oui** |
| `localStorage` | survit à la fermeture du navigateur | même risque XSS, et jeton conservé plus longtemps sur un téléphone partagé | non |
| Cookie `httpOnly` | inaccessible au JavaScript | doit être posé par l'API ; API et frontend sur deux domaines (Vercel / VM) → cookies tiers, `SameSite=None`, CSRF à gérer ; C2 renvoie le jeton dans le corps JSON | non (à rediscuter avec M4 si besoin) |

Limites assumées : un script malveillant exécuté dans la page pourrait lire le jeton. Défenses : React échappe
tout le texte affiché, aucune donnée n'est insérée en HTML brut, aucun script tiers ; la durée du jeton est
bornée côté API (`JWT_EXPIRE_MINUTES`). Le jeton n'est jamais écrit dans la console ni dans une URL.

### Session expirée

Toute réponse **401** (hors `/auth/login`) déclenche le gestionnaire enregistré par l'AuthProvider : la session
est effacée et l'utilisateur revient sur `/login?expired=1` (« Votre session a expiré. Reconnectez-vous. »).

## Garde d'accès

Chaque espace a un layout ([`app/patient/layout.tsx`](../src/app/patient/layout.tsx), `kine/`, `admin/`) qui
enveloppe ses pages dans [`RoleGuard`](../src/components/auth/RoleGuard.tsx) :

| Situation | Effet |
|---|---|
| Session pas encore lue | « Vérification de la session… » (rien d'autre n'est rendu) |
| Non connecté | redirection vers `/login` |
| Autre rôle (ex. patient sur `/kine`) | redirection vers son propre espace |
| Bon rôle | la page s'affiche |

Les pages protégées ne sont jamais rendues pour un autre rôle : leurs appels à l'API ne partent pas.
**C'est un confort d'interface, pas une sécurité** : l'API vérifie le rôle à chaque route (C2).
Pas de `proxy.ts` (ancien `middleware.ts`) : il ne voit que les cookies, et la session n'est pas dans un cookie.

`/login` renvoie un utilisateur déjà connecté vers son espace. « Se déconnecter » (en-tête) efface la session et
revient à `/login`.
