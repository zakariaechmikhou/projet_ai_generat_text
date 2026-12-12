#!/bin/sh
# Démarrage du conteneur backend (phase 18) :
# 1. migrations de la base (idempotent) ; 2. données de référence (idempotent) ;
# 3. indexation INCRÉMENTALE des cours dans Qdrant (rien n'est recalculé si les cours n'ont pas changé ;
#    un échec, par exemple sans clé NVIDIA, n'empêche pas l'API de démarrer) ; 4. serveur API.
set -e

echo "[1/4] Migrations de la base de données"
alembic upgrade head

echo "[2/4] Données de référence (rôles, matières, chapitres, notions)"
python -m scripts.seed

if [ "${INDEX_ON_START:-true}" = "true" ]; then
    echo "[3/4] Indexation incrémentale des cours"
    python -m scripts.index_documents || echo "AVERTISSEMENT : indexation impossible (clé NVIDIA ? réseau ?) — le chat répondra « hors cours » tant que l'index est vide."
else
    echo "[3/4] Indexation désactivée (INDEX_ON_START=false)"
fi

echo "[4/4] Démarrage de l'API"
# Un seul processus : le compteur anti-force brute est en mémoire (phase 17).
# --proxy-headers : l'adresse IP du client est lue dans X-Forwarded-For envoyé par nginx
# (seul nginx peut joindre le backend : son port n'est pas publié sur la machine hôte).
exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --proxy-headers --forwarded-allow-ips="*"
