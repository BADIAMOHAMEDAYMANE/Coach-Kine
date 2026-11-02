# C5 — Codes d'erreur et messages

| | |
|---|---|
| Propriétaire | M2 (squat), M3 (bras) |
| Consommateurs | M4 |
| Source de vérité | `contracts/coach_contracts/catalog.py`, `data/catalogs/<exercice>.csv` |
| Exemples | `data/catalogs/squat.csv`, `data/catalogs/arm_abduction.csv` |
| Version | 1.0 (version de travail, à figer à J2) |

## Règles

- Un CSV par exercice : `code;exercise;message_fr;advice_fr;validated_by_kine`.
- L'IA ne renvoie que des codes ; le backend les traduit en messages (`Feedback`) avec ce catalogue.
- Squat : SHALLOW_SQUAT, KNEES_INSIDE, KNEES_FORWARD, LIFTED_HEELS, TORSO_TO_SIDE.
- Bras : LOW_ABDUCTION, ARM_FORWARD, BENT_ARM, ELEVATED_SHOULDER, HEAD_TO_SIDE.
- Ajouter un code est autorisé ; renommer ou supprimer un code est interdit après J10.
- `validated_by_kine` passe à `true` quand un kinésithérapeute a relu le message.

## Historique

| Version | Date | Changement | PR |
|---|---|---|---|
| 1.0 | J2 | Version initiale | — |
