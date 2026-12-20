# 0009 — Analyse de la qualité du code avec SonarQube Cloud

**Statut :** Acceptée · **Date :** 2026-11-09 · **Auteur :** M1 · **Blocs concernés :** tous

## Contexte

La CI vérifie déjà le style Python (Ruff) et les types du frontend (`npm run typecheck`). Ces outils ne repèrent
ni les failles de sécurité, ni les erreurs de fiabilité (promesse non gérée, `assert` mal placé), ni les
bibliothèques vulnérables. Contraintes : budget nul, pas de serveur (décision 0006), dépôt GitHub privé.

## Décision

Le dépôt est analysé par **SonarQube Cloud**, offre gratuite, en **analyse automatique** : organisation
`badiamohamedaymane`, projet `BADIAMOHAMEDAYMANE_Coach-Kine`. Sonar analyse `main` et les pull requests récentes ;
aucun job de CI n'est nécessaire. Un seul fichier de configuration, `.sonarcloud.properties` (racine du dépôt,
M1, ajouté par M1.27), fixe les versions de Python visées (3.11, 3.12) et sépare le code de production des tests.

## Alternatives écartées

- SonarQube auto-hébergé (Docker) : demande un serveur allumé en permanence, que nous n'avons pas (0006).
- Analyse par GitHub Actions (`sonarqube-scan-action`, secret `SONAR_TOKEN`) : utile seulement pour mesurer la
  couverture des tests ; à reconsidérer plus tard. Elle ne peut pas être combinée avec l'analyse automatique
  sur le même projet.

## Conséquences

- **Chaque alerte est corrigée par le propriétaire du dossier** (`.github/CODEOWNERS`), dans une pull request
  intitulée avec l'identifiant de sa tâche, avec une entrée de journal.
- **Alerte dans `contracts/` ou `data/catalogs/`** : jamais corrigée sans pull request « contrat » validée par les
  consommateurs. Si l'alerte est justifiée par le contrat (mots de passe de démonstration de C7, par exemple),
  elle est marquée **Accepted** dans Sonar.
- **Accepted** s'accompagne toujours d'un commentaire qui donne la raison ; jamais pour cacher un vrai défaut.
- L'analyse n'est **pas bloquante** tant que la tâche M1.30 n'est pas faite ; ensuite, la vérification Sonar
  devient obligatoire dans la protection de `main`. M1.30 est **reportée** (voir « Suivi ») : en attendant, la case
  SonarQube du modèle de PR fait foi et M1 la vérifie avant chaque fusion.
- Limites assumées : pas de mesure de la couverture des tests (analyse automatique) ; offre gratuite limitée à
  50 000 lignes pour un projet privé (6,6 k lignes analysées au 2026-11-09).

## Premier bilan (2026-11-09, branche `main`)

| Domaine | Note | Alertes ouvertes |
|---|---|---|
| Sécurité | C | 9 (moyennes) |
| Fiabilité | D | 6 (1 haute, 5 moyennes) |
| Maintenabilité | A | 2 |
| Duplications | — | 0,0 % sur 6,6 k lignes |
| Bibliothèques à risque | C | 2 (à analyser, M1.27) |

Tri des 15 alertes (tâches dans `docs/sprints/sprint-1.md`) :

| Fichier | Alerte | Traitement | Tâche |
|---|---|---|---|
| `backend/app/check_connections.py` (l. 45) | `assert` dans un `try` qui attrape l'erreur | Corriger : `if` + erreur explicite | M4.23 |
| `frontend/src/app/{admin,kine,patient}/page.tsx` | Appel à l'API sans gestion d'échec (3) | Corriger : `.catch` + message affiché | M5.19 |
| `ai/training/squat/notebooks/M2.7_variables_squat.ipynb` (l. 491, 494) | `DataFrame.values` (2) | Corriger : `.to_numpy()` | M2.23 |
| `.github/workflows/ci.yml` (l. 17) | `--only-binary`, version non fixée (2) | Corriger : Ruff en version fixée | M1.28 |
| `.github/workflows/ci.yml` (l. 44) | `npm ci` sans `--ignore-scripts` | Essayer ; sinon Accepted | M1.28 |
| `.github/workflows/ci.yml` (l. 28) | `--only-binary`, version non fixée (2) | Accepted : installe notre propre `contracts/` | M1.26 |
| `contracts/examples/seed.json` (l. 4 à 6) | « password » détecté (3) | Accepted : mots de passe de démonstration (C7) | M1.26 |
| `contracts/pyproject.toml` | Pas de fichier de versions verrouillées | Accepted : zone contrat | M1.26 |

## Suivi

