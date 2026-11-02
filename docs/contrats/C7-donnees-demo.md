# C7 — Données de démonstration

| | |
|---|---|
| Propriétaire | M5 |
| Consommateurs | M4, M1 |
| Source de vérité | `contracts/coach_contracts/seed.py`, `contracts/examples/seed.json` |
| Exemples | `seed.json` |
| Version | 1.0 (version de travail, à figer à J2) |

## Règles

- Comptes de démo : 1 admin, 1 kiné, 2 patients rattachés au kiné, 1 programme par patient.
- Mots de passe de démonstration uniquement ; jamais de vrais comptes.
- Chargé par le backend en mode démo, lu par le frontend Next.js en mode mock (`NEXT_PUBLIC_MOCK=1`).

## Historique

| Version | Date | Changement | PR |
|---|---|---|---|
| 1.0 | J2 | Version initiale | — |
