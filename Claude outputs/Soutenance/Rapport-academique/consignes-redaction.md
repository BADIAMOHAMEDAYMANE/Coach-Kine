# Consignes de rédaction : rapport académique Coach-Kine (version 2)

Tu es l'un des six rédacteurs de la nouvelle version du rapport de projet **Coach-Kine**. Le rapport final est celui d'un projet de groupe de six étudiants de **Master 1 Intelligence Artificielle et Data Science à l'EMSI** (École Marocaine des Sciences de l'Ingénieur), projet Capstone de 30 jours (2 novembre au 20 décembre 2026, état arrêté au 21 décembre 2026). Il doit pouvoir être présenté à un jury universitaire. Un rapport de référence (SafeInvestAI) sert de modèle de **méthode rédactionnelle** (jamais de contenu).

## 1. Règles de fiabilité (non négociables)

1. **N'invente rien** : ni fonctionnalité, ni résultat, ni expérience, ni contribution, ni référence, ni chiffre. Tout fait technique vient du dépôt (`/Users/aymanebadia/Coach-Kine`, lecture seule, branche locale `exp/tp-partie-11`, ne rien y modifier) ou des fiches de synthèse listées en 3. En cas de doute, ouvre le fichier source et vérifie.
2. **Signale ce qui manque** au lieu de le supposer (« non documenté dans le dépôt », « non mesuré »). N'écris `[à compléter : …]` que pour une information réellement absente et utile (nom complet d'un membre, par exemple).
3. **Distingue le réalisé de l'inachevé** : vidéo annotée non servie à l'interface, gestion des comptes admin et ajout de patient côté interface non faits, temps d'analyse sur la VM non mesuré, test utilisateur non documenté, tableau des expériences de la partie 11 non rempli.
4. **Ne modifie jamais un résultat** pour le rendre plus flatteur. Les résultats de l'IA sont modestes (F1 macro 0,43 squat et 0,44 bras sur une personne jamais vue ; objectif de 0,80 non atteint) : on les explique, on ne les masque pas.
5. **Coach-Kine est un projet pédagogique de démonstration, pas un dispositif médical validé.** Aucune validation clinique n'existe. Ne jamais suggérer le contraire.
6. **M6 (Ilias)** : le dépôt ne contient aucun commit ni journal de sa part. Écrire qu'il reprend la responsabilité de la qualité, de la validation et de la surveillance ; les composants correspondants (jobs `lint`, `sonarqube`, `model`, `performance`, JMeter, Prometheus, Grafana…) ont été construits avant son attribution, principalement par M1. Ne jamais lui attribuer leur écriture. Les rôles de M2 à M5 restent ceux du dépôt.
7. **Références** : seules les références de `references-verified.md` (section « 1. Vérifiées ») peuvent être citées, avec leur clé exacte, **majuscules comprises** (`[@Lugaresi2019]`, `[@Breiman2001; @Pedregosa2011]`). **Le jeu de données** s'appelle dans la littérature « REHAB26-ViewAngles » (Zenodo, licence CC BY-NC 4.0, clés `Janosova2026a` et `Janosova2026b`) ; dans le dépôt et le texte on l'abrège « REHAB26 » après l'avoir présenté. Pour les effectifs propres au projet (squat : 554 répétitions × 3 caméras ; bras), utilise les chiffres du dépôt et des fiches, pas ceux de la page Zenodo (qui concernent l'ensemble des trois exercices). Mentionne la licence non commerciale (projet académique). Les champs marqués « non vérifié » dans le fichier ne doivent pas être complétés de mémoire. N'indique aucune version logicielle que tu n'as pas lue dans les fichiers du dépôt (`requirements*.txt`, `package.json`, `docker-compose.yml`). N'en ajoute pas d'autres. N'attribue à un article aucun chiffre que tu n'as pas lu ; cite-le pour ce que son titre et son résumé établissent (voir la colonne « usage » du fichier).
8. **Les nombres de commits** ne mesurent pas la charge de chacun (105 des 109 fusions sont au nom de M1 à cause d'une contrainte de l'hébergeur Vercel). Ne tire aucune conclusion de ces comptes.

## 2. Style (voir `style-brief.md`, à lire en premier)

