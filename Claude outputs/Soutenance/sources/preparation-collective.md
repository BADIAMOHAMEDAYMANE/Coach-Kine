# 1. Hypothèses et principes

> **Format de la soutenance : non connu.** Le dépôt ne donne ni la durée, ni la composition du jury. Le plan ci-dessous suppose **20 minutes d'exposé suivies de questions** ; si l'exposé dure 25 minutes, multipliez chaque durée par 1,25 ; s'il dure 15 minutes, retirez le détail technique de M2, M3 et M4 (garder une phrase par bloc).

**Principes**

1. **Un seul fil rouge : le chemin d'une vidéo.** Chacun parle d'une étape de ce chemin ; personne ne refait la présentation du voisin.
2. **Dire ce qui est fait, ce qui n'est pas fait, et ne jamais inventer.** L'objectif de F1 de 0,80 n'est pas atteint : c'est dit une fois, par M2 et M3, calmement.
3. **Chacun répond sur sa partie, renvoie le reste** à son propriétaire (« M4 est le mieux placé pour répondre »).
4. **Ne jamais s'attribuer le travail d'un autre**, en particulier celui de M6 construit avant son attribution.
5. **Tout le monde connaît** « Le projet en une page » et les questions transversales de son guide.

# 2. Scénario de présentation

| Temps | Moment | Message |
|---|---|---|
| 0 – 3 min | Le problème et la solution | Un patient s'exerce seul : comment lui donner un retour fiable ? Périmètre, équipe, architecture en un schéma, contrats figés |
| 3 – 6 min | Ce que voit l'utilisateur (démo) | Connexion, envoi d'une vidéo, résultat, espace kiné, statistiques admin |
| 6 – 8,5 min | Les coulisses : l'API | Authentification, droits, envoi, analyse en tâche de fond |
| 8,5 – 11 min | Le cœur : `analyze()` | Contrôles, repli, contrat C4 |
| 11 – 13,5 min | La vision : pose et squat | MediaPipe, angles, comptage, classement, résultats honnêtes |
| 13,5 – 15,5 min | La mise en ligne | Du `git push` à la VM, sécurité, sauvegardes |
| 15,5 – 18,5 min | La confiance : qualité et surveillance | Ce qui bloque une mauvaise version, ce qu'on voit en production |
| 18,5 – 20 min | Bilan | Résultats, limites assumées, perspectives, ouverture |

# 3. Ordre de prise de parole et répartition du temps

| Ordre | Orateur | Durée | Contenu | Visuel conseillé |
|---|---|---|---|---|
| 1 | **M1 — Aymane** | 3 min | Problème, objectif, périmètre, équipe de six, architecture, contrats figés, méthode (sprints, journaux, décisions) | Architecture globale ; tableau des six rôles |
| 2 | **M5 — Othmanno** | 3 min | Les trois espaces, démonstration en direct ou captures, mode démo, types générés | Captures de la refonte ; démo |
| 3 | **M4 — younesmach04v2** | 2,5 min | API, rôles et droits (404 plutôt que 403), flux d'envoi, tâche de fond, modèle de données | Séquence d'envoi ; modèle de données |
| 4 | **M3 — AchrafAbderrazik** | 2,5 min | `analyze()`, codes d'échec, repli sur les règles, contrat C4, bras | Schéma `analyze()` |
| 5 | **M2 — Adil-Bouhoum** | 2,5 min | Pose, variables, comptage, classement, résultats chiffrés et objectif non atteint | Pipeline d'analyse |
| 6 | **M1 — Aymane** | 2 min | Déploiement : exécuteur GitHub, VM Azure Spot, sécurité, sauvegardes | Déploiement continu |
| 7 | **M6 — Ilias** | 3 min | Chaîne CI : six jobs qui conditionnent `deploy`, Quality Gate, modèles, JMeter ; surveillance Prometheus et Grafana | CI/CD ; surveillance |
| 8 | **M1 — Aymane** | 1,5 min | Bilan, limites, perspectives, conclusion | Tableau des tâches ouvertes |

Total : 20 minutes. Le chronomètre est tenu par un membre qui n'est pas en train de parler (par exemple M4 pendant M6).

