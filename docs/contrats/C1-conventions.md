# C1 — Conventions générales

| | |
|---|---|
| Propriétaire | M1 |
| Consommateurs | tous |
| Source de vérité | `contracts/coach_contracts/conventions.py` |
| Exemples | — |
| Version | 1.0 (version de travail, à figer à J2) |

## Règles

- Identifiants : UUID v4. Dates : ISO 8601 en UTC (`2026-11-12T14:03:00Z`).
- Unités : degrés (angles), secondes (durées), mètres (distances 3D).
- Énumérations partagées : `Role` (patient, kine, admin), `Exercise` (squat, arm_abduction), `Status` (pending, processing, done, failed), `RepLabel` (correct, incorrect).
- Vidéos acceptées : MP4 / MOV, ≤ 60 s, ≤ 50 Mo (disque de 30 Go de la VM et envoi depuis un téléphone ; contrôlé par le frontend avant l'envoi et par l'API, `VIDEO_TOO_LARGE`) ; 30 images/s.
- Codes : anglais, MAJUSCULES_AVEC_SOULIGNÉS. Code en anglais, commentaires et docs en français. CSV : séparateur « ; », UTF-8.
- Chaque message JSON échangé porte `schema_version` ("1.0").
- **Configuration :** toute adresse et tout secret viennent de variables d'environnement (`.env.example`), jamais du code ; c'est ce qui permet de passer du local (Docker Compose) à la mise en ligne (VM Azure, Vercel, DagsHub : décision 0010) sans modifier le code.
- **TypeScript :** `python -m coach_contracts.export_schema` exporte tous les modèles dans `contracts/schemas/` ; le frontend en génère ses types (`npm run gen:types`). Un test vérifie que le schéma suit les modèles.

## Historique

| Version | Date | Changement | PR |
|---|---|---|---|
| 1.0 | J2 | Version initiale | — |
| 1.0 | 2026-12-13 | Taille des vidéos : 50 Mo gardés, la raison n'est plus Supabase mais le disque de la VM ; C4 aligné ; plateformes en ligne de la décision 0010. Format inchangé | M1.15 |