- Rédaction **académique naturelle**, de préférence **impersonnelle** comme le rapport de référence (« il a été retenu », « le système », « l'équipe », « ce chapitre »), avec un « nous » rare et assumé (au plus quelques occurrences par chapitre, pour une décision collective ou un jugement critique). Temps : présent pour la conception, le fonctionnement et le rôle du chapitre ; passé composé (souvent passif) pour ce qui a été fait pendant le projet ; conditionnel pour l'hypothétique et le non-réalisé.
- **Paragraphes argumentés** de 5 à 10 lignes avec transitions logiques (« Cette contrainte conduit à… », « Il reste que… »). Une idée, sa justification, un exemple du projet.
- **Listes à puces rares** : au plus deux petites listes par chapitre, jamais pour porter un raisonnement. **Tableaux** seulement pour comparer plusieurs éléments selon plusieurs critères ; chaque tableau est annoncé et commenté dans le texte.
- Chaque chapitre commence par une section **Introduction** (place du chapitre, plan annoncé) et se termine par une section **Conclusion** (ce qu'on retient, transition vers la suite).
- Aucune remarque adressée aux membres, aucun commentaire de préparation de soutenance, aucune méta-phrase (« ce chapitre a été rédigé… », « à savoir expliquer », « tâches à reprendre »). Pas de formules passe-partout qui pourraient s'appliquer à n'importe quel projet : chaque affirmation s'appuie sur un fait ou un exemple de Coach-Kine.
- Esprit critique : pour chaque choix, la raison, au moins une alternative, et la limite du choix.
- Termes techniques anglais usuels en italique à leur première occurrence (*landmarks*, *pipeline*, *overfitting*), définis à la première occurrence.
- Les identifiants GitHub (`Adil-Bouhoum`, etc.) ne sont pas utilisés dans le texte : écrire **Aymane (M1)**, **Adil (M2)**, **Achraf (M3)**, **Younes (M4)**, **Othmanno (M5)**, **Ilias (M6)**.
- Évite les tics du rapport de référence : « mérite d'être relevé / précisé / justifié », « il convient de », « trois enseignements se dégagent », « une précision indispensable ». Varie les amorces. N'insiste pas sur ta propre honnêteté (« cette précision aurait pu être omise ») : dis simplement les limites, une fois, au bon endroit.
- Les renvois suivent le modèle : « la figure 3.2 présente… », « comme établi au chapitre 2 », « [12] ». Annonce toujours un tableau ou une figure **avant** de le commenter. Après chaque diagramme ou tableau : un commentaire de 3 à 10 lignes qui interprète (ce qu'il fait apparaître, la conséquence de conception), sans redécrire les cases.
- Définis une métrique avant de donner sa valeur (précision, rappel, F1, F1 macro, AUC…) et dis ce qu'elle ne mesure pas.
- Longueur : respecte la cible de mots de ton lot (hors tableaux et code). Le rapport de référence compte environ 33 000 mots ; le nôtre doit atteindre environ 38 000 à 42 000 mots en tout.

## 3. Sources

Dossier de travail : `/Users/aymanebadia/Coach-Kine/Claude outputs/Soutenance/`.

- `sources/fiche-M1.md` à `fiche-M6.md` : fiches de synthèse techniques (très détaillées, chiffres vérifiés, extraits de code pour M2 à M5). **Lis en entier celles qui concernent ton lot.**
- `sources/rapport.md` : première version du rapport (exacte sur les faits mais brève et trop « documentation ») ; réutilise-en les faits, pas la forme.
- `Rapport-academique/audit-critique.md` : défauts de la première version à corriger.
- `Rapport-academique/style-brief.md` : fiche de style tirée du rapport de référence.
- `Rapport-academique/references-verified.md` : références autorisées.
- Le dépôt lui-même : `docs/CONTEXT.md`, `docs/contrats/`, `docs/decisions/`, `docs/journal/M1.md` à `M5.md`, `docs/sprints/`, `ai/`, `backend/`, `frontend/`, `infra/`, `.github/`. **Pour tout extrait de code, ouvre le fichier et recopie fidèlement** (10 à 25 lignes ; garde la fonction entière si possible ; indique le chemin).
- Images existantes (dossier `images/`) et captures (`images/captures/`, plus les 33 fichiers d'origine dans `frontend/docs/captures/`, décrits dans `sources/fiche-M5.md` section 7).

## 4. Conventions de balisage (Markdown)

Le fichier de ton lot est un `.md` dans `Rapport-academique/chapitres/`. Il est assemblé automatiquement ; respecte ces conventions à la lettre.

- **Titre de chapitre** : `# Titre {#chap-identifiant}` (sans numéro : il est ajouté automatiquement). **Sections** : `## Titre {#sec-identifiant}` (numérotées 1.1, 1.2…), **sous-sections** : `### Titre`. L'identifiant est facultatif mais utile pour les renvois. La première section de chaque chapitre s'appelle « Introduction », la dernière « Conclusion ».
- Introduction et conclusion générales : `# Introduction générale {.unnumbered}` et `# Conclusion générale {.unnumbered}`. Annexes : `# Titre de l'annexe {.annex}` (lettrées automatiquement : « Annexe A »), sections `## …` non numérotées.
- **Figure** : une ligne seule, `![Légende de la figure (phrase nominale, sans point final)](images/nom.png){#fig-identifiant}` ; option de largeur en pourcentage : `{#fig-identifiant width=70}`. Les chemins sont relatifs à `Soutenance/`. La légende est placée automatiquement sous la figure et numérotée par chapitre (« Figure 3.2 »). Si la figure est reprise d'ailleurs, ajoute la source dans la légende : « d'après le dépôt Coach-Kine, `docs/…` ».
- **Tableau** : ligne `Tableau : Légende du tableau {#tab-identifiant}` suivie d'une ligne vide puis du tableau Markdown. Numérotation automatique (« Tableau 3.1 »), légende au-dessus.
- **Extrait de code** : ligne `Extrait : Légende {#lst-identifiant}` suivie d'une ligne vide puis d'un bloc de code balisé (```python). Numérotation automatique (« Extrait 5.2 »). Chaque extrait est introduit avant et commenté après (que fait-il, pourquoi est-il écrit ainsi).
- **Renvois** : `@fig-id` devient « figure 3.2 », `@tab-id` « tableau 3.1 », `@lst-id` « extrait 5.2 », `@sec-id` « section 3.4 », `@chap-id` « chapitre 3 ». Avec un double arobase (`@@fig-id`), la première lettre est en capitale (début de phrase). Tu peux renvoyer vers les identifiants d'autres chapitres listés en 5.
- **Citations** : `[@cle]` ou `[@cle1; @cle2]` (clés de `references-verified.md`). Elles deviennent des numéros entre crochets, numérotés par ordre de première apparition dans le rapport.
- Dans le texte, mets entre apostrophes inversées (`code`) tout nom de fichier, de fonction, de variable, de commande ou de code d'erreur. Un `@` isolé dans le texte courant (décorateur) doit être dans un `code`.
- Pas de HTML, pas de notes de bas de page, pas d'emoji. Guillemets français « » ; pas de tiret cadratin pour des incises lourdes.
- Équations : écris-les en texte simple ou en Unicode sur leur propre ligne (par exemple `F1 = 2 · P · R / (P + R)`), sans LaTeX.

## 5. Répartition du travail, plan et identifiants de figures

Les chapitres du rapport (ordre imposé) :

| N° | Titre | Fichier | Rédacteur | Mots visés |
|---|---|---|---|---|
| — | Introduction générale | `00-introduction.md` | R1 | 900 |
| 1 | Contexte général du projet | `01-contexte.md` | R1 | 4 000 |
| 2 | État de l'art | `02-etat-de-lart.md` | R2 | 6 500 |
| 3 | Analyse et conception | `03-conception.md` | R3 | 5 500 |
| 4 | Étude technique | `04-technique.md` | R3 | 4 500 |
| 5 | Réalisation et mise en œuvre | `05-realisation.md` | R4 | 8 000 |
| 6 | Répartition des responsabilités | `06-responsabilites.md` | R5 | 3 500 |
| 7 | Tests et évaluation | `07-tests.md` | R5 | 5 000 |
| 8 | Difficultés, limites et perspectives | `08-limites.md` | R6 | 3 500 |
| — | Conclusion générale | `09-conclusion.md` | R6 | 1 000 |
| A… | Annexes | `10-annexes.md` | R7 | 2 500 |

**Figures existantes (ne les utiliser que dans le chapitre indiqué ; un identifiant par image)**

| Image | Identifiant | Chapitre |
|---|---|---|
| `images/architecture.png` | `fig-architecture` | 3 |
| `images/cas-utilisation.png` | `fig-cas-utilisation` | 3 |
| `images/sequence-upload.png` | `fig-sequence-upload` | 3 |
| `images/classes-c4.png` | `fig-classes-c4` | 3 |
| `images/modele-donnees.png` | `fig-modele-donnees` | 3 |
| `images/pipeline-ia.png` | `fig-pipeline-ia` | 3 |
| `images/analyze.png` | `fig-analyze` | 3 |
| `images/frontend.png` | `fig-frontend` | 3 |
| `images/deploiement.png` | `fig-deploiement` | 5 |
| `images/cicd.png` | `fig-cicd` | 5 |
| `images/surveillance.png` | `fig-surveillance` | 5 |
| `images/captures/*.png` (captures de l'interface) | `fig-cap-…` | 5 |

Les chapitres ultérieurs peuvent renvoyer vers ces identifiants avec `@fig-…`. Les identifiants `tab-`, `lst-`, `sec-` se renvoient de la même façon ; **ne renvoie que vers un identifiant que tu connais** (les tiens, ceux de cette liste, ou ceux que tu as vus dans le fichier d'un autre rédacteur s'il existe déjà). Un renvoi non résolu est signalé à l'assemblage.

**Nouvelles figures** : tu peux en créer avec matplotlib (script Python dans `Rapport-academique/figures/scripts/`, image dans `Rapport-academique/figures/`, préfixe du nom = numéro de chapitre, ex. `03-etats-video.png`). Style sobre : fond blanc, police sans empattement, couleurs bleu `#0b3d5c`, bleu moyen `#1f5f8b`, gris, un accent orange `#c8791a` ; résolution 200 dpi ; texte lisible, pas de chevauchement (regarde l'image avec Read avant de la citer). **N'utilise que des données vérifiées du dépôt.** Vérifie toujours le rendu.

**Plans par chapitre** (à développer en paragraphes ; tu peux ajouter des sections si le fond l'exige)

*R1, Introduction générale* : quatre paragraphes de contexte (du domaine vers le problème), puis trois sous-titres non numérotés (`## Objectif du projet {.unnumbered}`, `## Approche retenue {.unnumbered}` avec le périmètre et le hors-périmètre, `## Organisation du rapport {.unnumbered}` avec un paragraphe par groupe de chapitres).

*R1, Chapitre 1 « Contexte général du projet »* : 1.1 Introduction ; 1.2 La kinésithérapie et la rééducation à domicile (notions, parcours de soin, exercices prescrits, rôle du patient) ; 1.3 Le suivi des exercices à distance : problématique (adhésion, qualité d'exécution, absence de retour) ; 1.4 Les méthodes traditionnelles (consigne orale ou écrite, carnet, démonstration, séances de contrôle) et leurs limites ; 1.5 Solutions existantes (applications de télérééducation, retour vidéo avec le thérapeute, applications de fitness à estimation de pose) et leurs limites : ne cite que ce que les références vérifiées permettent d'étayer, sinon reste général et dis-le ; 1.6 Problématique scientifique et technique ; 1.7 Solution proposée : Coach-Kine ; 1.8 Objectifs fonctionnels et techniques, périmètre et hors-périmètre ; 1.9 Méthodologie de conduite du projet (équipe de six, sprints 0 à 3, contrats figés à J2, stubs, journaux, fiches de décision, revues, usage encadré d'assistants d'IA selon `AGENTS.md`, outils de suivi, planification : figure de calendrier des sprints à construire d'après `docs/sprints/`) ; 1.10 Conclusion.

*R2, Chapitre 2 « État de l'art »* : 2.1 Introduction ; 2.2 Vision par ordinateur et analyse du mouvement humain ; 2.3 Estimation de pose humaine (approches ascendantes et descendantes, méthodes par régression directe, cartes de chaleur, modèles légers pour mobile : DeepPose, OpenPose, HRNet, BlazePose, selon les références vérifiées) ; 2.4 MediaPipe Pose (architecture générale, 33 points, coordonnées normalisées et monde, visibilité, mode vidéo, limites : occlusions, cadrage, vêtements) ; 2.5 Extraction des points clés et calcul des angles articulaires (principe géométrique, produit scalaire, angle de genou, de hanche, du tronc, élévation du bras ; figure de la topologie des 33 points et figure des angles, à construire) ; 2.6 Détection et comptage des répétitions (signal 1D, lissage, détection de pics ou de seuils, machine à états, robustesse) ; 2.7 Classification des erreurs d'exécution (règles expertes, apprentissage supervisé, réseaux profonds pour séquences) ; 2.8 Random Forest et méthodes alternatives (arbres, bagging, importance des variables, avantages sur petit jeu de données ; comparer régression logistique, SVM, gradient boosting, réseaux de neurones, avec leurs limites) ; 2.9 Évaluation des modèles de ML (précision, rappel, F1 par classe, F1 macro, courbes ROC et AUC, calibration, matrice de confusion, déséquilibre des classes) ; 2.10 Validation croisée par participant et généralisation à de nouvelles personnes (fuite de données entre séquences d'un même sujet, validation « leave-one-subject-out », validation imbriquée pour le réglage) ; 2.11 Jeux de données de rééducation existants et REHAB26 (d'après les références vérifiées ; si la source de REHAB26 est introuvable, dis-le) ; 2.12 Synthèse comparative et positionnement de Coach-Kine (tableau comparatif sobre : approche, avantages, limites, pertinence) ; 2.13 Conclusion. Explique chaque notion avec précision et indique à chaque fois **ce qui est retenu pour Coach-Kine et pourquoi** (en t'appuyant sur `fiche-M2`, `fiche-M3`, `ai/README.md`).

*R3, Chapitre 3 « Analyse et conception »* : 3.1 Introduction ; 3.2 Acteurs ; 3.3 Besoins fonctionnels ; 3.4 Besoins non fonctionnels ; 3.5 Architecture globale (monolithe modulaire, contrats, `fig-architecture`) ; 3.6 Architecture du module d'IA (`fig-pipeline-ia`, `fig-analyze`) ; 3.7 Architecture du backend ; 3.8 Architecture du frontend (`fig-frontend`) ; 3.9 Modèle de données (`fig-modele-donnees`) ; 3.10 Diagrammes UML : cas d'utilisation (`fig-cas-utilisation`), séquence (`fig-sequence-upload`), classes (`fig-classes-c4`), activité (`fig-analyze`) et états (cycle de vie d'une vidéo, à construire d'après le code du backend) ; pour **chaque diagramme** : son objectif, les éléments qui le composent, son fonctionnement, son importance dans le projet (en paragraphes) ; 3.11 Conclusion. Les besoins : un tableau est acceptable, mais commente-le et discute l'état de réalisation.

*R3, Chapitre 4 « Étude technique »* : 4.1 Introduction ; une section par technologie ou famille, qui explique **son usage concret dans Coach-Kine** (où, comment, avec quelle version ou configuration), **pourquoi elle a été choisie** (critères), **les alternatives écartées** et ce que le choix coûte : Python ; MediaPipe ; OpenCV ; NumPy et pandas ; scikit-learn ; FastAPI (et Pydantic, contrats) ; PostgreSQL (et SQLAlchemy) ; Next.js, React et TypeScript ; Docker et Docker Compose (et Caddy) ; GitHub Actions (exécuteur auto-hébergé) ; MLflow et DagsHub ; SonarQube ; JMeter ; Prometheus et Grafana ; hébergement (Azure VM Spot, Vercel). Termine par un tableau de synthèse (couche, technologie, rôle, alternative écartée) commenté, puis une Conclusion.

*R4, Chapitre 5 « Réalisation et mise en œuvre »* (partie essentielle) : 5.1 Introduction ; 5.2 Organisation du projet (arborescence du dépôt, propriété des dossiers, contrats) ; 5.3 Extraction des points clés depuis les vidéos (`pose.py`, format C8, NaN et non zéro) ; 5.4 Traitement des données (REHAB26, étiquettes, séparation par participant, nettoyage, vidéos de test) ; 5.5 Calcul des variables biomécaniques ; 5.6 Comptage des répétitions ; 5.7 Classification des erreurs (règles, forêt aléatoire, seuil de décision) ; 5.8 Pipeline d'analyse `analyze()` (contrôles, repli, codes d'échec) ; 5.9 Entraînement, évaluation et promotion des modèles (MLflow, porte champion / challenger) ; 5.10 Intégration backend et IA ; 5.11 Authentification et rôles ; 5.12 Intégration frontend et mode démo ; 5.13 Interfaces patient, kinésithérapeute et administrateur (captures réelles du dépôt, chacune avec titre et commentaire ; dis clairement quelles captures sont en mode démo et lesquelles en API réelle ; ne prétends pas qu'une capture de la version en ligne existe : le dépôt n'en contient pas) ; 5.14 Déploiement (`fig-deploiement`) ; 5.15 Chaîne CI/CD (`fig-cicd`) ; 5.16 Surveillance en production (`fig-surveillance`) ; 5.17 Conclusion. Place au moins huit extraits de code commentés répartis dans le chapitre.

*R5, Chapitre 6 « Répartition des responsabilités »* : 6.1 Introduction ; 6.2 Principe d'organisation (propriété des dossiers par CODEOWNERS, contrats, frontière M1 / M6, un tableau récapitulatif) ; 6.3 à 6.8 un paragraphe développé par membre (M1 à M6) : rôle, responsabilités, technologies, fonctionnalités concernées, livrables, interactions avec les autres membres ; style rédigé, pas de grille répétée ; 6.9 Interfaces entre membres et coordination (qui livre quoi à qui, comment les désaccords ont été réglés : par exemple la PR « contrat » fusionnée sans approbation) ; 6.10 Lecture prudente des contributions (limites des comptes de commits, rôle de M6, test utilisateur non documenté) ; 6.11 Conclusion. Pour M6, sépare clairement ce qu'il reprend (composants existants dont il devient responsable) et ce qui reste à faire de sa part (tâches M1.20, M1.36, M1.39) ; aucune contribution déjà réalisée ne lui est attribuée.

*R5, Chapitre 7 « Tests et évaluation »* : 7.1 Introduction ; 7.2 Stratégie de test ; 7.3 Tests unitaires ; 7.4 Tests d'intégration ; 7.5 Tests fonctionnels (frontend, parcours) ; 7.6 Tests de performance (JMeter : conditions, seuils, ce qu'ils ne mesurent pas ; temps d'analyse sur PC, non mesuré sur la VM) ; 7.7 Tests de sécurité (rôles, 403 et 404, JWT, bcrypt, secrets, analyse statique SonarQube ; limites : pas de limitation des tentatives de connexion, pas d'étude RGPD) ; 7.8 Évaluation des modèles IA (métriques, protocole de validation par participant, résultats réels pour le squat et le bras, comparaison règles / Random Forest / seuil, matrice des erreurs si disponible ; figure comparative à construire d'après les valeurs du dépôt) ; 7.9 Limites du jeu de données REHAB26 (5 participants, 3 caméras, répétitions corrélées, généralisation) ; 7.10 Vidéos réelles et conclusions prudentes ; 7.11 Ce qui n'a pas été validé ; 7.12 Conclusion. Chaque effectif de tests est daté et son mode de comptage précisé.

*R6, Chapitre 8 « Difficultés, limites et perspectives »* : 8.1 Introduction ; 8.2 Difficultés rencontrées (données, généralisation, comptage, déploiement sans port ouvert, quota Azure et VM Spot, Quality Gate refusée à la première analyse, contrat fusionné sans approbation, mode `stub` oublié en ligne, Caddy et `/metrics`…) : pour chacune, le problème, les solutions envisagées, la solution retenue, la limite qui persiste ; 8.3 Limites techniques ; 8.4 Limites méthodologiques et organisationnelles (dont `main` non protégée, test utilisateur, RGPD) ; 8.5 Perspectives (à court et à moyen terme) ; 8.6 Conclusion.

*R6, Conclusion générale* : bilan critique du projet, objectifs atteints et non atteints, résultats, apports techniques et d'équipe, perspectives, ouverture.

*R7, Annexes* : A. Contrats d'interface C1 à C8 (propriétaire, objet, consommateurs, état) ; B. Routes de l'API (d'après `docs/contrats/` et `backend/app/`, vérifiées dans le code) ; C. Catalogue des codes d'erreur et messages (d'après `data/catalogs/` : squat et bras, codes d'échec) ; D. Chronologie du projet (sprints, jalons, déploiements, incidents, d'après les journaux et `docs/sprints/`) ; E. Fiches de décision (numéro, titre, état) ; F. Variables d'environnement et configuration de déploiement (noms seulement, jamais de valeurs secrètes) ; G. Informations non disponibles dans le dépôt et à renseigner par l'équipe (noms complets des membres, encadrant, source de REHAB26, capture de la version en ligne, résultats du test utilisateur, expériences de la partie 11…). Les tableaux sont ici à leur place ; fais précéder chaque annexe d'un court paragraphe.

## 6. Livraison

1. Écris ton ou tes fichiers dans `Rapport-academique/chapitres/` (un fichier par chapitre ; écris en plusieurs fois si nécessaire en complétant le fichier).
2. Relis-toi : cohérence des chiffres avec les fiches, absence d'invention, conformité au balisage, absence de remarques d'équipe, longueur proche de la cible.
3. Ton dernier message (10 lignes maximum) liste : les fichiers écrits, le nombre de mots approximatif, les nouvelles figures créées (chemin, identifiant), les informations que tu n'as pas pu vérifier ou qui manquent au dépôt, et les renvois que tu as faits vers des identifiants de figures, tableaux ou sections d'autres chapitres.
