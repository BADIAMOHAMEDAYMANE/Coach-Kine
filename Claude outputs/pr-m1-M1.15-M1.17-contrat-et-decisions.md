Titre : M1.15 et M1.17 - Contrat C1 : taille des vidéos ; décisions 0011 et 0012 acceptées

## Quoi et pourquoi

**PR « contrat » (C1, C4) : à approuver par tous.**

M1.15 : C1 et C4 se contredisaient sur la taille des vidéos (C1 : ≤ 50 Mo, C4 : « pas de limite »). Les 50 Mo sont
gardés : c'est déjà ce qu'appliquent le frontend, l'API et leurs tests. Seule la raison change : ce n'est plus
Supabase Free, mais le disque de 30 Go de la VM (décision 0010). Aucun format ne change, aucun code à modifier.

M1.17 : les décisions 0011 (vidéos réelles du bras) et 0012 (squat) sont acceptées, avec leurs lignes CODEOWNERS.
La PR coche aussi les tâches du Sprint 2 fusionnées mais pas encore cochées.

## Ce qui a changé

- **`docs/contrats/C1-conventions.md`** : raison de la limite de 50 Mo (disque de la VM, envoi depuis un téléphone,
  contrôle par le frontend et l'API `VIDEO_TOO_LARGE`) ; plateformes en ligne de la décision 0010 (VM Azure, Vercel,
  DagsHub) au lieu de Hugging Face et Supabase ; ligne d'historique.
- **`docs/contrats/C4-analyse-ia.md`** (M3) : « Pas de limite de taille » remplacé par « pas de contrôle de taille dans
  l'IA : la limite de 50 Mo (C1) est appliquée avant l'analyse » ; ligne d'historique.
- **`contracts/coach_contracts/conventions.py`** : commentaire de `MAX_VIDEO_MB` seulement, valeur inchangée (50).
- **`infra/README.md`** : paragraphe « Taille des vidéos » à jour.
- **Décisions 0011 et 0012** : statut « Acceptée » (fiches et `docs/decisions/README.md`).
- **`.github/CODEOWNERS`** : `data/ground_truth/arm_abduction.csv` → M3. Il n'avait pas de ligne et revenait donc à
  M1 par défaut ; `squat.csv` était déjà à M2.
- **`docs/sprints/sprint-2.md`** : M1.14, M1.15, M1.17, M4.9, M4.10, M4.11, M5.9, M5.10 et M5.11 cochées ; M1.14
  annotée (exécuteur GitHub sur la VM, décision 0013).
- **`docs/journal/M1.md`** : entrée M1.15 et M1.17, avec le résultat du premier déploiement automatique.

## Tests

- `ruff check .` : propre. `pytest contracts` : 20 réussis.
- `python -m coach_contracts.export_schema` : schémas inchangés (`MAX_VIDEO_MB` n'est pas dans le schéma JSON). Les
  types du frontend n'ont donc pas à être régénérés.
- Premier déploiement automatique (fusion de la #87) : réussi en 2 min 20 s. Sur la VM, `check.sh` : 0 échec.

## Pour l'équipe

- **Tous** : approuver la PR (contrat C1). Rien à changer dans votre code.
- **M3** : page C4 modifiée (texte seulement) ; `data/ground_truth/arm_abduction.csv` vous revient dans CODEOWNERS.
- **M2** : décision 0012 acceptée.
- **M5** : le commentaire de `MAX_VIDEO_MB` dans `frontend/src/lib/constants.ts` parle encore de Supabase Free (la
  valeur est juste) : à corriger quand vous passerez dans ce fichier.
- **M4** : la page C3 dit encore que la base et les vidéos sont sur Supabase en ligne (décision 0010 : sur la VM).
- **Tous** : la décision 0013 (déploiement par l'exécuteur GitHub) reste « Proposée » jusqu'à ce que vous l'ayez lue.

## Vérifications

- [ ] Je n'ai modifié que mes propres dossiers (voir `.github/CODEOWNERS`) : `.github/`, `infra/`, `docs/`, plus
  `contracts/coach_contracts/conventions.py` (commentaire) au titre de cette PR « contrat », signalée ici
- [x] J'ai ajouté une entrée dans `docs/journal/M1.md`
- [x] Les tests passent en local (`pytest contracts`) et `ruff check .` ne signale rien
- [ ] Aucune nouvelle alerte SonarQube Cloud sur la PR (ou alerte acceptée avec un commentaire, décision 0009)
- [x] Contrat modifié ? Oui, C1 et C4 : texte seulement, format inchangé, donc version 1.0 gardée (ligne
  d'historique) ; exemples et tests sans changement ; consommateurs prévenus (cette PR)
- [x] Décision structurante ? Non, nouvelle fiche inutile : 0011 et 0012 acceptées, la limite de taille reste celle de C1