# 4. Transitions (une phrase chacune)

| De → vers | Phrase de transition |
|---|---|
| M1 → M5 | « Voyons maintenant ce que voit un patient : Othmanno va vous montrer l'application. » |
| M5 → M4 | « Derrière chaque écran, il y a une API qui décide qui a le droit de voir quoi : Younes. » |
| M4 → M3 | « Quand la vidéo est reçue, l'API appelle l'analyse : Achraf va expliquer comment elle est contrôlée et orchestrée. » |
| M3 → M2 | « Au cœur de l'analyse, il y a la vision : Adil explique comment on passe d'une vidéo à un squat jugé. » |
| M2 → M1 | « Reste à faire vivre tout cela en ligne : retour sur la plateforme. » |
| M1 → M6 | « Une version défaillante ne doit pas partir en ligne, et la production doit rester visible : Ilias présente cette chaîne. » |
| M6 → M1 | « Pour conclure : ce que nous avons atteint, et ce qui reste à faire. » |

# 5. Démonstration : script et plan B

**Script (2 minutes, M5, avec M1 en soutien technique)**

1. Connexion en patient → « Mon programme ».
2. Envoi d'une vidéo courte → statut « en attente » puis « en cours ».
3. Ouvrir un résultat **déjà analysé** : répétitions, erreur, message du catalogue.
4. Connexion en kiné → fiche patient, commentaire.
5. Connexion en admin → statistiques seulement (montrer qu'aucune vidéo n'est accessible).

**Points de vigilance (tous issus du dépôt)**

- **VM Spot** : Azure peut l'arrêter ; elle s'arrête chaque nuit à 23:00 UTC. La **démarrer depuis le portail avant la soutenance** et lancer `check.sh`.
- **Temps d'analyse** : sur un PC à 2 cœurs, 46,6 à 51,8 s pour 30 s de vidéo ; le chargement des modèles depuis DagsHub prend 18 à 36 s à la première analyse. Sur la VM, le temps n'est **pas mesuré** (M1.20). **Lancer une analyse avant la soutenance** et montrer un résultat déjà prêt ; ne pas promettre une réponse instantanée.
- **Vidéo annotée** : non servie à l'interface (rendu coupé sur la VM) : ne pas la promettre ; « Revoir le geste » montre une silhouette schématique.
- **Comptes** : les comptes de démonstration ne sont pas disponibles en ligne (`DEMO_MODE=0`) ; utiliser des comptes créés avec `python -m app.create_user`. Le mode démo local (`NEXT_PUBLIC_MOCK=1`) sert de repli.
- **Plan B** : `docker compose up -d --build --wait` en local (documenté comme plan B de la démonstration), ou les captures de la refonte (en mode démo).

# 6. Qui répond à quoi

| Thème de la question | Répondant principal | Relais |
|---|---|---|
| Contexte, gouvernance, contrats, méthode, assistants d'IA | M1 | M3 (contrat C4) |
| Déploiement, VM, sécurité de la plateforme, sauvegardes | M1 | M6 (surveillance) |
| API, base de données, droits, sécurité applicative | M4 | M1 |
| `analyze()`, repli, contrats de l'IA, modèle du bras | M3 | M2 |
| Pose, squat, métriques, jeu de données | M2 | M3 |
| Interface, mode démo, mobile, test utilisateur | M5 | M4 |
| CI, qualité, couverture, SonarQube, performance, alertes | M6 | M1 |
| Limites, perspectives | celui dont c'est la partie, puis M1 pour la synthèse | |

# 7. Questions générales du jury

**G1. Présentez le projet en une minute.**
Une application web de rééducation à domicile : le patient envoie la vidéo d'un exercice, une IA de vision compte les répétitions, signale les incorrectes avec le type d'erreur ; le kiné suit ses patients et prescrit ; l'admin ne voit que des statistiques. Deux exercices (squat, abduction du bras), vidéos téléversées, pas de temps réel ni de modèle de langage.

**G2. Quel problème résolvez-vous, et pour qui ?**
Un patient répète seul des exercices et ne sait pas s'il les exécute correctement. Le retour automatique réduit ce risque entre deux séances ; le kiné garde la main sur le programme et les commentaires. Nous ne prétendons pas remplacer un avis clinique.

