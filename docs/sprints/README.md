# Sprints

| Sprint | Jours | Objectif | Jalon |
|---|---|---|---|
| [Sprint 0](sprint-0.md) | J1–J2 | Écrire et figer les contrats (travail collectif) | Contrats figés + stubs |
| [Sprint 1](sprint-1.md) | J3–J10 | Composants autonomes, sur stubs et données publiques | Démo interne 1 |
| [Sprint 2](sprint-2.md) | J11–J18 | Fonctionnalités complètes, chacun de son côté | Tout fonctionne sur stubs, 1er déploiement |
| [Sprint 3](sprint-3.md) | J19–J24 | Intégration : remplacer les stubs par les vrais composants | Application intégrée |
| Sprint 4 | J25–J30 | Évaluation, rapport, démonstration | Soutenance |

Les fichiers `sprint-0.md` à `sprint-3.md` donnent les tâches de chaque membre, numérotées (M1.1, M4.6…),
avec leurs dépendances. M1 crée un fichier `sprint-N.md` au début de chaque sprint suivant ; la revue de fin
de sprint y est notée.

[plan-tp-integrateur.md](plan-tp-integrateur.md) compare le projet au TP intégrateur MLOps (CI/CD, performance,
surveillance) et propose les tâches M1.31 à M1.39, M4.24 et M5.20, à reprendre dans `sprint-4.md` (M1.22).
La procédure des expériences de la partie 11 (M1.39) est dans
[experiences-tp-partie-11.md](experiences-tp-partie-11.md).

## Améliorations futures

Tâches reportées hors des sprints : elles restent ouvertes et reviennent dans un sprint quand leur blocage est levé.

| # | Tâche | Pourquoi reportée | Pour la reprendre |
|---|---|---|---|
| M1.30 | Rendre l'analyse SonarQube et l'approbation des propriétaires (`CODEOWNERS`) obligatoires avant fusion (protection de `main`) | GitHub n'applique ni les règles de protection (rulesets) ni `CODEOWNERS` sur un dépôt privé d'un compte gratuit ; la #88 (PR « contrat ») a ainsi été fusionnée sans approbation | GitHub Pro (gratuit pour les étudiants avec le Student Developer Pack) sur le compte propriétaire du dépôt, ou dépôt public ; décision 0009 |
