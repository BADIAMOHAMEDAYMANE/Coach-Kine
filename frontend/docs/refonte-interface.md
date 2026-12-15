# Refonte de l'interface (design v0.2)

La refonte applique à l'interface existante la direction visuelle v0.2 (maquettes `login`, `patient`,
`patient-mobile`, `kine`, `admin` et prototype Next.js autonome, gardés hors du dépôt). **Le prototype a servi de
référence visuelle seulement** : son client API, son authentification, ses données de démo et ses routes ne sont pas
repris. L'architecture de M5.3 à M5.12 est conservée (client typé `api.ts`, mock fondé sur les exemples des contrats,
session, gardes de rôle, contrôles d'envoi, rafraîchissement, messages d'erreur, en-têtes de sécurité).

## Direction visuelle

| | |
|---|---|
| Idée centrale | **Chronophotographie** : chaque répétition dessinée en silhouette, à son instant réel ; on la choisit pour lire le verdict et le conseil |
| Couleurs (`globals.css`, `@theme`) | papier `#EEF2F5`, encre bleu nuit `#14233A`, nuit `#13203A` ; bande bleue `#1769D1` = correcte ; bande rose `#D63A6E` = à corriger ; rose foncé `#B02457` pour tout texte sur rose (contraste ≥ 4,5:1) |
| Police | **Archivo** à largeur variable, embarquée par `@fontsource-variable/archivo` (aucun appel à Google Fonts) ; titres étirés (`stretch`, 125 %), texte courant normal |
| Motif | bande de kinésio (`tape` : bouts arrondis, léger grain) pour la navigation active, les progressions et le mot du kiné |
| Règle | le rose n'est **jamais seul** : icône, libellé (« À corriger »), numéro ou partie du corps surlignée l'accompagnent |
| Accessibilité | lien « Aller au contenu », focus visible de 3 px, `prefers-reduced-motion` (animations coupées, silhouettes figées), cibles ≥ 44 px, graphiques avec texte alternatif ou tableau caché |
| Anciens noms | `brand`, `brand-dark`, `brand-mint`, `warn`, `warn-dark` gardés et rattachés à la nouvelle palette |

## Pages

