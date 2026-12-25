Titre : M1.14 - Déploiement continu par un exécuteur GitHub sur la VM

## Quoi et pourquoi

M1.14 : à chaque fusion sur `main`, après les tests, la VM Azure se met à jour seule. Le port 22 n'acceptant que
les adresses de M1 (M1.13), GitHub Actions ne peut pas s'y connecter en SSH : un exécuteur GitHub installé sur la VM
va chercher le job de déploiement chez GitHub, sans aucun port à ouvrir (décision 0013).

## Ce qui a changé

- **`.github/workflows/ci.yml`** : étape 4, job `deploy` (pour `main` seulement, après `frontend`, `backend` et `ai`,
  jamais pour une pull request) sur l'exécuteur `coach-kine-vm` : copie du code dans `/opt/coach-kine` sans toucher
  au `.env`, `docker compose up -d --build --wait`, vérification de la base, du stockage et du HTTPS, suppression
  de l'image précédente ; `permissions: contents: read`. Bouton « Run workflow » pour relancer à la main.
- **`infra/vm/install-runner.sh`** (nouveau) : utilisateur `deploy` (groupe `docker`, sans `sudo`), exécuteur
  2.339.0 à l'empreinte SHA-256 vérifiée, jeton saisi sans affichage, service systemd.
- **`infra/vm/check.sh`** : vérifie aussi l'exécuteur et le propriétaire de `/opt/coach-kine`.
- **`docs/decisions/0013-…`** (nouvelle, Proposée) ; **0010** et **`infra/README.md`** mis à jour (« Déploiement
  continu » ; plus de clé de déploiement ni de secret SSH).
- **`docs/journal/M1.md`** : entrée M1.14.

## Tests

- Copie du déploiement essayée en local : `.env` gardé, fichier obsolète supprimé, `.git` non copié, `APP_DIR`
  vide refusé avant toute copie.
- Sur la VM : exécuteur `coach-kine-vm` « online » dans GitHub (étiquettes `self-hosted`, `Linux`, `X64`,
  `coach-kine-vm`), service actif sous `deploy` et lancé au démarrage ; `sudo infra/vm/check.sh` → 0 échec.
- Le job `deploy` lui-même ne peut tourner que sur `main` : son premier passage, à la fusion de cette PR, sert de
  test (M1.14 cochée ensuite).

## Pour l'équipe

- **Tous** : ne jamais viser `self-hosted` ou `coach-kine-vm` ailleurs que dans le job `deploy` (décision 0013) ;
  après cette PR, chaque fusion sur `main` est en ligne quelques minutes plus tard si la VM est allumée.
- **Tous** : décision 0013 à valider en équipe avec 0011 et 0012 (M1.17).

## Vérifications

- [x] Je n'ai modifié que mes propres dossiers (voir `.github/CODEOWNERS`) : `.github/`, `infra/`, `docs/`
- [x] J'ai ajouté une entrée dans `docs/journal/M1.md`
- [x] Les tests passent en local (`pytest`) et `ruff check .` ne signale rien : aucun fichier Python modifié ;
  YAML de la CI relu, scripts vérifiés (`bash -n`), copie essayée en local, exécuteur vérifié sur la VM
- [ ] Aucune nouvelle alerte SonarQube Cloud sur la PR (ou alerte acceptée avec un commentaire, décision 0009)
- [x] Contrat modifié ? Non
- [x] Décision structurante ? Oui : nouvelle fiche `docs/decisions/0013-deploiement-par-executeur-github-sur-la-vm.md`
