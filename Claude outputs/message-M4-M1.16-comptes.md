Salut Younes,

Pour M1.16 (premier déploiement, J17–J18), j'ai besoin d'une petite commande du backend. Le déploiement continu
marche : chaque fusion sur `main` met la VM à jour toute seule (exécuteur GitHub, décision 0013), et ton image de
M4.13 tourne en ligne.

**Le blocage.** En ligne, il faut `DEMO_MODE=0` : avec `DEMO_MODE=1`, les comptes de `seed.json` et leurs mots de
passe, écrits dans le dépôt, ouvriraient le site public. Mais avec `DEMO_MODE=0`, l'API ne crée aucun compte avec un
mot de passe : `POST /kine/patients` crée le patient avec `UNUSABLE_PASSWORD`, et `/admin/users` est prévu pour le
Sprint 3 (PR « contrat » C2). Personne ne pourrait donc se connecter.

**Proposition : M4.14 « Commande de création de comptes »** (`backend/`, sans changement de contrat), que je lance
sur la VM :

```bash
docker compose -f infra/docker-compose.prod.yml --env-file .env exec backend \
  python -m app.create_user --email kine@exemple.fr --name "Nom Prénom" --role kine
docker compose -f infra/docker-compose.prod.yml --env-file .env exec backend \
  python -m app.create_user --email patient@exemple.fr --reset-password
```

1. **Créer un compte** : `--email`, `--name`, `--role` (`patient`, `kine`, `admin`). E-mail et nom validés comme
   `PatientCreate` (C2) ; e-mail déjà pris → refus.
2. **Donner un mot de passe à un compte existant** : `--reset-password` ; sert surtout pour un patient ajouté par son
   kiné avec `POST /kine/patients`, qui n'a pas encore de mot de passe.
3. **Mot de passe** : saisi deux fois avec `getpass` (rien d'affiché), jamais en argument ni en variable
   d'environnement, pour qu'il ne reste ni dans l'historique du terminal ni dans `ps`. Refus si les deux saisies
   diffèrent, si le mot de passe est trop court (12 caractères minimum, par exemple) ou s'il dépasse
   `MAX_PASSWORD_BYTES`. Hachage avec `hash_password`, comme `seed.py`.
4. **Sortie** : « Compte créé : <e-mail> (<rôle>) » ou « Mot de passe changé : <e-mail> ». Jamais le mot de passe
   ni son empreinte. Code de sortie 1 en cas d'erreur.
5. **Base** : `DATABASE_URL` lu comme l'API, avec `Settings.from_env()`, et les mêmes `Repository` et
   `create_tables`. La commande doit marcher même si l'API n'a jamais démarré sur une base vide. Elle n'ajoute pas
   d'événement d'usage : ce n'est ni une connexion ni un envoi.
6. **Tests** (`backend/tests/test_create_user.py`) : création, puis `POST /auth/login` qui réussit ; e-mail déjà pris
   refusé ; `--reset-password` sur un patient créé par `POST /kine/patients`, puis connexion réussie ; saisies
   différentes refusées ; ni le mot de passe ni l'empreinte dans la sortie. Pour les tests, `getpass` peut être
   remplacé par une fonction injectée.
7. **Doc** : une ligne dans `backend/README.md`. J'écris la procédure de la VM dans `infra/README.md`.

Elle restera utile après le Sprint 3 : même avec `/admin/users`, il faudra toujours créer le premier compte admin.

**Calendrier** : si elle est fusionnée vers J16, je bascule la VM en `DEMO_MODE=0`, je crée les comptes de la démo et
je branche Vercel (`NEXT_PUBLIC_MOCK=0`) à J17, pour la démo de J18. Tu veux d'autres options ou un autre nom ?