| Route | Maquette | Contenu |
|---|---|---|
| `/login` | `login.jpg` | panneau bleu nuit (descente de squat décomposée, animée une fois, coupée si mouvement réduit), formulaire, messages existants (session expirée, identifiants, serveur injoignable) ; **comptes de démo en un clic en mock seulement** |
| Cadre des espaces | toutes | barre latérale bleu nuit (logo, navigation du rôle, encart « Mode démo » en mock, utilisateur, déconnexion) ; téléphone : barre du haut et **barre d'onglets en bas** |
| `/patient` « Mes séances » | `patient.jpg`, `patient-mobile.jpg` | sélecteur de séances (mini-histogramme par répétition), titre « Squat, jeudi 12 novembre », chronophotographie (souris, toucher, flèches, Début, Fin), détail de la répétition, vidéo annotée si elle existe, mot du kiné, « Cette semaine » ; statuts en attente / en cours (rafraîchis), échec expliqué ; `?seance=<id>`, `?sent=1` après un envoi ; séance d'un autre patient → « introuvable » |
| `/patient/videos/[id]` | — | ancienne adresse : redirige vers `/patient?seance=<id>` |
| `/patient/programme` (nouvelle) | — | un bloc par `ProgramItem` : geste attendu (silhouette animée), séries et fréquence, consignes du kiné, « Cette semaine », lien « Filmer cet exercice » ; conseils de cadrage |
| `/patient/upload` « Nouvelle vidéo » | — | étapes Choisir → Envoi → Analyse, exercices du programme seulement, cadrage, **glisser-déposer**, « Filmer maintenant » sur écran tactile, contrôles 60 s / 50 Mo / MP4-MOV, consentement, progression réelle (XHR direct vers l'API) et annulation, puis suivi dans « Mes séances » |
| `/kine` | `kine.jpg` | vue d'ensemble (patients, vidéos à consulter, analyses en cours), liste « Mes patients (N) » avec pastille « N nouvelles », aperçu |
| `/kine/patients/[id]` | `kine.jpg` | tableau des vidéos (date, exercice, pastille « Nouvelle », mini-histogramme, « x sur n », puces d'erreurs ×n), séance choisie (chronophotographie), « Commenter la séance » (commentaires, puces « + Conseil », formulaire), « Erreurs au fil des séances », programme avec boutons − / + et avertissement de sortie |
| `/kine/patients/[id]/videos/[videoId]` | — | résultat complet (même vue que le patient, textes pour le kiné) et formulaire de commentaire |
| `/admin` | `admin.jpg` | encart « Chiffres agrégés uniquement », chiffres clés, histogramme par semaine (survol **et focus clavier**, tableau caché pour les lecteurs d'écran), activité par kiné |
| `/admin/comptes` (nouvelle) | — | page d'attente : la gestion des comptes dépend de la PR « contrat » M4.17 (voir plus bas) |

## Composants

| Composant | Rôle | Remplace |
|---|---|---|
| `layout/AppShell` | cadre des espaces (barre latérale, barre du haut, onglets) | `AppHeader`, `DemoBanner` |
| `ui/Icon`, `ui/Wordmark`, `ui/button` (`buttonClass`), `ui/TapeProgress` | icônes, logo, boutons, progression en bandes | styles en dur |
| `video/PoseFigure` + `lib/pose.ts` | silhouette **schématique** à partir de l'exercice, de `key_angle_deg` et des codes C5 (partie du corps en rose) | — |
| `video/SessionTimeline` | chronophotographie : silhouettes à l'instant réel, bandes `start_s` → `end_s`, point à la hauteur de l'angle clé | `RepDots`, `AnalysisStats` |
| `video/RepDetail` + `lib/useReplay.ts` | « Revoir le geste » (vraie vidéo annotée à `start_s` si disponible, sinon silhouette animée), verdict, `message_fr` / `advice_fr`, angle clé sur une échelle neutre, précédente / suivante | `RepetitionList`, `FeedbackItem`, `ErrorSummary` |
| `video/RepBarcode` | mini-histogramme : une barre par répétition (amplitude, couleur = verdict) | `RepDots` |
| `patient/SessionPicker`, `patient/WeekBlock`, `patient/MyProgram` | sélecteur de séances, « Cette semaine », page programme | `VideoList`, carte « Mon programme » |
| `kine/SessionReview`, `kine/ErrorMatrix` | séance choisie et commentaire, matrice des erreurs | `SessionCommentCard`, `ErrorSummary` |
| `video/VideoDetailView`, `CommentForm`, `CommentList`, `FailureNotice`, `StatusBadge`, `kine/*`, `upload/*` | restylés, logique inchangée (`CommentForm` reçoit en plus les puces de conseils) | — |

Logique ajoutée, sans React et testée (`lib/refonte.test.ts`) : `lib/sessions.ts` (échelle neutre, libellés du
feedback, puces de conseil, semaine, matrice des erreurs, résumé), `lib/admin.ts`, `lib/navigation.ts`,
`lib/pose.ts`, `format.ts` (`formatDayLong`, `formatTime`, `formatDay`), `program.ts` (`stepValue`).

## Respect des contrats : élément du design → source → décision

| Élément du design | Source dans le contrat | Décision |
|---|---|---|
| Routes du prototype (`/sessions`, `/programs/current`, `/admin/stats`…) | C2 | **non reprises** : le client garde les routes de C2 |
| Envoi sans champ `exercise`, limite de 300 Mo | C2 multipart `file` + `exercise` ; C1 60 s / 50 Mo | envoi existant gardé (contrôles, exercices du programme, 409) |
| Codes `knee_valgus`, `shallow`… ; exercice `abduction` | C5 (`SHALLOW_SQUAT`…), C1 (`squat`, `arm_abduction`) | **codes et exercices du contrat** ; partie du corps surlignée indexée par les codes C5 (`PART_BY_CODE`, un test vérifie que chaque code des catalogues est couvert) |
| Textes de correction écrits dans le frontend | C5 : `feedback {rep_index, code, message_fr, advice_fr}` | titres, conseils et puces = **`feedback`** ; sans feedback, repli neutre « Erreur détectée (CODE) » ; répétition correcte : « Mouvement bien exécuté. », sans conseil inventé |
| Courbe d'angle échantillonnée sous les silhouettes | C4 : un `key_angle_deg` par répétition | **pas de courbe** : bandes `start_s` → `end_s` et un point par répétition à la hauteur de l'angle clé |
| Objectif chiffré (« Objectif ≤ 100° », trait pointillé, jauge vers l'objectif) | aucun seuil | **pas de seuil** : angle clé affiché et jauge sur une échelle neutre (bornes de l'articulation : 180° → 60° pour le genou, 0° → 180° pour le bras) |
| Silhouettes calculées | exercice, `key_angle_deg`, codes d'erreur | autorisées **comme schéma**, mentionnées « silhouettes schématiques » sous la chronophotographie et dans les textes alternatifs |
| « Revoir le geste » animé | `annotated_video_url` (C2) | vraie vidéo annotée à `start_s` si elle est lisible ; sinon silhouette animée ; lecteur existant gardé |
| Un commentaire par séance, « Mettre à jour le commentaire » | C2 : `comments[]`, `POST` seulement | liste des commentaires + « Envoyer le commentaire » ; puces « + Conseil » = `advice_fr` du feedback ; 1 à 2000 caractères |
| « Rééducation du genou, suivie depuis le 3 novembre » | `UserOut {id, email, full_name, role, active}` | **non repris** : e-mail et résumé des vidéos (ligne existante) |
| Programme à un exercice, `doneThisWeek` | `Program`, `ProgramItem` (bornes 1–10, 1–50, 1–14) | un bloc par `ProgramItem`, boutons − / + aux bornes du contrat, `PUT` de la liste complète ; lecture du programme par le kiné : contournement de M5.10 gardé (`GET /kine/patients/{id}/program` toujours absente de C2) |
| « 3 séances sur 3, objectif atteint » | calculable | vidéos de l'exercice envoyées cette semaine (heure locale, lundi → dimanche, tous statuts) comparées à `frequency_per_week` (`weekProgress`, testé) |
| « Erreurs au fil des séances » | `analysis.reps[].errors` | répétitions par code C5 sur les 5 dernières vidéos analysées, détails chargés avec le cache et la limite de M5.9 (`errorMatrix`, testé) |
| Admin : minutes par kiné, « dernière connexion » | `KineUsage {kine_id, patients, videos}`, `UserOut` | **non repris** |
| Admin : noms des kinés | `kine_id` seulement ; `GET /admin/users` sans format dans C2 | kinés désignés « Kiné 1, Kiné 2… » (les plus actifs d'abord) ; aucun nom |
| Admin : « kinés actifs », « +17 % » | `by_kine`, `by_week` | « kinés avec au moins une vidéo » (`by_kine`) ; évolution des vidéos entre les deux dernières semaines de `by_week` (`weeklyChange`, testé) |
| Admin : « vidéos analysées » | `videos_uploaded` | libellé exact : « vidéos envoyées » |
| Page Comptes (filtre, recherche, désactivation) | `GET` / `PATCH /admin/users` cités dans C2, **sans format** ; `UserOut.full_name` contredirait « aucun nom de patient » sur `/admin/*` (journal M4, M4.12) | **page d'attente** sans données ; réalisée avec M5.13 après la PR « contrat » M4.17 |
| Données de démo du prototype (Samira B., M. Alaoui…) | C7 : `seed.json` | **aucune** ; mock existant ; seule la statistique admin du mock est enrichie (3 semaines avant celle de l'exemple, totaux recalculés, testé) |
| Comptes de démo en un clic | C7 | mock seulement ; en mode réel, ni boutons ni comptes ni mots de passe dans la page ou le build |

## Éléments du design non repris

- Courbe d'angle continue et trait d'objectif ; jauge « vers l'objectif » (aucune donnée dans C4, aucun seuil).
- Pathologie, zone du corps et date de début de suivi des patients (absentes de `UserOut`).
- Colonne « Minutes » par kiné, noms des kinés, « dernière connexion » et gestion des comptes (contrat incomplet).
- Modification d'un commentaire existant (C2 n'a que `POST`).
- Options `agentRules: false` et `experimental.agentUpgrade: false` du `next.config.ts` du prototype : elles existent
  dans Next.js 16.4.6 mais n'apportent rien au dépôt. `frontend/AGENTS.md` est déjà versionné avec son bloc géré par
  Next.js, et les alertes de mise à jour de sécurité restent utiles. Les en-têtes de sécurité de M5.12 sont gardés.

## Propositions pour M2, M3 et M4

- **M3 (avec M2 et M4), C4 v1.1** : champ facultatif par répétition, par exemple
  `angle_trace: list[float] | None` (angle clé échantillonné, à 10 Hz, entre `start_s` et `end_s`), pour tracer
  une vraie courbe sous les silhouettes.
- **M2 et M3** : un seuil de référence par exercice (ex. `target_angle_deg` dans C1 ou C5, validé par un kiné) pour
  afficher un objectif sur la jauge ; tant qu'il n'existe pas, l'échelle reste neutre.
- **M4, C2 v1.1** : `minutes_analyzed` dans `KineUsage` ; format de `GET` et `PATCH /admin/users` (M4.17) avec le nom
  des kinés seulement, jamais celui des patients ; éventuellement `last_login_at` pour l'admin.

## Vérifications

Résultats détaillés : [taches-refonte.md](taches-refonte.md). Captures (mode démo, 1280 et 390 px) :

| Page | Ordinateur | Téléphone |
|---|---|---|
| Connexion | [refonte-connexion-ordinateur.png](captures/refonte-connexion-ordinateur.png) | [refonte-connexion-telephone.png](captures/refonte-connexion-telephone.png) |
| Mes séances | [refonte-patient-seances-ordinateur.png](captures/refonte-patient-seances-ordinateur.png) | [refonte-patient-seances-telephone.png](captures/refonte-patient-seances-telephone.png) |
| Mon programme | [refonte-patient-programme-ordinateur.png](captures/refonte-patient-programme-ordinateur.png) | [refonte-patient-programme-telephone.png](captures/refonte-patient-programme-telephone.png) |
| Nouvelle vidéo | [refonte-patient-envoi-ordinateur.png](captures/refonte-patient-envoi-ordinateur.png) | [refonte-patient-envoi-telephone.png](captures/refonte-patient-envoi-telephone.png) |
| Kiné · fiche patient | [refonte-kine-ordinateur.png](captures/refonte-kine-ordinateur.png) | [refonte-kine-telephone.png](captures/refonte-kine-telephone.png) |
| Kiné · résultat complet | [refonte-kine-resultat-ordinateur.png](captures/refonte-kine-resultat-ordinateur.png) | [refonte-kine-resultat-telephone.png](captures/refonte-kine-resultat-telephone.png) |
| Admin | [refonte-admin-ordinateur.png](captures/refonte-admin-ordinateur.png) | [refonte-admin-telephone.png](captures/refonte-admin-telephone.png) |
