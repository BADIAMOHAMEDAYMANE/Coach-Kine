# 0014 — Port SSH de la VM ouvert à toutes les adresses, connexion par clé seule

**Statut :** Proposée
**Date :** 2026-12-16 · **Auteur :** M1 · **Blocs concernés :** infra (VM Azure)

## Contexte

Depuis M1.13 (2026-11-28), le port 22 de la VM n'acceptait que les adresses IP de M1 (règle `SSH` du groupe de
sécurité `coach-kine-vm-nsg`). L'adresse de M1 change souvent (box redémarrée, autre réseau) : à chaque fois, SSH
échouait (« No route to host ») jusqu'à ce que M1 remette sa nouvelle adresse dans le portail Azure. Seul M1
administre la VM, par une clé SSH ; le déploiement, lui, ne passe pas par SSH (décision 0013).

## Décision

La règle `SSH` accepte toutes les adresses (source `Any`, depuis le 2026-12-16). En contrepartie, la VM n'accepte
que la clé : mots de passe et connexion `root` refusés (`/etc/ssh/sshd_config.d/00-coach-kine.conf`), compte
`azureuser` sans mot de passe, et **fail2ban** bannit un temps les adresses qui accumulent les échecs. `setup.sh`
installe ces réglages et `check.sh` les contrôle.

## Alternatives écartées

- Garder la règle limitée aux adresses de M1 : une mise à jour à la main dans le portail à chaque changement
  d'adresse, et pas d'accès depuis un autre réseau.
- Tailscale (réseau privé entre le Mac de M1 et la VM, port 22 fermé à Internet) : plus sûr, mais un compte et un
  logiciel de plus à installer et à maintenir pour un seul administrateur, à quelques jours de la soutenance.
- Script Azure CLI qui remet l'adresse du moment dans la règle avant chaque connexion : Azure CLI à installer et à
  garder connecté, et la règle est modifiée à chaque connexion.
- Azure Bastion ou l'accès « juste-à-temps » : payants ou absents d'Azure for Students.

## Conséquences

- Des robots essaient en permanence de se connecter au port 22 : sans mot de passe possible, ils échouent, et
  fail2ban les bannit. Azure peut signaler « ports de gestion ouverts à Internet » : avertissement assumé.
- **Ne jamais utiliser « Réinitialiser le mot de passe »** du portail Azure : elle peut réactiver la connexion par
  mot de passe (`check.sh` le signale). Clé perdue : mode « Réinitialiser la clé publique SSH », puis `setup.sh`.
- La clé `coach-kine-vm_key.pem` devient la seule protection de l'accès administrateur : elle reste sur le poste de
  M1, n'entre jamais dans le dépôt ni dans GitHub.
