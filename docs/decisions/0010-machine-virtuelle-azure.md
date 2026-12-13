# 0010 — API, base et vidéos sur une machine virtuelle Azure

**Statut :** Acceptée · **Date :** 2026-11-16 · **Auteur :** M1 · **Blocs concernés :** tous
**Remplace en partie :** [0006](0006-plan-de-deploiement.md) (Space Hugging Face et Supabase). Vercel, DagsHub et
GitHub Actions restent inchangés.

## Contexte

La décision 0006 plaçait l'API dans un Space Hugging Face et la base et les vidéos chez Supabase, faute de serveur.
Ce plan avait des limites : Space en veille après 48 h et Supabase après une semaine, ports sortants du Space
limités (80, 443, 8080), données de santé réparties chez plusieurs fournisseurs, vidéos limitées à 50 Mo par
Supabase Free. M1 dispose maintenant d'un abonnement **Azure for Students** (compte EMSI) : une seule machine
virtuelle peut porter l'API, l'IA, la base et les vidéos, sur un disque persistant.

## Décision

| Élément | Plateforme | Changement |
|---|---|---|
| Next.js | Vercel | inchangé |
| FastAPI + IA | **VM Azure**, Docker Compose, Caddy en HTTPS | remplace le Space |
| PostgreSQL 16 | Conteneur sur la VM, jamais exposé | remplace Supabase |
| Vidéos | Volume `videos` sur le disque de la VM (`STORAGE_BACKEND=local`) | remplace Supabase Storage |
| MLflow | DagsHub | inchangé |
| Déploiement continu | GitHub Actions, mise à jour de la VM par SSH (Sprint 2) | précisé |

VM `coach-kine-vm` : France Central, `Standard_D2as_v7` (2 vCPU, 8 Go) en **Spot**, Ubuntu Server 24.04 LTS,
SSD Standard 30 Go, IP statique, nom DNS `coach-kine.francecentral.cloudapp.azure.com`, ports 22, 80 et 443,
arrêt automatique à 23:00 UTC, Docker installé par cloud-init. Fichiers : `infra/backend.Dockerfile`,
`infra/docker-compose.prod.yml`, `infra/Caddyfile` ; détail dans [infra/README.md](../../infra/README.md).

## Contraintes de l'abonnement Azure for Students (constatées le 2026-11-16)

- Quota des VM standard à **0 vCPU par famille** en France Central (ex. Dasv7), pour 6 vCPU au total dans la
  région. La demande d'augmentation automatique (Dasv7 : 0 → 2) a été refusée : il faut un ticket de support.
- Tailles B (B2s, B2ms, Bsv2, Basv2) « non disponibles pour l'abonnement » en France Central ; `D2s_v3` non
  disponible en East US ni en Norway East.
- Quota **Spot** séparé (3 vCPU en France Central) : c'est ce qui a permis de créer la VM. Prix affiché :
  0,0198 $/h en Spot contre 0,1070 $/h en standard.
- Régions proposées limitées ; en Europe : France Central, North Europe, West Europe, Norway East,
  Switzerland North, UK South.

## Résultat du test de faisabilité (M1.8, 2026-11-16)

| Vérification | Résultat |
|---|---|
| Image du backend (Python 3.11, backend + contrats) | construite en 30 s |
| Démarrage | 3 services ; PostgreSQL et backend « healthy » en 17 s environ |
| HTTPS | certificat Let's Encrypt obtenu par Caddy ; `GET /health` → `{"status":"ok","schema_version":"1.0"}` |
| Envoi d'une vidéo valide de 45 Mo (55 s) depuis le poste de M1 | HTTP 201 en 3,6 s, statut `pending`, durée lue : 55,0 s ; 45 Mo dans le volume |
| Envoi d'un fichier de 60 Mo | HTTP 413 `VIDEO_TOO_LARGE` (format ApiError du backend ; Caddy limite à 100 Mo) |
| Mémoire au repos | backend 67 Mo, PostgreSQL 28 Mo, Caddy 14 Mo (≈ 110 Mo sur 7,7 Go) |
| Mémoire après l'envoi | backend 70 Mo, PostgreSQL 29 Mo, Caddy 15 Mo |
| Disque | 13,7 % de 28 Go utilisés |

