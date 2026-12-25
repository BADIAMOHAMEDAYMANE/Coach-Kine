Titre : M1 — Grafana : limite de mémoire à 1 Go, init et plugins non installés (il plantait à 512 Mo)

## Quoi et pourquoi

Pendant les expériences 7 et 8, Grafana a cessé de répondre : un processus mort resté zombie (Docker ne pouvait ni le
tuer ni le redémarrer), puis un démarrage qui n'aboutissait pas en 13 minutes, avec une mémoire entre 217 et 436 Mo
sous une limite de 512 Mo. Le même conteneur, passé à 1 Go en direct sur la VM, a répondu 200.

- `mem_limit: 1g` pour Grafana seul (Prometheus reste à 512 Mo : 169 Mo mesurés ; la VM a 7,9 Go dont 6,4 Go libres).
- `init: true` : un processus d'init récupère les processus morts, plus de zombie.
- `GF_PLUGINS_PREINSTALL_DISABLED: "true"` : le journal montrait des téléchargements de plugins sur grafana.com qui
  échouaient à chaque démarrage ; la VM n'en a pas besoin. Aussi dans `docker-compose.yml` (local).
- Décision 0016 : mesure de mémoire de M1.20 et nouvelle limite.

À ce stade, seule la limite de 1 Go est vérifiée (sur la VM). `init: true` et le réglage des plugins ne l'ont pas été
en local (Docker Desktop ne démarrait pas) : Grafana ignore une variable `GF_` inconnue, et `init` est une option
standard de Compose ; à vérifier après le déploiement avec `infra/vm/check.sh`.

## Vérifications

- [x] Je n'ai modifié que mes propres dossiers (voir `.github/CODEOWNERS`) : `infra/`, `docker-compose.yml`, `docs/` (M1)
- [x] J'ai ajouté une entrée dans `docs/journal/Mx.md` : `docs/journal/M1.md`, 2026-12-21
- [ ] Essai local de Grafana avec ces réglages : non fait (voir ci-dessus)
- [x] Contrat modifié ? Non
- [x] Décision structurante ? Mise à jour de la décision 0016 (mémoire)
