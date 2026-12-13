# Guide des contrats d'interface

Un **contrat** est un format partagé entre deux blocs ou plus. Il est écrit au Sprint 0, figé à J2,
et chacun travaille ensuite seul en s'appuyant dessus. Chaque contrat existe sous trois formes :

1. **Cette page** : les règles, lisibles par tous (et par les assistants IA) ;
2. **Le code** : les modèles Pydantic de `contracts/coach_contracts/`, source de vérité ;
3. **Les exemples** de `contracts/examples/`, qui servent aussi de versions factices (stubs).

| # | Contrat | Propriétaire | Consommateurs |
|---|---|---|---|
| [C1](C1-conventions.md) | Conventions générales | M1 | tous |
| [C2](C2-api.md) | API REST | M4 (avec M5) | M5, M1 |
| [C3](C3-base-de-donnees.md) | Base de données | M4 | M1 |
| [C4](C4-analyse-ia.md) | Entrée et sortie de l'IA | M3 (avec M2) | M2, M4, M5 |
| [C5](C5-codes-erreur.md) | Codes d'erreur et messages | M2 (squat), M3 (bras) | M4 |
| [C6](C6-webhook-n8n.md) | Webhook n8n (**en réserve**, non figé) | M1 (avec M4) | M4 |
| [C7](C7-donnees-demo.md) | Données de démonstration | M5 | M4, M1 |
| [C8](C8-boite-a-outils-ia.md) | Boîte à outils IA | M2 + M3 | M2, M3 |

## Règles de modification

- Version **1.0** figée à J2. Toute modification passe par une pull request marquée « contrat ».
- La PR doit être **approuvée par tous les consommateurs** (listés dans `.github/CODEOWNERS`). Sur ce dépôt privé
  d'un compte GitHub gratuit, GitHub ne l'impose pas : l'auteur ajoute lui-même les consommateurs comme relecteurs
  et attend leur accord avant de fusionner (règle d'équipe ; voir M1.30 dans `docs/sprints/README.md`).
- **Ajouter un champ optionnel** : autorisé (version 1.1). **Supprimer ou renommer** : interdit après J10.
- La PR met à jour, en même temps : le modèle Pydantic, l'exemple, les tests et la page du contrat (historique).
- Les tests de `contracts/tests/` tournent dans la CI : un format qui dévie fait échouer la PR.
