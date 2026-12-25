Titre : M1.11 - VM prête : sauvegardes, vérification et réglages de la VM

## Quoi et pourquoi

M1.11 : la VM Azure est prête pour le premier déploiement (M1.16). Docker, Caddy et le Compose de production
existaient depuis M1.8 ; cette PR ajoute les sauvegardes, les réglages du système et une liste de contrôle
« VM prête ». Sur la VM, l'image de M4.13 tourne en `AI_MODE=stub` et `check.sh` ne signale aucun échec.

## Ce qui a changé

- **`infra/vm/`** (nouveau) :
  - `setup.sh` : réglages du système, relançable sans risque (Docker au démarrage, `unattended-upgrades`, droits
    du `.env`, dossier `/var/backups/coach-kine`, minuteur de sauvegarde) ;
  - `backup.sh`, `coach-kine-backup.service` et `.timer` : `pg_dump` relu avant d'être gardé, 7 gardées, chaque
    jour à 22:45 UTC (rattrapé au démarrage si la VM était arrêtée) ;
  - `pull-backup.sh` : depuis le poste de M1, copie la base et les vidéos hors de la VM (chaque semaine et avant
    chaque démo) ;
  - `restore.sh` : restauration de la base (une seule transaction) et des vidéos, avec confirmation ;
  - `check.sh` : liste de contrôle « VM prête » (système, `.env` sans afficher les secrets, services, HTTPS,
    sauvegardes).
- **`infra/docker-compose.prod.yml`** : journaux des conteneurs limités à 3 × 10 Mo par service (disque de 30 Go).
- **`infra/README.md`** : sections « Préparer la VM (M1.11) » et « Sauvegardes », arborescence de `infra/`.
- **`docs/sprints/sprint-2.md`** : M1.11 cochée. **`docs/journal/M1.md`** : entrée du 2026-12-13 ; entrées du
  13 et du 4 décembre remises sous le tableau d'en-tête, comme dans les autres journaux.

## Tests

- En local, sur une copie de la VM (projet Compose à part) : rotation des sauvegardes ; refus d'un fichier
  invalide et sans confirmation ; tables vidées et vidéos effacées, puis restaurées à l'identique (4 comptes,
  2 programmes, 3 vidéos, md5 identique, API saine).
- Sur la VM : image de M4.13 construite (2,79 Go, IA importée) ; `sudo infra/vm/check.sh` → **0 échec**,
  2 points d'attention prévus pour M1.16 (`ALLOWED_ORIGINS`, `DEMO_MODE=1`) ; minuteur actif (22:45 UTC) ;
  `pull-backup.sh` : sauvegardes et vidéo de 45 Mo copiées sur le poste de M1.

## Pour l'équipe

- **M4** : avant M1.16, il faut des comptes en ligne sans les mots de passe publics de `seed.json` ; l'API ne crée
  pas encore de compte avec mot de passe. À décider ensemble.
- **M5** : l'API de la VM répond en HTTPS ; CORS n'acceptera Vercel qu'à M1.16.
- **Tous** : `sudo infra/vm/check.sh` sur la VM dit si elle est prête (après chaque déploiement, avant chaque démo).

## Vérifications

- [x] Je n'ai modifié que mes propres dossiers (voir `.github/CODEOWNERS`) : `infra/`, `docs/`
- [x] J'ai ajouté une entrée dans `docs/journal/M1.md`
- [x] Les tests passent en local (`pytest`) et `ruff check .` ne signale rien : `ruff check .` → « All checks
  passed! » ; `pytest` sans objet (aucun fichier Python modifié) ; scripts testés en local et sur la VM
- [ ] Aucune nouvelle alerte SonarQube Cloud sur la PR (ou alerte acceptée avec un commentaire, décision 0009)
- [x] Contrat modifié ? Non
- [x] Décision structurante ? Non : exploitation de la VM, décrite dans `infra/README.md`