**Conclusion :** déploiement faisable. Il reste une large marge de mémoire pour MediaPipe, à mesurer au Sprint 3
avec `AI_MODE=local`.

## Conséquences

- **VM Spot :** Azure peut l'arrêter sans prévenir quand il a besoin de la capacité (elle est alors désallouée,
  le disque est conservé). Avec l'arrêt automatique du soir, la démarrer depuis le portail avant chaque usage.
  `docker compose up` en local reste le plan B des démonstrations.
- **Quota :** M1 ouvre un ticket (Dasv7, 2 vCPU, France Central). S'il est accepté, la VM est recréée en standard
  avant J18 (sauvegarde de la base et des vidéos d'abord).
  *Mise à jour du 2026-11-28 (M1.13) :* nouvelle demande Dasv7 (0 → 2) refusée automatiquement ; le support
  renvoie vers la page des quotas sans permettre de ticket : Azure for Students n'a pas droit aux augmentations de
  quota. En France Central, presque toutes les familles standard sont à 0 vCPU ; deux familles de 2020 affichent
  4 vCPU, mais signalées « résoudre des problèmes » (non vérifiées). **La VM reste en Spot**, avec les parades
  ci-dessus (démarrage avant chaque usage, plan B local).
- **Secrets :** uniquement dans `/opt/coach-kine/.env` sur la VM (droits 600) et dans les secrets GitHub ;
  `.env.example` n'en contient aucun (`JWT_SECRET` vide, avec la commande pour le générer).
- **M4 :** `STORAGE_BACKEND=local`, `STORAGE_DIR=/storage`, `DATABASE_URL` vers le service `postgres`. L'image
  installe les dépendances de `infra/backend-requirements.lock` (versions et empreintes verrouillées, paquets
  binaires uniquement, exigence SonarQube) : prévenir M1 à chaque changement de `backend/requirements.txt` pour
  régénérer ce fichier. Les contrats sont lus par `PYTHONPATH` ; `ai/` sera ajouté avec `services/analysis.py`.
- **M5 :** adresse de l'API en ligne : `https://coach-kine.francecentral.cloudapp.azure.com` ; `ALLOWED_ORIGINS`
  sera réglé sur l'adresse Vercel au premier déploiement (J18).
- **M2, M3 :** temps d'analyse à mesurer sur la VM au Sprint 3 ; modèle MediaPipe à placer sur la VM (`AI_POSE_MODEL`).
- **Taille des vidéos :** la limite de 50 Mo ne vient plus de Supabase, mais le contrat C1 la garde tant qu'une
  PR « contrat » ne la change pas.
- **Copie du dépôt :** par `rsync` pour le test ; au Sprint 2, clé de déploiement GitHub en lecture seule et
  mise à jour par GitHub Actions.
  *Mise à jour du 2026-12-13 (M1.14) :* le port 22 n'acceptant que les adresses de M1 (M1.13), la mise à jour se
  fait par un exécuteur GitHub installé sur la VM, sans SSH ni clé de déploiement : décision
  [0013](0013-deploiement-par-executeur-github-sur-la-vm.md).
- Le Space Hugging Face n'est pas supprimé tant que la VM n'a pas fait ses preuves (plan de secours de 0006).

## Alternatives écartées

- **Garder le Space et Supabase (0006) :** veille des services, ports sortants limités, données réparties.
  Reste le plan de secours si le crédit Azure est épuisé.
- **VM ARM `B2ps_v2` (quota disponible, en West Europe) :** compatibilité de MediaPipe et de nos images en arm64
  non vérifiée.
- **VM x64 standard :** bloquée par le quota de l'abonnement (ticket en cours).
