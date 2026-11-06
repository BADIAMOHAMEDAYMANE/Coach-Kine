# Guide et documentation : Comptes et données de démonstration (Tâche M5.2 / Contrat C7)

Ce document explique de manière simple et détaillée le rôle, la structure et la validation du fichier de données de démonstration (`seed.json`) pour l'application **Coach Kiné**.

---

## 1. À quoi sert cette tâche ?

Dans le cadre du projet, l'application doit pouvoir fonctionner immédiatement en **mode démonstration** et en **mode mock**, sans avoir besoin d'une base de données de production ni d'inscriptions préalables.

Le fichier `seed.json` contient les « données de base » (le *seed*) qui permettent de :
1. **Lancer le Frontend en autonomie** : Tester l'interface Next.js avec des faux utilisateurs sans démarrer le backend (`NEXT_PUBLIC_MOCK=1`).
2. **Initialiser le Backend** : Charger des comptes de test au premier démarrage du serveur FastAPI.

---

## 2. Les comptes créés

Le contrat **C7** impose exactement **4 comptes**, avec des mots de passe de test (au moins 8 caractères) :

| Rôle | Nom affiché | Email | Mot de passe | Description |
|---|---|---|---|---|
| **Admin** | Admin Démo | `admin@demo.local` | `demo-admin-2026` | Accède aux statistiques globales d'utilisation (sans voir les vidéos privées). |
| **Kiné** | Kiné Démo | `kine@demo.local` | `demo-kine-2026` | Suit ses patients, consulte leurs résultats d'exercices et définit leurs programmes. |
| **Patient 1** | Patient Un | `patient1@demo.local` | `demo-patient-2026` | Patient assigné au Kiné Démo, programme de **squat**. |
| **Patient 2** | Patient Deux | `patient2@demo.local` | `demo-patient-2026` | Patient assigné au Kiné Démo, programme d'**abduction de bras**. |

> **Règle de sécurité :** Ces comptes sont strictement fictifs. Aucun compte réel ni mot de passe personnel ne doit figurer dans ce fichier.

---

## 3. Les liens et les programmes de rééducation

### 3.1. Les liens Kiné — Patients
Chaque patient doit être rattaché à un kinésithérapeute. Dans `seed.json`, les deux patients sont rattachés au kiné (`kine@demo.local`) via leurs identifiants uniques (UUID).

### 3.2. Les programmes assignés
Chaque patient dispose d'un programme d'entraînement adapté :
- **Patient 1 (`squat`)** :
  - **Séries** : 3 séries de 10 répétitions
  - **Fréquence** : 3 fois par semaine
  - **Consigne** : *« Dos droit, talons au sol. »*
- **Patient 2 (`arm_abduction`)** :
  - **Séries** : 3 séries de 12 répétitions
  - **Fréquence** : 4 fois par semaine
  - **Consigne** : *« Bras tendu, épaule basse. »*

---

## 4. Les règles de validation automatique

Pour éviter toute erreur humaine ou incohérence, le fichier est validé par du code Python strict ([`contracts/coach_contracts/seed.py`](../../contracts/coach_contracts/seed.py)) et des schémas Pydantic :

1. **Format des emails** : Doit respecter une adresse email standard (`nom@domaine.ext`).
2. **Mots de passe** : Minimum 8 caractères.
3. **Unicité** : Aucun doublon d'identifiant (UUID) ni d'adresse email.
4. **Cohérence des rôles** :
   - Un lien kiné–patient ne peut relier qu'un utilisateur avec le rôle `patient` à un utilisateur avec le rôle `kine`.
   - Un programme de rééducation ne peut être attribué qu'à un compte avec le rôle `patient`.
5. **Validité des exercices** : L'exercice doit faire partie des exercices officiels supportés (`squat` ou `arm_abduction`).

---

## 5. Où se trouvent les fichiers et comment ils se synchronisent ?

Il existe deux copies de ce fichier dans le projet :

```
coach-kine/
├── contracts/examples/seed.json      <-- LA SOURCE DE VÉRITÉ OFFICIELLE
└── frontend/src/mocks/seed.json      <-- LA COPIE UTILISÉE PAR LE FRONTEND
```

### Comment fonctionne la synchronisation ?
Le dossier `frontend/src/mocks/` est ignoré par Git (listé dans `.gitignore`). Il est **automatiquement recopié** depuis `contracts/examples/` à chaque fois qu'on lance :
```bash
npm run dev
npm run build
npm run typecheck
```
ou manuellement avec :
```bash
node frontend/scripts/sync-contracts.mjs
```

---

## 6. Comment vérifier et tester soi-même ?

### Étape 1 : Vérifier la validité des données (Python)
Depuis la racine du projet :
```bash
py -3.12 -m pytest contracts/tests
```
*Résultat attendu : `18 passed` sans aucune erreur.*

### Étape 2 : Synchroniser vers le frontend (Node.js)
```bash
node frontend/scripts/sync-contracts.mjs
```
*Résultat attendu : `mocks synchronisés : 7 fichiers`.*

### Étape 3 : Vérifier le frontend
```bash
cd frontend
npm run typecheck
```
*Résultat attendu : aucune erreur de typage TypeScript.*

---

## 7. Résumé du contrat C7

Le document de contrat [docs/contrats/C7-donnees-demo.md](../../docs/contrats/C7-donnees-demo.md) reste inchangé car les règles fondamentales (1 admin, 1 kiné, 2 patients rattachés, 1 programme par patient) sont parfaitement respectées.
