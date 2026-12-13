# 0013 — Déploiement continu par un exécuteur GitHub installé sur la VM

**Statut :** Proposée
**Date :** 2026-12-13 · **Auteur :** M1 · **Blocs concernés :** tous (déploiement de `main`), infra
**Précise :** [0010](0010-machine-virtuelle-azure.md) (« GitHub Actions, mise à jour de la VM par SSH »)

## Contexte

Les décisions 0006 et 0010 prévoyaient qu'à chaque fusion sur `main`, après les tests, GitHub Actions se connecte
à la VM en SSH pour la mettre à jour (M1.14). Depuis M1.13, le port 22 de la VM n'accepte que les adresses de M1 :
les machines de GitHub Actions, dont les adresses changent sans cesse, ne peuvent plus s'y connecter. Rouvrir le
port 22 à tout Internet pour elles exposerait la VM aux attaques par mot de passe et par clé volée.

## Décision

Un **exécuteur GitHub** (*self-hosted runner*, version et empreinte fixées dans `infra/vm/install-runner.sh`) est
installé sur la VM, sous un utilisateur `deploy` sans `sudo`, membre du groupe `docker`, propriétaire de
`/opt/coach-kine`. Il va chercher les jobs chez GitHub par une connexion sortante : **aucun port à ouvrir**.
Le job `deploy` de `.github/workflows/ci.yml` (étape 4, étiquette `coach-kine-vm`) ne tourne que pour `main`
(fusion, ou bouton « Run workflow »), après les tests du frontend, du backend et de l'IA : il copie le code dans
`/opt/coach-kine` sans toucher au `.env`, reconstruit l'image, relance les services et vérifie l'API.

## Alternatives écartées

- **SSH depuis GitHub Actions, port 22 ouvert à tous** : surface d'attaque permanente, pour un déploiement par jour
  au plus.
- **SSH depuis GitHub Actions, port 22 ouvert aux plages d'adresses de GitHub** : plusieurs milliers de plages,
  qui changent ; la règle de pare-feu deviendrait illisible et à maintenir.
- **Tunnel ou VPN (Tailscale, Azure Bastion)** : un compte ou un service de plus (Bastion est payant) pour le même
  résultat.
- **Mise à jour planifiée par la VM elle-même (`git pull` toutes les N minutes)** : aucune garantie que les tests
  sont passés, pas de trace dans l'onglet Actions.

## Conséquences

- **Clé de déploiement inutile** : l'exécuteur récupère le code avec le jeton propre au job (lecture seule,
  `permissions: contents: read`). Les secrets `AZURE_VM_HOST`, `AZURE_VM_USER` et `AZURE_VM_SSH_KEY` prévus dans
  `infra/README.md` ne servent pas.
- **VM arrêtée** (arrêt du soir, Spot) : le job attend dans la file jusqu'à 24 h et part au démarrage de la VM ;
  au-delà, il échoue et se relance avec « Run workflow ».
- **Risque accepté** : un exécuteur sur notre machine exécute le code des workflows. Toute personne qui peut
  modifier `.github/workflows/` dans une branche du dépôt pourrait viser l'étiquette `coach-kine-vm` depuis une
  pull request et exécuter du code sur la VM. Ce sont les mêmes personnes que celles qui peuvent déjà pousser sur
  `main` (non protégée, M1.30) : les cinq membres. Le dépôt est **privé** (GitHub déconseille les exécuteurs
  installés sur un dépôt public) et les workflows des forks ne sont pas lancés. Règle d'équipe : ne jamais viser
  `self-hosted` ou `coach-kine-vm` ailleurs que dans le job `deploy`. Le groupe `docker` donne en pratique les
  droits de root sur la VM : l'utilisateur `deploy` sépare les fichiers, pas les privilèges.
- **Mises à jour de l'exécuteur** : il se met à jour seul ; la version fixée ne sert qu'à l'installation.
- **Plan B** inchangé : `docker compose up` en local ; copie manuelle du code par `git archive` (`infra/README.md`).
