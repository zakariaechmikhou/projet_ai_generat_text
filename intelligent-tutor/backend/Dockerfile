# Image du backend FastAPI (phase 18).
# Contexte de construction : le dossier intelligent-tutor/ (voir docker-compose.yml), car le backend
# lit aussi data/ (cours) et ml_models/ (modèles entraînés), au même niveau que backend/.
#
# Les SECRETS (.env) ne sont jamais copiés dans l'image : ils sont fournis au démarrage par
# docker compose (env_file). Voir .dockerignore.

FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /srv/backend

# 1) Dépendances d'exécution seulement (pas de PyTorch : ~2 Go inutiles en production).
#    Copiées avant le code : cette couche reste en cache tant que requirements.txt ne change pas.
COPY backend/requirements.txt .
RUN pip install -r requirements.txt

# 2) Code, cours et modèles entraînés (l'arborescence intelligent-tutor/ est conservée :
#    le code retrouve data/ et ml_models/ par chemins relatifs, parents[4]).
COPY backend/ /srv/backend/
COPY data/ /srv/data/
COPY ml_models/ /srv/ml_models/

# Fins de ligne Windows (CRLF) éventuelles → le script ne s'exécuterait pas sous Linux.
RUN sed -i 's/\r$//' docker-entrypoint.sh && chmod +x docker-entrypoint.sh \
    && useradd --create-home --uid 10001 tutor && chown -R tutor /srv

# Utilisateur sans privilèges : une faille dans l'application ne donne pas les droits root.
USER tutor

EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=5s --start-period=40s --retries=5 \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://localhost:8000/api/health', timeout=4).status == 200 else 1)"

ENTRYPOINT ["./docker-entrypoint.sh"]
