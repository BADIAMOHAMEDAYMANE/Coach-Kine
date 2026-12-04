# syntax=docker/dockerfile:1
# Image de l'API (propriétaire : M1 ; contenu : M4). Construite depuis la racine du dépôt :
#   docker build -f infra/backend.Dockerfile -t coach-kine-backend .
# Contenu : backend + contrats + bloc IA (M4.13) : le stub (AI_MODE=stub) et la vraie IA (AI_MODE=local : MediaPipe,
# modèle de pose, modèles des exercices lus sur le serveur MLflow de MLFLOW_TRACKING_URI au premier usage).
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Bibliothèques système chargées par OpenCV et MediaPipe (X11, OpenGL, EGL, GLib), absentes de l'image slim : sans
# elles, « import cv2 » échoue et chaque analyse en AI_MODE=local aussi. Liste tirée de ldd sur leurs bibliothèques.
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
       libegl1 libgl1 libgles2 libglib2.0-0t64 libice6 libsm6 libx11-6 libxext6 \
    && rm -rf /var/lib/apt/lists/*

# Dépendances d'abord (cache Docker) : versions verrouillées avec empreintes, paquets binaires uniquement
# (aucun script d'installation exécuté). Fichier tiré de backend/requirements.txt et ai/requirements.txt :
# infra/backend-requirements.lock.
COPY infra/backend-requirements.lock /tmp/requirements.lock
RUN pip install --only-binary=:all: --require-hashes --no-deps -r /tmp/requirements.lock \
    && rm /tmp/requirements.lock

# Modèle MediaPipe Pose (variante full) lu par ai/core/pose.py : la version « latest » de docs/INSTALLATION.md, celle
# des réglages de M2 et M3, figée par son empreinte (si Google la remplace, la construction échoue au lieu de changer
# de modèle en silence). Le chemin est aussi imposé par les fichiers Compose (une ligne AI_POSE_MODEL= vide d'un .env
# l'emporterait sur ENV). Fichier posé dans /app : un dossier créé par ADD --chmod recevrait ce mode, sans droit d'accès.
ADD --checksum=sha256:4eaa5eb7a98365221087693fcc286334cf0858e2eb6e15b506aa4a7ecdcec4ad --chmod=644 \
    https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_full/float16/latest/pose_landmarker_full.task \
    /app/pose_landmarker_full.task
ENV AI_POSE_MODEL=/app/pose_landmarker_full.task

# Contrats lus par PYTHONPATH (sans installation) : app/seed.py trouve contracts/examples/seed.json à côté du paquet.
COPY contracts/ contracts/
# Catalogues des messages de correction (C5), lus au démarrage par app/services/catalog.py (sinon : messages génériques)
COPY data/catalogs/ data/catalogs/
# Bloc IA : ce qui sert à analyser une vidéo (ni tests, ni entraînement). services/analysis.py le trouve dans /app/ai ;
# /app dans PYTHONPATH permet aussi « python -m ai.core.analyze <vidéo> <exercice> » dans le conteneur (temps d'analyse).
COPY ai/__init__.py ai/stub.py ai/overlay.py ai/
COPY ai/core/ ai/core/
COPY ai/exercises/ ai/exercises/
COPY backend/ backend/
ENV PYTHONPATH=/app/contracts:/app

# Pas de root dans le conteneur ; /storage reçoit le volume « videos » (STORAGE_DIR)
RUN useradd --create-home --uid 10001 coach \
    && mkdir -p /storage \
    && chown coach:coach /storage
USER coach

WORKDIR /app/backend
EXPOSE 8000

# Derrière Caddy (même réseau Docker) : en-têtes X-Forwarded-* acceptés pour connaître le schéma https
CMD ["uvicorn", "app.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000", \
     "--proxy-headers", "--forwarded-allow-ips", "*"]
