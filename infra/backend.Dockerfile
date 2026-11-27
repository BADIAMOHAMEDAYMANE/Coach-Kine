# Image de l'API (propriétaire : M1 ; contenu : M4). Construite depuis la racine du dépôt :
#   docker build -f infra/backend.Dockerfile -t coach-kine-backend .
# Contenu : backend + contrats + stub de l'IA (AI_MODE=stub). Le bloc ai/ complet (MediaPipe, modèles,
# AI_MODE=local) sera ajouté par M4 (M4.13).
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Dépendances d'abord (cache Docker) : versions verrouillées avec empreintes, paquets binaires uniquement
# (aucun script d'installation exécuté). Fichier tiré de backend/requirements.txt : infra/backend-requirements.lock.
COPY infra/backend-requirements.lock /tmp/requirements.lock
RUN pip install --only-binary=:all: --require-hashes --no-deps -r /tmp/requirements.lock \
    && rm /tmp/requirements.lock

# Contrats lus par PYTHONPATH (sans installation) : app/seed.py trouve contracts/examples/seed.json à côté du paquet.
COPY contracts/ contracts/
# Stub de l'IA (AI_MODE=stub) : rend l'exemple officiel de contracts/examples/ ; sans lui, chaque analyse échoue
# (« No module named 'ai' »). services/analysis.py le trouve dans /app/ai. Le bloc ai/ complet : M4.13.
COPY ai/__init__.py ai/stub.py ai/
COPY backend/ backend/
ENV PYTHONPATH=/app/contracts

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