**G3. Quelle est la valeur ajoutée de l'IA ?**
Compter les répétitions et repérer, répétition par répétition, des erreurs de mouvement mesurables (profondeur, avancée du genou, élévation du bras…), avec un message précis tiré d'un catalogue plutôt qu'un score global.

**G4. Quels résultats avez-vous obtenus ?**
Comptage à ± 1 répétition sur toutes les séquences d'une personne jamais vue (squat) ; F1 macro de 0,43 (squat) et 0,44 (bras) sur une personne inconnue ; application en ligne depuis le 14 décembre, vrais modèles depuis le 20. L'objectif de 0,80 n'est pas atteint : la limite vient surtout des 5 personnes du jeu de données.

**G5. Comment l'équipe s'est-elle organisée ?**
Cinq blocs, un propriétaire par dossier (CODEOWNERS), des contrats figés à J2, des stubs pour travailler en parallèle jusqu'à J18, un journal par membre vérifié par la CI, 16 fiches de décision, une revue de fin de sprint. Un sixième membre, Ilias, reprend la qualité, la validation et la surveillance.

**G6. Quelle est la part d'IA générative dans votre travail ?**
Les assistants d'IA ont été utilisés pour développer, dans un cadre écrit (`AGENTS.md`) : chaque membre relit, reste responsable et signale dans son journal ce que l'assistant a produit. Le produit lui-même n'utilise pas de modèle de langage.

**G7. Qu'avez-vous appris ?**
Que figer les contrats tôt permet de paralléliser ; que le résultat d'un modèle dépend d'abord des données ; qu'une chaîne de livraison bloquante vaut mieux qu'une discipline individuelle ; et qu'il faut tester en conditions réelles tôt : un retour silencieux aux règles n'a été vu qu'en mise en ligne.

**G8. Que feriez-vous autrement ?**
Faire la démo interne plus tôt (elle a été reportée depuis le Sprint 1), obtenir plus de vidéos de l'équipe dès le début (nous avons dû utiliser des vidéos libres de droits), et choisir un hébergement de dépôt qui permette de protéger `main`.

# 8. Questions sur l'architecture et les choix techniques

**A1. Pourquoi un monolithe modulaire ?**
Périmètre et équipe réduits, délai de 30 jours, déploiement en une commande. L'IA reste un module appelé par l'API ; le contrat C4 permettrait de la séparer (décision 0001).

**A2. Pourquoi FastAPI, PostgreSQL, Next.js ?**
FastAPI et Pydantic partagent les contrats avec le reste ; PostgreSQL est un conteneur sur la VM (volume `pgdata`) ; Next.js remplace Streamlit avec l'accord de l'encadrant (rôles, mobile). Nous n'avons pas rédigé de comparaison écrite avec Flask, Django ou d'autres : nous ne la présentons pas comme un résultat d'étude.

**A3. Comment l'IA est-elle branchée au backend ?**
Le backend lit `AI_MODE` : `stub` renvoie l'exemple officiel du contrat C4, `local` appelle `analyze()`. L'analyse tourne en tâche de fond dans le même processus ; l'API répond tout de suite « en attente ».

**A4. Pourquoi pas de file de tâches (Celery) ?**
Le périmètre ne le demande pas (décision 0001) ; une analyse interrompue est déclarée en échec au redémarrage. C'est une limite : pas de reprise, un seul processus ; une perspective est de sortir l'IA du processus.

**A5. Comment garantissez-vous qu'un kiné ne voit pas les patients d'un autre ?**
La règle est dans les requêtes du repository (jointure sur les liens kiné–patient) et non seulement dans les routes ; une ressource d'autrui répond 404, comme une ressource inexistante. Des tests le vérifient, et un autre test interdit le SQL hors du repository.

**A6. Où sont stockés les mots de passe et les secrets ?**
Les mots de passe sont **hachés** avec bcrypt (coût 12). Les secrets sont dans `/opt/coach-kine/.env` sur la VM (droits 600, hors dépôt) ; l'API refuse de démarrer avec un `JWT_SECRET` de moins de 32 caractères.

