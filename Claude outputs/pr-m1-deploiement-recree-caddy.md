Titre : M1 — Le déploiement recrée Caddy quand son Caddyfile change

## Quoi et pourquoi

Après la mise en ligne de la surveillance, `infra/vm/check.sh` a signalé que `/metrics` répondait 200 depuis Internet
(404 attendu, bloc ajouté dans `infra/Caddyfile`). Le fichier de la VM était à jour, mais Caddy tournait avec
l'ancienne configuration : le Caddyfile est monté dans le conteneur, `rsync` le remplace par un nouveau fichier, et
`docker compose up -d` ne recrée pas caddy quand seul ce fichier change. Défaut présent depuis le début ; il n'avait
aucun effet tant que le Caddyfile ne changeait pas.

Le job `deploy` compare l'empreinte du Caddyfile avant et après la copie, et recrée caddy
(`up -d --force-recreate --no-deps --wait caddy`) seulement si elle change : une coupure HTTPS de quelques secondes
dans ce cas, aucune sinon. Correction immédiate sur la VM : la même commande, lancée à la main.

## Vérifications

- [x] Je n'ai modifié que mes propres dossiers (voir `.github/CODEOWNERS`) : `.github/`, `docs/` (M1)
- [x] J'ai ajouté une entrée dans `docs/journal/Mx.md` : `docs/journal/M1.md`, 2026-12-21
- [x] Le YAML se charge ; le job `deploy` ne tourne que sur `main` : première exécution réelle à la fusion
- [x] Contrat modifié ? Non
- [x] Décision structurante ? Non
