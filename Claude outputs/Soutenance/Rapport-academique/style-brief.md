# Fiche de style : méthode rédactionnelle du rapport SafeInvestAI

Source : lecture intégrale de `safe.txt` (4341 lignes) et inspection visuelle des pages PDF 1, 2, 18, 22, 36, 57, 75, 81, 97, 102, 111. Rapport de stage EMSI, 113 pages A4 (PDF = page arabe + 15). 40 figures, 44 tableaux, 31 références. À imiter : la méthode, jamais le contenu.

## 1. Plan du rapport de référence

Mots comptés sur le texte brut (légendes et en-têtes inclus, donc approximatifs). Pages : numérotation du rapport.

| Partie | Pages | Mots | Figures / tableaux |
|---|---|---|---|
| Couverture, dédicace, remerciements, résumé, abstract, glossaire, abréviations, listes, TDM (i à xiv) | 15 | ~6 800 | |
| Introduction générale (contexte, Objectif du projet, Approche retenue, Organisation du rapport) | 2 | 850 | |
| Ch. 1 Contexte général du projet | 19 | 5 550 | 5 / 9 |
| Ch. 2 État de l'art | 11 | 2 760 | 4 / 4 |
| Ch. 3 Analyse et conception | 25 | 6 140 | 13 / 13 |
| Ch. 4 Étude technique | 13 | 3 800 | 1 / 10 |
| Ch. 5 Réalisation et mise en œuvre | 23 | 6 030 | 17 / 8 |
| Conclusion générale et perspectives (Bilan, Limites, Perspectives) | 2 | 790 | |
| Bibliographie et Nétographie | 3 | 670 | |

**Ch. 1** : 1.1 Introduction (p4) ; 1.2 Organisme d'accueil (4-6 : présentation, marchés et routage, règles métier, structure d'accueil) ; 1.3 Étude de l'existant (6-10 : description, critique en 5 limites, problématique encadrée, solution proposée) ; 1.4 Besoins fonctionnels (10-14 : recensement BF-01 à 17, périmètre effectivement livré) ; 1.5 Besoins non fonctionnels (14-16 : BNF-01 à 11, contraintes, acteurs) ; 1.6 Conduite de projet (16-21 : choix méthodo, Scrum et rôles, carnet de produit et sprints, Gantt) ; 1.7 Conclusion.
**Ch. 2** : 2.1 Intro ; 2.2 TAL (règles, statistique, neurones) ; 2.3 LLM (Transformer, tokens, sortie probabiliste) ; 2.4 Sortie structurée et appel d'outil ; 2.5 Langues peu dotées (darija) ; 2.6 Vecteurs et similarité ; 2.7 Apprentissage supervisé, démarrage à froid ; 2.8 Orchestration évènementielle, idempotence ; 2.9 Délai de réponse et conversion ; 2.10 Étude comparative des approches ; 2.11 Conclusion.
**Ch. 3** : 3.1 Intro ; 3.2 Diagrammes UML employés (avec réserve) ; 3.3 Principe directeur « l'IA propose, le code décide » ; 3.4 Cas d'utilisation (global, raffinement, conformité, 5 descriptions textuelles) ; 3.5 Modélisation dynamique (3 séquences, 2 activités, 1 états-transitions) ; 3.6 Modélisation statique (classes, MPD, portée des unicités) ; 3.7 Conception du dialogue (slot filling, contrat LLM, relance, garde-fous) ; 3.8 Architecture en six couches ; 3.9 Conclusion.
**Ch. 4** : 4.1 Intro ; 4.2 Environnement matériel et logiciel ; 4.3 Technologies (une sous-section par technologie) ; 4.4 Études comparatives (orchestration, SGBD) ; 4.5 Déploiement ; 4.6 Sécurité et conformité ; 4.7 Conclusion.
**Ch. 5** : 5.1 Intro ; 5.2 Dépôt ; 5.3 Chaîne de traitement (7 sous-sections, une par étape) ; 5.4 Volet science des données ; 5.5 Tests et validation ; 5.6 Mise en production ; 5.7 Démonstration (captures) ; 5.8 Conclusion.

Profondeur : trois niveaux de numérotation maximum (1.3.2). Les chapitres 3 et 5, cœur du travail, font chacun 6 000 mots ; l'état de l'art est le plus court (2 760).