- **2026-11-14** — M1.28 (PR #24) : 3 alertes de `ci.yml` corrigées. M1.26 : 6 alertes acceptées avec un commentaire.
  M2.23, M4.23, M5.19 fusionnées. **0 alerte ouverte sur `main`.**
- **2026-11-14** — M1.27 : 2 avertissements d'analyse traités par `.sonarcloud.properties`
  (`sonar.python.version` non renseigné ; fichiers de test non déclarés par `sonar.tests`).
  Le fichier n'est pris en compte qu'une fois fusionné sur `main`.
- **2026-11-14** — M1.27 : 2 bibliothèques à risque, toutes deux transitives et de développement, apportées par
  `json-schema-to-typescript` (`npm run gen:types`, `frontend/`) : `@apidevtools/json-schema-ref-parser` 11.9.3
  (CVE-2026-15195, injection de code) et `picomatch` 4.0.7 (CVE-2026-112366, ReDoS). **Accepted** avec un commentaire :
  absentes du code et du build de l'application, entrées fixées par le dépôt (notre schéma, nos motifs de fichiers),
  aucune version corrigée compatible au 2026-11-14. À revoir à chaque nouvelle version de `json-schema-to-typescript`.
- **Point ouvert** — la page « Dependency risks » signale des erreurs d'analyse (« Results may be missing ») :
  certaines dépendances, probablement celles de Python (versions minimales seulement), ne sont pas analysées. À traiter
  avant de considérer l'analyse des dépendances comme complète.
- **2026-11-14** — M1.30 **reportée (amélioration future)** : GitHub indique que les rulesets ne sont pas appliqués sur ce
  dépôt privé tant que le compte propriétaire n'a pas un plan payant ; la protection de `main` prévue par M1.1 est donc
  probablement sans effet, elle aussi. Pistes : GitHub Pro (gratuit pour les étudiants, Student Developer Pack) sur le
  compte propriétaire, ou dépôt public. Nom du check à exiger le moment venu : `SonarCloud Code Analysis`
  (application SonarQubeCloud).
- **2026-11-24** — Fin de la période d'essai de l'offre **Team** de l'organisation `badiamohamedaymane` : les analyses
  de la PR #55 (M5.9) et de `main` échouent en moins d'une seconde, sans lire le code (« The organization
  'badiamohamedaymane' is not allowed to use private projects »). Organisation passée sur l'offre **Free** (projets
  privés jusqu'à 50 000 lignes ; 19 942 utilisées sur 2 projets). Perdus au passage : groupes, modèles de permissions
  et jetons d'organisation personnalisés, inutilisés ici (analyse automatique, aucun `SONAR_TOKEN`). Cette pull request
  sert aussi à relancer l'analyse : le contrôle `SonarCloud Code Analysis` doit repasser au vert.

## Révision — Analyse par la CI (2026-12-20, M1.38, proposée)

**Contexte.** Le TP intégrateur du module (`docs/sprints/plan-tp-integrateur.md`) demande une Quality Gate qui bloque
le déploiement, avec la couverture des tests. L'analyse automatique ne mesure pas la couverture. La protection de
`main` reste impossible sur ce dépôt privé (M1.30).

**Changement.**
- L'analyse passe par le job `sonarqube` de `.github/workflows/ci.yml` (`SonarSource/sonarqube-scan-action`, fixée par
  son commit, secret `SONAR_TOKEN`). C'est l'alternative écartée plus haut, reprise pour la couverture.
- `sonar-project.properties` remplace `.sonarcloud.properties`. Mêmes réglages, avec en plus :
  - les rapports de couverture des jobs `backend` et `ai` (`pytest-cov`, M1.37) et `frontend` (Vitest, M5.20) ;
  - l'attente de la Quality Gate (`sonar.qualitygate.wait=true`).
- Le job `deploy` dépend de `sonarqube` : une Quality Gate refusée empêche la mise en ligne, même sans protection de
  `main`.
- Quality Gate par défaut, « Sonar way », sur le nouveau code : au moins 80 % de couverture, au plus 3 % de
  duplication, aucune nouvelle alerte, points sensibles revus. SonarQube ignore les conditions de couverture et de
  duplication quand le nouveau code compte moins de 20 lignes.
- Sur `main`, le job donne le commit comme version analysée (`sonar.projectVersion`). Avec la définition « Previous
  version » du nouveau code, chaque analyse de `main` juge donc ce que la dernière fusion apporte.

**Réglages à faire une fois dans SonarQube Cloud, avant de fusionner** (M1) :
1. **Administration → Analysis Method** : désactiver l'analyse automatique. Les deux méthodes ne peuvent pas tourner
   ensemble sur un même projet, et le job échouerait.
2. **Administration → New Code** : choisir **Previous version**.
3. **My Account → Security** : créer un jeton, puis le saisir dans GitHub, secret **`SONAR_TOKEN`** (Settings →
   Secrets and variables → Actions → Secrets). L'offre Free garde les jetons personnels.

**Conséquences.**
- Chaque changement de plus de 20 lignes doit venir avec ses tests, ou la Quality Gate le refuse.
- Le code qu'aucun test de la CI ne peut exécuter peut aller dans `sonar.coverage.exclusions`, avec la raison en
  commentaire, comme le TP le fait pour son script d'entraînement. C'est le cas des carnets Jupyter, et des scripts
  d'entraînement qui ont besoin de REHAB26.
- La case SonarQube du modèle de PR reste valable : elle se lit désormais dans le job `sonarqube`.
- Retour en arrière : réactiver l'analyse automatique, remettre `.sonarcloud.properties` et retirer le job.

**Première analyse de `main` (2026-12-20, après la fusion de la PR #102).** La Quality Gate a refusé cette analyse, et
`deploy` n'est pas parti : une seule condition échouait, la couverture du nouveau code (65,1 % pour 80 % exigés).
- Aucune version n'avait été analysée avant, donc tout le dépôt comptait comme nouveau code : `ai` 89,4 %, `backend`
  97,8 %, `infra` 95,5 %, mais `frontend` 0,0 % (1 389 lignes), faute de rapport LCOV tant que M5.20 n'est pas fusionnée.
- Ce n'est pas un défaut de la CI : dès l'analyse suivante, la version change (le SHA du commit) et SonarQube ne juge
  plus que ce que la fusion apporte. La première fusion après la mise en place doit donc être un changement sans code
  à couvrir (cette note) ; une fusion qui touche le frontend avant M5.20 serait refusée, ses lignes n'ayant pas de
  couverture.
- Rien n'a été contourné : ni la Quality Gate, ni le seuil de 80 %.
