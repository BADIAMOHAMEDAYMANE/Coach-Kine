# Refonte de l'interface frontend (design v0.2)

| | |
|---|---|
| Branche | `m5/refonte-interface` |
| Identifiant | aucune tâche « refonte » dans `docs/sprints/` (Sprint 3 : M5.13 comptes admin, M5.14 vidéo annotée, M5.15 ajout de patient) : à créer en réunion, ou à rattacher au Sprint 3 |
| Dépend de | M5.3 à M5.12 (fusionnées) |
| Recoupe | M5.13 (page Comptes : laissée en attente de M4.17), M5.14 (lecteur de vidéo annotée gardé, branché sur « Revoir le geste ») |
| Périmètre | apparence de toute l'interface, à partir des maquettes et du prototype v0.2 ; architecture, données et règles inchangées |

Détail : [refonte-interface.md](refonte-interface.md) (direction visuelle, composants, pages, tableau de respect des
contrats, éléments non repris, propositions). Obstacles : n° 38 à 42 de
[obstacles-et-decisions.md](obstacles-et-decisions.md).

## Fait

- **Thème et socle** : palette « bande de kinésio », police Archivo variable (`@fontsource-variable/archivo`, seule
  dépendance ajoutée), titres étirés, focus de 3 px, mouvement réduit, lien « Aller au contenu », icône du site ;
  anciens noms de couleurs rattachés à la nouvelle palette.
- **Cadre** : `AppShell` (barre latérale bleu nuit, encart « Mode démo » en mock, utilisateur, déconnexion ; barre
  d'onglets en bas sur téléphone), branché sur la session et `RoleGuard`.
- **Connexion** : panneau illustré (chronophotographie animée une fois), comptes de démo en un clic en mock seulement.
- **Patient** : « Mes séances » (sélecteur avec mini-histogramme, chronophotographie au clavier, détail de la
  répétition tiré du `feedback`, « Revoir le geste », mot du kiné, « Cette semaine » calculée) ; « Mon programme »
  (nouvelle page) ; « Nouvelle vidéo » (étapes, glisser-déposer, logique d'envoi inchangée) ; ancienne adresse du
  résultat redirigée ; séance d'un autre patient « introuvable ».
- **Kiné** : liste des patients (pastille « N nouvelles »), tableau (histogramme, « x sur n », puces d'erreurs),
  séance choisie (chronophotographie), « Commenter la séance » avec puces « + Conseil » (`advice_fr`), matrice
  « Erreurs au fil des séances », programme avec boutons − / + (bornes du contrat) et avertissement de sortie.
- **Admin** : encart « Chiffres agrégés uniquement », chiffres clés (évolution calculée depuis `by_week`),
  histogramme par semaine (survol et clavier, tableau caché), activité par kiné sans nom ni minutes ; page « Comptes »
  en attente du contrat.
- **Mock** : statistique admin enrichie (4 semaines, totaux cohérents) ; aucune autre donnée ajoutée.
- **Supprimés** (remplacés) : `AppHeader`, `DemoBanner`, `VideoList`, `AnalysisStats`, `RepDots`, `ErrorSummary`,
  `RepetitionList`, `FeedbackItem`, `SessionCommentCard`.

## Critères vérifiés

| Critère | Résultat |
|---|---|
| `npm run gen:types` sans différence ; `typecheck`, `lint` | au vert |
| `npm test` | 147 tests (132 avant ; `refonte.test.ts` : 15) |
| `npm run build` mode démo ; mode réel (`NEXT_PUBLIC_API_URL` en HTTPS) | au vert ; build réel sans mot de passe ni e-mail de démo, sans adresse `localhost`, sans donnée du prototype |
| Parcours en mode démo (Chromium, build de production) : connexion, séances, clavier, échec, en attente, ancienne adresse, programme, envoi, kiné (séance, conseil, commentaire, matrice, programme, avertissement), patient 1, patient 2 (droits), admin, session expirée, 390 px | 49 / 49 |
| Parcours principal en mode réel (API locale, `AI_MODE=stub`) : envoi direct vers l'API, résultat (feedback du backend), « Cette semaine », kiné (conseil, commentaire), contournement du programme, statistiques réelles | 12 / 12 |
| Audit : 10 pages (connexion, patient, kiné, admin) à 360, 390, 768, 1024, 1280 px (défilement, cibles < 44 px, libellés, textes alternatifs) | aucun problème |
| Comparaison avec les 5 maquettes | conforme, aux écarts de contrat près (tableau de `refonte-interface.md`) |
| Seuls `frontend/` et `docs/journal/M5.md` modifiés ; `package.json` : seule `@fontsource-variable/archivo` ajoutée ; aucun fichier du prototype copié | OK |

## Reste à faire

- Créer ou rattacher l'identifiant de tâche au Sprint 3.
- M5.13 : page Comptes, après la PR « contrat » M4.17 (`/admin/users` sans nom de patient).
- M5.14 : vérifier « Revoir le geste » sur la vraie vidéo annotée dès que M4.16 la sert.
- Si C4 v1.1 ajoute une courbe d'angle ou un seuil par exercice : courbe sous la chronophotographie, objectif sur la jauge.