**A7. Pourquoi une VM Azure Spot ?**
L'analyse vidéo demande MediaPipe, de la mémoire, un volume pour les vidéos et PostgreSQL. Le quota standard d'Azure for Students était à 0 ; le Spot coûte 0,0198 $/h contre 0,1070 $/h, mais peut être repris et s'arrête la nuit. Plan B : Docker Compose en local (décision 0010).

**A8. Comment se fait le déploiement ?**
À chaque fusion sur `main`, si les six jobs requis passent, un exécuteur GitHub installé sur la VM copie le code, reconstruit l'image, relance les services et vérifie base, HTTPS et modèles. Il interroge GitHub : aucun port à ouvrir (décision 0013).

**A9. Qu'est-ce qui garantit qu'un modèle en production est bon ?**
Deux protections : la porte champion / challenger à la promotion (gain de F1 macro d'au moins 0,02, fausses alertes et reculs bornés) et le job `model` qui vérifie que le modèle `@production` se charge et dépasse un plancher de F1 de 0,40 (provisoire). Ce plancher détecte une panne ou une grosse dérive, pas la qualité clinique.

**A10. Pourquoi ne pas ré-entraîner à chaque push ?**
Les vidéos REHAB26 sont hors du dépôt (personnes filmées), l'extraction MediaPipe est longue, et une promotion se décide avec la porte et l'équipe. Le job `model` remplace la validation du modèle par la CI.

**A11. Comment surveillez-vous la production ?**
L'API expose `/metrics` (jamais public) ; Prometheus lit toutes les 15 s ; Grafana affiche 14 panneaux et 4 alertes (API indisponible, latence, erreurs 5xx, modèle non chargé). Les alertes se lisent dans Grafana : aucune notification n'est envoyée.

**A12. Que mesure votre test de charge ?**
5 patients et 1 kiné pendant 60 s en `AI_MODE=stub` : erreurs ≤ 1 % et P95 ≤ 500 ms sur les routes de lecture. Il ne mesure pas l'IA et ne tourne pas sur la VM.

# 9. Questions sur les difficultés et les perspectives

**D1. Quelle a été la difficulté technique principale ?**
Peu de personnes dans les données : un modèle peut apprendre les individus plutôt que le geste. Réponse : validation par participant, réglage imbriqué, jamais de fuite, et franchise sur le résultat (0,43 sur une personne inconnue contre 0,75 sur une déjà vue).

**D2. Pourquoi l'objectif de 0,80 n'est-il pas atteint ?**
Parce que cinq personnes ne couvrent pas la variété des mouvements ; trois familles de modèles plafonnent au même niveau (≈ 0,45). Nous avons choisi de ne pas gonfler les chiffres et d'ajouter des garde-fous.

**D3. Que s'est-il passé le 20 décembre avec les modèles en ligne ?**
La VM était encore en `AI_MODE=stub` : chaque analyse renvoyait l'exemple fixe. Passée en `local`, nous avons vu qu'un retour silencieux aux règles était possible. Réponse : alerte « modèle non chargé » et contrôle des modèles après chaque déploiement.

**D4. Qu'est-ce que le défaut de `/metrics` du 21 décembre ?**
Après le déploiement de la surveillance, `check.sh` a vu `/metrics` répondre 200 depuis Internet. Cause : Caddy gardait l'ancienne configuration car le déploiement ne le recréait pas quand son fichier changeait. Corrigé à la main, puis dans le déploiement, qui compare l'empreinte du Caddyfile et recrée Caddy ; ce correctif n'a pas été testé en CI avant fusion (le job `deploy` ne tourne que sur `main`). Le défaut a été détecté par notre propre liste de contrôle.

**D5. Pourquoi `main` n'est-elle pas protégée ?**
GitHub n'applique ni les règles de protection ni CODEOWNERS sur un dépôt privé d'un compte gratuit. La Quality Gate bloque donc la mise en ligne, pas la fusion. Piste : GitHub Pro (Student Developer Pack) ou un dépôt public.

**D6. Avez-vous testé avec de vrais utilisateurs ?**
Le test utilisateur est attribué à M5, mais aucun protocole ni résultat n'est documenté : nous ne prétendons pas l'avoir fait. C'est une perspective prioritaire.

**D7. Que se passe-t-il si la VM est reprise par Azure en pleine analyse ?**
L'écriture des vidéos est atomique (fichier temporaire puis renommage), la base est sauvegardée chaque jour à 22:45 UTC, et au redémarrage les analyses restées « en cours » sont déclarées en échec. Nous n'avons **pas** constaté d'éviction réelle : seul l'arrêt automatique de 23:00 UTC est documenté.

**D8. Vos données de santé sont-elles conformes au RGPD ?**
Nous ne pouvons pas l'affirmer : aucune étude RGPD n'a été faite. Les données actuelles sont des données de démonstration. En place : rôles et droits stricts, HTTPS, secrets hors du code, base non exposée. Manquent : consentement, export, effacement, limitation des tentatives de connexion.

**D9. Que reste-t-il à faire ?**
Vidéo annotée lisible (M4.16, M5.14), gestion des comptes (M4.17, M5.13), ajout de patient (M5.15), modèles chargés au démarrage (M4.15), mesure du temps d'analyse sur la VM (M1.20), expériences de validation (M1.39 : cinq sur six jouées dans la CI le 21 décembre, restent la mise en forme et Grafana), `ruff format` (M1.36), `LIFTED_HEELS` (M2.16).

**D10. Et dans un an ?**
Plus de personnes et de vidéos réelles, messages relus par des kinés, notification des alertes, protection de `main`, étude RGPD, IA dans un service séparé si la charge l'exige, vrai test utilisateur.

# 10. Questions pièges (à connaître)

| Piège | Bonne réponse honnête |
|---|---|
| « Votre IA est-elle fiable cliniquement ? » | Non : F1 macro de 0,43 à 0,44 sur personne inconnue ; c'est un outil d'aide, pas un avis clinique |
| « Vos mots de passe sont-ils chiffrés ? » | Hachés avec bcrypt ; un hachage n'est pas un chiffrement |
| « `main` est-elle protégée ? » | Non techniquement ; la CI bloque la mise en ligne, pas la fusion |
| « Ilias a-t-il écrit la CI ? » | Non : elle a été construite avant son arrivée ; il en reprend la responsabilité |
| « Le temps d'analyse est-il acceptable en ligne ? » | Non mesuré sur la VM ; sur un PC à 2 cœurs, 46,6 à 51,8 s pour 30 s de vidéo |
| « L'administrateur peut-il voir les vidéos ? » | Non : il n'accède qu'aux statistiques d'usage |
| « Le résultat vient-il d'un LLM ? » | Non : codes d'erreur d'un modèle classique, messages d'un catalogue |
| « Le déploiement est-il sans coupure ? » | Non : les conteneurs sont recréés ; Caddy peut couper quelques secondes quand son fichier change |
| « Pourquoi DagsHub est-il public ? » | Le plan privé n'accepte que 2 personnes ; lecture sans jeton, écriture par jeton ; la licence de REHAB26 est à vérifier |

# 11. Checklist collective avant le jour J

- [ ] Le format de la soutenance (durée, jury, salle, matériel) est connu et le plan de temps ajusté.
- [ ] La VM est démarrée depuis le portail Azure ; `check.sh` ne signale aucun échec.
- [ ] Les comptes patient, kiné et admin de la démonstration existent (créés avec `create_user`).
- [ ] Une vidéo d'essai est déjà analysée ; une analyse a été lancée à froid pour réchauffer le modèle.
- [ ] Le plan B est prêt : `docker compose up` en local, mode démo du frontend, captures.
- [ ] Deux répétitions chronométrées ont été faites, avec les transitions.
- [ ] Chaque membre sait répondre aux questions transversales et à celles de son guide.
- [ ] Le rapport PDF est relu ; les « à compléter » (noms, établissement, encadrant) sont remplis.
- [ ] La mise à jour de `CODEOWNERS`, du contexte et du journal M6 est décidée (PR à ouvrir par l'équipe).
- [ ] Les limites sont connues de tous : F1, `main`, test utilisateur, vidéo annotée, RGPD.
