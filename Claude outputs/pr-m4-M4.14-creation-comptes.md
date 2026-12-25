Titre : M4.14 - Commande de création de comptes (python -m app.create_user)

## Quoi et pourquoi

Débloque M1.16. En ligne (`DEMO_MODE=0`), l'API ne créait aucun compte avec mot de passe, et un patient ajouté par son kiné
n'en avait pas : personne ne pouvait se connecter depuis Vercel. Tâche de M4 reprise par M1 (M4 indisponible) :
**relecture de M4 demandée**, puisque la PR touche `backend/`.

## Ce qui a changé

- **`backend/app/create_user.py`** (nouveau) :
  - `python -m app.create_user <e-mail> --role <patient|kine|admin> --name "<nom>"` crée un compte ;
  - `python -m app.create_user <e-mail>` donne un nouveau mot de passe à un compte existant (patient ajouté par son kiné).
  - Mot de passe saisi deux fois, sans affichage : 12 caractères au moins, 72 octets au plus (bcrypt), ceux de
    `seed.json` refusés, pas d'option `--password`.
  - Rôle et nom d'un compte existant jamais changés (la gestion des comptes reste à `/admin/users`, M4.17).
  - Tables créées si elles manquent.
- **`backend/app/repository.py`** : `open_repository(engine)`, pour une commande hors de l'API (le test « aucun SQL hors
  de `repository.py` » couvre la commande).
- **`backend/tests/test_create_user.py`** (nouveau, 18 tests), dont le parcours en ligne : kiné créé par la commande,
  connexion par l'API, patient ajouté par le kiné, mot de passe du patient, connexion du patient.
- **`backend/README.md`**, **`infra/README.md`** (étape 4 de la bascule sur l'API de la VM), **`sprint-2.md`** et
  **`sprint-3.md`** (M4.14 cochée, revue du Sprint 2 mise à jour), **`docs/journal/M1.md`**.

## Tests

- `pytest` (backend) : 218 réussis sur SQLite et sur PostgreSQL 16.16 ; `ruff check .` propre.
- Contre-épreuve : 6 erreurs introduites volontairement, toutes détectées par les tests.
- Essai dans l'image du backend avec PostgreSQL 16, `DEMO_MODE=0` et une base vide, saisie dans un vrai terminal
  (`docker compose exec`) : kiné créé puis connecté ; patient ajouté par le kiné, refusé (401) puis connecté (200) après
  la commande ; saisies différentes refusées ; mot de passe jamais affiché ; comptes conservés après recréation du
  conteneur de l'API.

## Vérifications

- [ ] Je n'ai modifié que mes propres dossiers (voir `.github/CODEOWNERS`) : non, `backend/` est à M4 (tâche reprise
      par M1, relecture de M4 demandée) ; `docs/` et `infra/` sont à M1
- [x] J'ai ajouté une entrée dans `docs/journal/M1.md`
- [x] Les tests passent en local (`pytest`) et `ruff check .` ne signale rien
- [ ] Aucune nouvelle alerte SonarQube Cloud sur la PR (ou alerte acceptée avec un commentaire, décision 0009) : à
      vérifier après l'analyse de la PR
- [x] Contrat modifié ? Non (`EMAIL_PATTERN`, `Role` et `SeedData` importés de `coach_contracts`)
- [x] Décision structurante ? Non
