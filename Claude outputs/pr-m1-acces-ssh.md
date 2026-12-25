Titre : M1 — SSH de la VM ouvert à toutes les adresses, par clé seule (0014)

## Quoi et pourquoi

La règle `SSH` de la VM accepte toutes les adresses depuis le 2026-12-16 : limitée aux adresses de M1 (M1.13), elle
bloquait l'accès à chaque changement d'adresse. En contrepartie, la VM n'accepte que la clé : `setup.sh` (étape 6/6)
installe `00-coach-kine.conf` (mots de passe et `root` refusés) et fail2ban, `check.sh` les contrôle ; doc
`infra/README.md`, message de `pull-backup.sh` et décision 0014 (Proposée) à jour.

## Vérifications

- [x] Je n'ai modifié que mes propres dossiers (voir `.github/CODEOWNERS`) : `infra/` et `docs/` seulement
- [x] J'ai ajouté une entrée dans `docs/journal/Mx.md` : `docs/journal/M1.md`, 2026-12-16
- [x] Les tests passent en local (`pytest`) et `ruff check .` ne signale rien : aucun fichier Python modifié ;
      `ruff check .` : « All checks passed! » ; `bash -n` sur les trois scripts ; `check.sh` de la branche lancé sur
      la VM : 0 échec, 0 point d'attention (dont les 5 nouveaux contrôles SSH)
- [ ] Aucune nouvelle alerte SonarQube Cloud sur la PR (ou alerte acceptée avec un commentaire, décision 0009)
- [x] Contrat modifié ? Non
- [x] Décision structurante ? Oui : [0014](docs/decisions/0014-ssh-ouvert-a-toutes-les-adresses.md)
