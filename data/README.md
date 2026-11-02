# Données versionnées

Seuls les **petits fichiers texte** sont dans Git :

| Dossier | Contenu | Propriétaire |
|---|---|---|
| `catalogs/squat.csv` | Codes d'erreur et messages du squat (contrat C5) | M2 |
| `catalogs/arm_abduction.csv` | Codes d'erreur et messages du bras (contrat C5) | M3 |
| `ground_truth/` | Vérité terrain des vidéos de test (CSV : vidéo, répétitions, erreurs) | M2 (squat), M3 (bras) |

Les **vidéos** et les **jeux publics** restent hors du dépôt, dans `../datasets/`
(`datasets/rehab26`, `datasets/uiprmd`, `datasets/videos_test`). Ils sont exclus par `.gitignore`.
