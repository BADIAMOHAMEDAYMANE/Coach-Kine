# Coach de kinésithérapie à domicile

Application web d'assistance à la rééducation : le patient uploade la vidéo d'un exercice, une IA de
vision par ordinateur compte les répétitions et signale les mouvements incorrects, le kinésithérapeute
suit ses patients. Projet Capstone IA — 30 jours.

> **Nouveau sur le projet, ou vous utilisez un assistant IA ?** Commencez par
> [docs/CONTEXT.md](docs/CONTEXT.md), puis [AGENTS.md](AGENTS.md).

## Structure

```
coach-kine/
├── contracts/   formats partagés entre les blocs (C1–C8) : modèles Pydantic, exemples, tests
├── ai/          extraction de pose, modules d'exercices, analyse          (M2, M3)
├── backend/     API FastAPI + PostgreSQL                                  (M4)
├── frontend/    interface Next.js (TypeScript, Tailwind), 3 espaces        (M5)
├── data/        catalogues de messages, vérité terrain (petits CSV)       (M2, M3)
├── infra/       Dockerfiles, organisation du déploiement                  (M1)
├── n8n/         workflows d'automatisation (en réserve)                   (M1)
├── docs/        communication d'équipe : contexte, contrats, journaux, décisions, sprints
└── docker-compose.yml, .github/ (CI, CODEOWNERS)                          (M1)
```

Hors du dépôt, à côté de `coach-kine/` : `datasets/` (jeux publics, vidéos de test) et
`documentation/` (cahier des charges, présentations, exploration des données).

## Démarrer

**Guide complet (technologies, installation par rôle, vérifications) : [docs/INSTALLATION.md](docs/INSTALLATION.md).**
### Le projet en une commande (Docker Desktop suffit)

Première fois seulement : créer le `.env` (PowerShell : `copy` au lieu de `cp`), puis y remplir `JWT_SECRET`
avec la commande indiquée dans le fichier.

```bash
cp .env.example .env
```

Ensuite, à chaque fois :

```bash
docker compose up -d --build --wait     # rend la main quand la base et l'API sont prêtes
```

| Service | Adresse |
|---|---|
| API (documentation interactive) | http://localhost:8000/docs |
| MLflow | http://localhost:5000 |
| PostgreSQL | `localhost:5432` (identifiants dans `.env`) |

Comptes de démonstration (`DEMO_MODE=1`) : `contracts/examples/seed.json`. Arrêter : `docker compose down`
(les données restent dans les volumes). Sur Mac, libérer d'abord les ports 5000 et 5432 (docs/INSTALLATION.md, § 10).

### Développer un bloc

```bash
# Python 3.11 (MediaPipe n'est pas disponible pour Python 3.13+)
python -m venv .venv && source .venv/bin/activate     # Windows : .venv\Scripts\activate
pip install -e "./contracts[dev]"
pytest                                                 # tests de contrat

# Frontend (Node 22) : mode mock ; NEXT_PUBLIC_MOCK=0 dans .env.local pour utiliser l'API du Compose
cd frontend && npm install && cp .env.example .env.local && npm run dev   # http://localhost:3000
```

## Déploiement

Décision [0010](docs/decisions/0010-machine-virtuelle-azure.md) (remplace en partie la 0006) : **machine virtuelle
Azure** pour l'API, la base PostgreSQL et les vidéos (Docker Compose, Caddy en HTTPS), **Vercel** pour le frontend,
**DagsHub** pour MLflow, **GitHub Actions** pour la mise à jour de la VM. Éléments, responsables, secrets et
calendrier : [infra/README.md](infra/README.md). Premier déploiement à J18 ; `docker compose up` en local reste le
plan B des démonstrations. Le code ne change pas : seules les variables d'environnement changent.

## Règles d'équipe

1. Chacun ne modifie que ses dossiers (`.github/CODEOWNERS`).
2. Les formats partagés viennent de `contracts/` ; les modifier exige l'accord des consommateurs.
3. Une entrée dans `docs/journal/Mx.md` à chaque séance de travail (vérifié par la CI).
4. Une branche par fonctionnalité, une pull request relue avant fusion.
