# Test de charge de l'API (JMeter) — propriétaire : M1

Mesure le comportement de l'API FastAPI quand plusieurs patients et kinés l'utilisent en même temps :
temps de réponse, débit, taux d'erreur, et délai entre l'envoi d'une vidéo et son résultat.

| Fichier | Rôle |
|---|---|
| `coach-kine.jmx` | Plan de test JMeter (5.6) |
| `check_results.py` | Seuils de validation lus dans `results.jtl` : code de sortie 1 si un seuil est dépassé (M1.34) |
| `sample.mp4` | Vidéo envoyée par les patients virtuels : **à créer**, jamais versionnée (`*.mp4` dans `.gitignore`) |
| `results/` | Résultats et rapport HTML : créés par JMeter, jamais versionnés (seul `.gitkeep` l'est : JMeter exige que le dossier existe) |

## Ce que fait le test

Une étape de préparation vérifie la cible, lit les comptes de démonstration dans
`contracts/examples/seed.json` (contrat C7, aucune copie des mots de passe) et appelle `GET /health`.
Si une de ces vérifications échoue, le test s'arrête.

Ensuite, deux groupes d'utilisateurs virtuels tournent en parallèle pendant `duration` secondes,
avec une pause de 1 à 3 s entre deux actions, comme un vrai utilisateur :

| Groupe | Parcours (répété en boucle) |
|---|---|
| **Patients** | `P1` connexion (une seule fois) → `P2` `GET /me/program` → `P3` `GET /videos` → dans `upload_percent` % des tours : `P4` `POST /videos`, puis `P5` `GET /videos/{id}` chaque seconde jusqu'à `done` ou `failed`, et `P6` contrôle que l'analyse a abouti |
| **Kinés** | `K1` connexion (une seule fois) → `K2` `GET /kine/patients` → `K3` programme d'un patient → `K4` `GET /videos` → `K5` détail d'une vidéo → dans `comment_percent` % des tours : `K6` commentaire |

`T1` mesure le temps total entre l'envoi d'une vidéo et la fin de son analyse.

La connexion n'a lieu **qu'une fois par utilisateur virtuel** : le mot de passe est vérifié avec bcrypt (coût 12,
environ 0,25 s de calcul). Se reconnecter à chaque tour mesurerait bcrypt plutôt que l'API.

## Prérequis

1. **JMeter 5.6** et Java 17 : `brew install jmeter` (macOS) ; sous Windows, archive sur
   [jmeter.apache.org](https://jmeter.apache.org/download_jmeter.cgi), puis `bin\jmeter.bat`.
2. **L'API locale**, lancée avec `DEMO_MODE=1` et `AI_MODE=stub` dans `.env` :
   ```bash
   docker compose up -d --build --wait
   ```
3. **Une vidéo courte** dans `infra/loadtest/sample.mp4`. Avec ffmpeg :
   ```bash
   ffmpeg -f lavfi -i color=c=gray:s=320x240:r=15:d=3 -c:v libx264 -pix_fmt yuv420p infra/loadtest/sample.mp4
   ```
   Sans ffmpeg, copier une vidéo de `../datasets/videos_test/` sous ce nom. En `AI_MODE=stub`, le contenu
   n'a pas d'importance ; en `AI_MODE=local`, il faut une vraie vidéo d'exercice.

## Lancer

Depuis la racine du dépôt, **toujours en ligne de commande** (l'interface graphique de JMeter sert à lire
ou modifier le plan, pas à injecter de la charge) :

```bash
jmeter -n -t infra/loadtest/coach-kine.jmx -l infra/loadtest/results/results.jtl -e -o infra/loadtest/results/report -f
```

Puis ouvrir `infra/loadtest/results/report/index.html`. L'option `-f` remplace les résultats précédents.

Premier essai conseillé, court et léger :

```bash
jmeter -n -t infra/loadtest/coach-kine.jmx -Jpatients=2 -Jkines=1 -Jduration=30 -l infra/loadtest/results/results.jtl -e -o infra/loadtest/results/report -f
```

## Paramètres (`-Jnom=valeur`)

| Paramètre | Défaut | Rôle |
|---|---|---|
| `patients` | 10 | Patients virtuels simultanés |
| `kines` | 2 | Kinés virtuels simultanés |
| `rampup` | 20 | Secondes pour démarrer tous les utilisateurs |
| `duration` | 120 | Durée du test, en secondes |
| `think_min`, `think_range` | 1000, 2000 | Pause entre deux actions : de `think_min` à `think_min + think_range` ms |
| `upload_percent` | 20 | % des tours où un patient envoie une vidéo |
| `comment_percent` | 20 | % des tours où un kiné commente |
| `poll_interval`, `poll_max` | 1000, 30 | Suivi de l'analyse : une vérification par seconde, 30 au plus |
| `video` | `sample.mp4` | Vidéo envoyée (chemin relatif à ce dossier, ou absolu) |
| `scheme`, `host`, `port` | `http`, `localhost`, `8000` | Adresse de l'API |
| `allow_remote` | 0 | `1` pour viser une autre machine que la machine locale (voir ci-dessous) |
| `seed` | `../../contracts/examples/seed.json` | Comptes utilisés |

## Vérifier les seuils (M1.34)

```bash
python infra/loadtest/check_results.py
```

Seuils du TP intégrateur, requête par requête : au plus **1 % d'erreurs** pour toutes les requêtes, et un **P95 au plus
de 500 ms** pour les requêtes courtes (`P2`, `P3`, `P5`, `K2` à `K6`). Les connexions (`P1`, `K1`, bcrypt), l'envoi
(`P4`) et le temps total jusqu'au résultat (`T1`) sont affichés sans seuil ; `--max-p95-upload-ms` et
`--max-p95-total-ms` en ajoutent un. `--help` pour la liste des options.

Le script lit toujours `infra/loadtest/results/results.jtl`, là où la commande JMeter ci-dessus écrit ses résultats.
Il ne reçoit aucun chemin en argument : SonarQube signale un chemin venu de la ligne de commande comme une traversée de
chemin possible (règle `pythonsecurity:S8707`).

JMeter n'écrit l'en-tête du `.jtl` que si `jmeter.save.saveservice.print_field_names=true` (valeur par défaut de
JMeter 5.6, forcée par la CI avec `-J`).

## Dans la CI (M1.34)

Le job `performance` de `.github/workflows/ci.yml` refait tout cela sur une machine GitHub :
1. `.env` jetable (`AI_MODE=stub`, `DEMO_MODE=1`) ;
2. `docker compose up postgres backend` ;
3. vidéo grise de 3 s générée par ffmpeg ;
4. JMeter 5.6.3, avec son empreinte vérifiée : 5 patients, 1 kiné, 60 s ;
5. `check_results.py`.

Le rapport HTML, `results.jtl` et le journal de l'API sont gardés dans les artefacts du run (onglet Actions → run →
**Artifacts** → `performance`), et le tableau des seuils s'affiche dans le résumé du job. Le déploiement dépend de ce
job.

Sur une pull request, le test ne tourne qu'avec l'**étiquette `performance`**. L'image de l'API (2,8 Go) est
reconstruite à chaque fois, et le dépôt privé n'a que 2 000 minutes d'Actions par mois. Sur `main`, il tourne
toujours.

Essai local du 2026-12-20 (API en `AI_MODE=stub` sur SQLite, 3 patients, 1 kiné, 30 s) : 90 requêtes, 0 erreur,
P95 des requêtes courtes de 8 à 16 ms, `T1` à 1,1 s. Le précédent essai (2026-11-27) avait `P6` et `T1` en échec : les
analyses ne finissaient pas en `done`.

## Lire le rapport

- **Statistics** : pour chaque requête (`P2`, `K4`…), temps médian, 90e et 95e centiles, débit et % d'erreurs.
  Lire les lignes une par une : la ligne `T1` dure plusieurs secondes par construction (elle inclut l'attente
  de l'analyse) et tire vers le haut la ligne « Total ».
- **Charts → Over Time** : un temps de réponse qui monte au fil du test, à charge constante, signale une
  saturation (base de données, disque, analyse en tâche de fond).
- **Errors** : le code et le message de chaque échec (`401` jeton refusé, `409` exercice hors programme…).

Point à surveiller : `GET /videos` renvoie toutes les vidéos, sans pagination. Chaque envoi allonge donc la
réponse de `P3` et `K4` pendant le test.

## Précautions

- **La machine locale uniquement.** Le test refuse toute autre adresse que `localhost`. La VM Azure sert aux
  démonstrations : la viser (`-Jhost=… -Jscheme=https -Jport=443 -Jallow_remote=1`) remplirait sa base et son
  volume `videos`. Ne le faire qu'avec l'accord de l'équipe, hors démonstration et avec peu d'utilisateurs.
- **Les données restent.** Chaque `P4` ajoute une vidéo dans le volume `videos` et une ligne en base, et chaque
  `K6` ajoute un commentaire. `docker compose down -v` remet tout à zéro, mais efface aussi le volume `mlflow`.
- Les comptes de démonstration sont 1 kiné et 2 patients : plusieurs utilisateurs virtuels partagent donc
  le même compte, ce qui suffit pour mesurer l'API mais ne reproduit pas une vraie population.