## 2. Squelette récurrent d'un chapitre

1. **Page de titre de chapitre** seule (voir §9).
2. **N.1 Introduction**, 1 à 2 paragraphes : ce que fait le chapitre, l'ordre des sections, et souvent la raison de cet ordre. Formules : « Ce chapitre situe le projet dans son environnement. Il présente d'abord…, puis analyse…, avant de… » ; « Ce chapitre traduit le cadrage du chapitre 1 et les notions du chapitre 2 en modèles de conception. » ; « L'ordre adopté n'est pas indifférent. » ; « Chaque choix y est justifié au regard des contraintes du projet plutôt que présenté comme allant de soi, et les solutions écartées sont indiquées lorsque la comparaison éclaire la décision. » Le chapitre 2 annonce même la question à laquelle chaque section répond.
3. **Développement** : sections qui commencent par une phrase de situation, puis le contenu, puis une phrase de portée (« Cette propriété n'est pas un défaut… elle est constitutive… »).
4. **N.dernier Conclusion**, un seul paragraphe de 6 à 9 lignes : « Ce chapitre a présenté… : A, qui… ; B, qui… ; C… » (énumération à points-virgules, chaque item rappelle l'apport et sa réserve éventuelle), puis une **phrase de transition** isolée : « Les technologies retenues pour mettre en œuvre cette conception sont présentées et justifiées dans le chapitre suivant. » / « Le bilan de ce travail, ses limites et ses prolongements sont exposés dans la conclusion générale. »

Renvois croisés systématiques entre chapitres : « comme l'établissent les travaux cités au chapitre 2 », « exposé en détail au chapitre 3 », « réserve analysée au chapitre 3 ». Les notions sont annoncées en amont et reprises en aval (la sortie probabiliste, établie en 2.3.3, fonde 3.3, puis 5.3.5).

**Introduction générale** : 4 paragraphes de contexte (du métier vers le problème), puis trois sous-titres non numérotés : Objectif du projet, Approche retenue (avec périmètre et ce qui est hors périmètre), Organisation du rapport (un paragraphe par groupe de chapitres).

## 3. Traitement des objets (diagramme, tableau, capture, code, métrique)

**Diagramme UML.** Avant : une seule phrase d'annonce qui nomme la figure et son objet (« La figure 3.2 présente une vue d'ensemble des cas d'utilisation et de leurs relations avec les acteurs identifiés au chapitre 1. »). Figure centrée, légende dessous. Après : 3 à 10 lignes (un à deux paragraphes) qui ne redécrivent pas le dessin mais disent : (a) une convention de lecture (acteurs principaux à gauche, systèmes tiers à droite) ; (b) ce que le diagramme fait apparaître (un unique cas déclencheur, les relations include/extend) ; (c) la conséquence de conception ou la justification (« ce qui traduit le parti pris du projet »). Éléments commentés : acteurs, relations, points de bascule, annotations ajoutées. Exemples : séquence 3.5 = « Deux points méritent d'être relevés » (contrôle d'unicité en tête, latence volontaire du regroupement) ; classes = 2 paragraphes sur Contact versus Lead, classe externe, classe Correspondance ; états-transitions = écart assumé entre 6 statuts stockés et la modélisation métier, avec le coût de ce choix. Les diagrammes sont précédés d'un tableau (3.1) listant chaque type de diagramme, sa vue et son apport, et d'une **réserve critique** sur l'adéquation d'UML à une chaîne n8n. Les cas d'utilisation textuels sont des tableaux à rubriques fixes (Identifiant, Acteur principal, Acteurs secondaires, Objectif, Pré-conditions, Post-conditions, Scénario nominal numéroté, Alternative A1, Exception E1), suivis d'un commentaire sur l'ordre des étapes et les exceptions.

**Tableau.** Légende **au-dessus**, « Tableau 3.11 : Structure de l'outil… », numérotation par chapitre. Un tableau est toujours annoncé (« Le tableau 1.1 les recense ») et suivi d'un commentaire de 3 à 10 lignes qui interprète (« Les deux premières dispositions se distinguent des cinq suivantes : elles ne détectent pas un incident, elles le rendent impossible. »). Colonnes typiques : Réf./Critère, contenu, Justification ou État. Il y a jusqu'à 13 tableaux dans un chapitre : usage massif, voir défauts.

**Capture d'écran** (5.7). Introduction : « prises sur l'environnement de production… données personnelles masquées ». Légende dessous (« Figure 5.8 : Conversation de qualification en français »). Commentaire de 5 à 10 lignes qui lit la capture pas à pas (« Le déroulement mérite d'être suivi pas à pas : le premier message renseigne trois champs… ») et la relie à une décision antérieure, ou à une règle vérifiée en conditions réelles. Les captures sont suivies de la mise en garde sur les volumes (5.7.6).

**Extrait de code, équation.** Aucun listing ni équation dans le rapport. La similarité cosinus est définie en prose, avec sa limite d'interprétation. Le code n'apparaît que par ses règles (« retient le numéro dès qu'au moins neuf chiffres sont présents »). À adapter si Coach-Kine montre du code : le référentiel ne fournit pas de modèle.

**Métrique.** Définie en mots avant d'être donnée : « L'exactitude désigne ici la proportion de champs correctement restitués parmi les champs effectivement présents… ». Tableau par champ (précision, rappel, F1, effectif n), tableau par langue, graphique, puis trois enseignements numérotés en prose, puis la portée du résultat. Le choix d'une mesure par champ plutôt que globale est justifié. Précision, rappel et F1 ne sont pas définis (voir défauts).

## 4. Justification d'un choix technologique

Schéma en quatre temps, toujours le même : (1) besoin et contrainte qui orientent le choix (« Ces trois besoins ont orienté le choix vers un système relationnel ») ; (2) familles de solutions envisagées (propriétaire, open source, développement spécifique) ; (3) **tableau comparatif** en critères × alternatives, la colonne retenue étant marquée « retenu » dans l'en-tête (7 critères pour l'orchestration : délai, liberté de la logique, visibilité, reprise sur erreur, secrets, coût, réversibilité) ; (4) **paragraphes argumentés** qui écartent chaque alternative avec son motif propre, y compris en reconnaissant ses forces (« MongoDB a été écarté malgré la souplesse de son modèle documentaire, qui aurait pourtant convenu… »). Un argument non technique, formulé par l'organisme, est cité comme tel. Les technologies uniques (Claude, Supabase) ont une sous-section : description, usage restreint, tableau des paramètres avec une colonne « Justification », et aveu explicite des réglages non explorés (« Réglage non exploré faute de temps »). Un récapitulatif final regroupe toutes les technologies avec leur rôle. Le chapitre cite les sources officielles en netographie ([18], [19], [20], [21]).

## 5. Construction de l'état de l'art

- Il est volontairement limité : « non pas de façon exhaustive, mais en se limitant strictement aux notions dont la suite du rapport a besoin ». Chaque section répond à une question de la suite.
- Progression : historique (règles, statistique, neurones, Transformer) → fonctionnement (tokens, probabilités) → conséquences pour le projet (sortie structurée, langues peu dotées, vecteurs, apprentissage supervisé, idempotence) → notion venue d'ailleurs (délai de réponse) → comparaison.
- Chaque notion finit par un lien explicite avec le projet (« Appliquée au présent projet, cette technique permet de… » ; « C'est de cette distinction que procède toute l'architecture décrite dans ce rapport »).
- Les tableaux comparent deux familles (régression logistique contre gradient boosting) ou trois politiques (au plus/au moins/exactement une fois), puis la décision est tirée du contexte (« C'est cette considération, et non une supériorité intrinsèque, qui a conduit à retenir… »).
- Citations numériques [n] en fin de proposition, 1 à 3 par page, sources académiques primaires (Vaswani, Brown, Reimers), ouvrages de référence, Kleppmann. Les limites de la littérature sont dites (« inégalement documentée pour les dialectes arabes »).
- L'étude comparative des approches est placée en fin de chapitre 2 et non au chapitre 1, avec une justification explicite : on ne peut justifier d'avoir encadré un modèle qu'après avoir expliqué ce qu'est un modèle.

## 6. Résultats, limites, esprit critique

- **Portée avant chiffres** : le résultat est toujours borné par son protocole. Formule répétée dans le résumé, l'abstract, 5.5.2, 5.8 et la conclusion : « résultat qui vaut pour ce corpus contrôlé et non pour des conversations commerciales réelles ».
- **Fait réalisé / non réalisé** : colonnes « État » (Actif / Non mis en place ; Effective / Honoré mais non consigné / Conçu, non activé) ; section 1.4.2 « Périmètre effectivement livré » qui nomme ce qui n'a pas abouti.
- **Échec ou résultat partiel** : scénario T-14 « partiellement validé », décomposé en deux volets, dont un non vérifiable et pourquoi ; test T-10 dont on précise ce qu'il ne couvre pas ; avertissement que « plusieurs de ces scénarios ont échoué lors de leurs premières exécutions », avec cause puis correction pour trois d'entre eux.
- **Résultat flatteur relativisé** : parité 98 % entre langues déclarée « la plus notable et la plus fragile », avec arithmétique (« l'écart entre 98 % et 100 % ne représente que deux champs erronés »). Dashboard : « Cette précision aurait pu être omise… Elle est nécessaire ».
- **Le modèle de scoring** : « Le modèle entraîné sur données synthétiques ne prédit rien d'utile… Présenter autrement ce résultat serait trompeur. »
- **Risque résiduel** documenté dans la conception (3.6.3) avec le correctif connu et son absence de mise en œuvre.
- **Conclusion** : Bilan (un paragraphe par axe + un apprentissage personnel en « je »), Limites (un paragraphe dense énumérant ~8 limites, « car les taire affaiblirait ce bilan »), Perspectives (court, moyen, long terme), dernier paragraphe de recul. Les enseignements de campagne sont aussi numérotés en 5.5.4.

## 7. Voix et ton

- Personne : impersonnelle. Zéro « nous ». « je » seulement dans dédicace, remerciements, 1.2.1 (« qui m'a été confié ») et le bilan personnel. « on » rare (« on entend par », « on observe »). Sujets : le système, le modèle, le code, ce chapitre. Pour six rédacteurs : garder l'impersonnel, ne pas introduire « nous » massivement.
- Temps : passé composé passif pour ce qui a été fait (« a été retenu », « a été conduite ») ; présent pour la conception, le fonctionnement et le rôle du chapitre ; conditionnel pour l'hypothétique et le non-réalisé (« rendrait », « consisterait ») ; presque pas de futur.
- Registre : soutenu, sans familiarité, sans « on va voir ». Connecteurs logiques réguliers : « D'une part… d'autre part », « en revanche », « toutefois », « par conséquent », « il convient de », « il importe de », « mérite d'être relevé » (12 occurrences de « mérite » : tic à éviter, voir §11).
- Paragraphes : 4 à 8 lignes (60 à 110 mots), chacun porte une idée et se termine par sa conséquence. Rarement moins de 3 lignes.
- Listes : seulement deux listes à tirets cadratins dans tout le rapport (1.2.3, deux règles métier ; 1.4.2, sept éléments de périmètre), chacune avec un début en gras. Tout le reste est en prose ou en tableau. Pas de puces dans les chapitres 2 à 5. Étapes numérotées uniquement dans les tableaux de cas d'utilisation.
- Gras : intitulés « en ligne » des cinq limites en 1.3.2 (« **La dispersion.** Les messages… »), débuts de listes, légendes (« **Figure 3.2 :** »). Italique : termes anglais et noms de nœuds, titres d'ouvrages en bibliographie. Pas de gras dans le corps du texte autrement.
- Renvois : « figure 1.1 », « tableau 3.9 », « au chapitre 3 », « plus haut/ci-dessus », [n] ; jamais « section 4.1 » (aucun renvoi de ce type dans le rapport).

## 8. Conventions typographiques et numérotation

- Légendes : figures **sous** l'image, tableaux **au-dessus**, format « Figure 5.6 : Intitulé nominal, sans point » / « Tableau 4.7 : Comparaison des solutions… », numéro de chapitre + rang. Listes des figures et des tableaux avec numéro de page.
- Citations numériques entre crochets, ordre quasi chronologique, placées avant la ponctuation ; références multiples collées : « [14] [4] ».
- Identifiants des besoins : BF-01, BNF-01, US-01, CU-01, T-01. Guillemets français « ». Chiffres en lettres dans le texte courant (« quatre-vingt-seize messages »), pourcentage avec espace (98 %).
- Bibliographie en deux blocs à numérotation continue : Bibliographie [1]-[17] (auteurs en capitales), Nétographie [18]-[31] (« Consulté le JJ mois AAAA »). Six entrées recopiées :
  - [1] VASWANI, A., SHAZEER, N., PARMAR, N., USZKOREIT, J., JONES, L., GOMEZ, A., KAISER, L., POLOSUKHIN, I. « Attention Is All You Need », Advances in Neural Information Processing Systems, 2017.
  - [7] JURAFSKY, D., MARTIN, J. H. Speech and Language Processing, 3e édition, chapitres introductifs sur le traitement automatique du langage.
  - [15] HOSMER, D. W., LEMESHOW, S., STURDIVANT, R. X. Applied Logistic Regression, 3e édition, Wiley, 2013.
  - [17] OLDROYD, J., McELHERAN, K., ELKINGTON, D. « The Short Life of Online Sales Leads », Harvard Business Review, 2011.
  - [19] Documentation de l'interface de programmation d'Anthropic : messages, appel d'outil et sortie structurée. https://docs.claude.com/ Consulté le 06 juillet 2026.
  - [28] SCHWABER, K., SUTHERLAND, J. Le Guide Scrum : les règles du jeu. Rôles, évènements et artefacts du framework. https://scrumguides.org/ Consulté le 05 juillet 2026.
- Glossaire : tableau à deux colonnes « Terme / Définition retenue dans ce rapport », 10 entrées alphabétiques, définitions d'une à trois lignes, sans renvoi. Liste des abréviations : tableau « Sigle / Signification », 21 entrées alphabétiques, développement anglais puis traduction française.
- **Aucune annexe** dans le rapport de référence : il ne fournit pas de modèle d'annexes.

## 9. Mise en page

- Format A4, composé sous LaTeX, police Latin Modern Roman (corps 10-12 pt), texte justifié, interligne aéré.
- **Couverture** : barre verte en haut, logo de l'entreprise à gauche, logo EMSI + Honoris à droite, barre verte sous les logos ; « PROJET DE STAGE » en grandes capitales grises, « Année 2025-2026 » ; « THÈME : … » en gras ; filière « Ingénierie Informatique et Réseaux » et « Option : Intelligence Artificielle & Data Science » ; filet vert ; « Stage effectué au sein de … » en gris ; « Réalisé par : » (nom en gras) puis « Encadré par : » avec les deux encadrants (rôle et institution), précédés d'un filet vertical vert.
- **Ordre des pages liminaires** : couverture, Dédicace (i), Remerciements, Résumé (avec mots clés), Abstract (keywords), Glossaire, Liste des abréviations, Liste des figures, Liste des tableaux, Table des matières (xi-xiv), puis Introduction générale en chiffres arabes (page 1). Chiffres romains pour les liminaires. Dédicace en italique centrée, paragraphes courts « À… ».
- **Remerciements** : un paragraphe par personne ou groupe, ce que la personne a apporté de précis (« la latitude qu'elle m'a laissée dans les choix techniques »).
- **Pages de titre de chapitre** : page vide avec « Chapitre N » en vert puis le titre en gras noir, filet vert court dessous, numéro de page en bas.
- **Couleurs** : un seul vert foncé (titres de chapitre, sections, filets, en-tête de tableau avec texte blanc, lignes alternées vert très pâle). Texte noir. Figures sobres, souvent vertes.
- **En-têtes/pieds** : en-tête en italique « Chapitre 3. Analyse et conception » à gauche avec filet fin ; numéro de page centré en bas ; pas d'en-tête sur les pages de titre de chapitre.
- Intitulés : sections en gras vert, sous-sections en gras ; « Bibliographie et Nétographie » en titre vert avec sous-titres.

## 10. Cinq extraits à imiter

1. « Il faut souligner la portée exacte de cette garantie : elle porte sur la forme et jamais sur le fond. Un budget peut être structurellement valide et faux. » (2.4). **Retenir** : après avoir présenté un mécanisme, énoncer d'emblée ce qu'il ne garantit pas, en deux phrases dont la seconde est un exemple concret.
2. « La note portée sur ce diagramme signale les cas d'utilisation dont la réalisation est confiée au code plutôt qu'au modèle de langage. Cette distinction, qui n'appartient pas au vocabulaire UML, a été ajoutée volontairement : elle constitue l'information de conception la plus importante du système. » (3.4.2). **Retenir** : le commentaire d'un diagramme dit ce qui a été ajouté ou choisi, et pourquoi, au lieu de décrire les boîtes.
3. « MongoDB a été écarté malgré la souplesse de son modèle documentaire, qui aurait pourtant convenu à un schéma de qualification amené à évoluer. Le motif tient à la nature des garanties recherchées. » (4.4.2). **Retenir** : reconnaître le point fort de l'alternative écartée avant de donner la raison décisive.
4. « Cette précision aurait pu être omise, le tableau de bord étant plus flatteur sans elle. Elle est nécessaire : un indicateur produit sur quelques jours d'activité ne peut pas être présenté comme une mesure de performance. » (5.7.6). **Retenir** : la franchise sur la valeur d'un résultat est présentée comme un choix éditorial assumé.
5. « Plusieurs limites doivent être énoncées, car les taire affaiblirait ce bilan. Le modèle de score de conversion, entraîné sur données synthétiques faute d'historique, constitue une infrastructure préparée et non un outil de prévision. » (Conclusion). **Retenir** : ouvrir les limites par leur justification, puis les formuler comme des constats nets avec leur cause.

## 11. Défauts du rapport de référence à ne pas reproduire

- **Bibliographie incohérente** : 12 références sur 31 ne sont jamais citées dans le texte ([2], [12], [22] à [27], [29], [30], [31], vérifié par recherche des « [n] »). Numérotation hors ordre d'apparition (ch. 2 cite [7], [8], [9], [1], [11], [10]). [7] sans éditeur ni année ni pages. Aucun DOI, URL d'article ni pages. Pas d'ordre alphabétique. « Plusieurs travaux ont établi… » n'est étayé que par une seule source [17]. À faire dans Coach-Kine : une référence = au moins une citation dans le texte, pages ou DOI précisés.
- **Flottants mal placés** : le texte commente un tableau avant qu'il n'apparaisse (« Les deux dernières lignes du tableau sont décisives » en 2.7.1 ; 1.5.3 « Les quatre derniers acteurs de ce tableau » ; 3.4.4 ; 3.7.4 ; 4.6.3 « Le tableau est contrasté »). Toujours annoncer le tableau par son numéro avant de le commenter.
- **Excès de tableaux** (44), dont des tableaux de simple inventaire : matériel (4.1, avec modèle de portable), logiciel (4.2), outils (4.5) et récapitulatif (4.6) qui répète 4.2 et 4.3. Le critère de la fiche : un tableau pour comparer ou énumérer des attributs homogènes, la prose pour argumenter.
- **Tic d'écriture** : « mérite d'être relevé / précisé / justifié » (12 occurrences), « Il convient de », « Trois enseignements se dégagent » (deux fois), « Une précision indispensable ». Varier les amorces.
- **Résumé et abstract non alignés** : le résumé français parle d'une infrastructure « préparée », l'abstract d'une infrastructure « validated ». L'abstract mentionne Dakar et le regroupement, absents du résumé. Les deux versions doivent dire la même chose.
- **Métriques non définies** : précision, rappel et F1 figurent dans le tableau 5.5, seule l'exactitude est définie. Pas de formule, pas d'intervalle de confiance, pas de baseline de comparaison.
- **État de l'art générique** : la comparaison 2.10 oppose « solution du marché » à des approches abstraites, sans nommer un seul produit ni travail concret. L'état de l'art le plus court (11 pages) est aussi le moins appuyé sur des travaux publiés. Coach-Kine doit nommer des solutions et des travaux réels et vérifiés.
- **Pas d'annexes**, ni de code ni d'équation : le référentiel ne sert pas de modèle sur ces trois points.
- **Auto-référence appuyée** : plusieurs passages soulignent leur propre honnêteté (« Cette précision aurait pu être omise »). Bon réflexe, à doser : une ou deux fois, pas dans chaque chapitre.
- **Texte comptable** : 1.3.4 et 5.3 énumèrent des étapes d'une chaîne en autant de paragraphes très proches, ce qui donne un effet de documentation technique plutôt qu'un raisonnement.
