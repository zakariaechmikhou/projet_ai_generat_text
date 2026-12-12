# PHASE 18 — Docker et déploiement

**Objectif** : lancer toute l'application (frontend, backend, PostgreSQL, Qdrant) avec **une seule commande**, de façon reproductible et sûre (cahier des charges § 13).

## 18.1 Architecture de déploiement

```
                 Navigateur
                     │  http://localhost:8080
                     ▼
        ┌──────────────────────────┐
        │ tutor-frontend (nginx)   │  fichiers React construits + en-têtes de sécurité (CSP)
        │  /        → index.html   │
        │  /assets/ → JS/CSS       │  cache long (noms avec empreinte)
        │  /api/    → backend:8000 │  relais + X-Forwarded-For (vraie IP du client)
        └────────────┬─────────────┘
                     │  réseau Docker interne (le port 8000 n'est PAS publié)
        ┌────────────▼─────────────┐        ┌──────────────────┐
        │ tutor-backend (FastAPI)  │───────▶│ API NVIDIA NIM   │ LLM + embeddings
        │ migrations → seed →      │        └──────────────────┘
        │ indexation → uvicorn     │
        └──────┬────────────┬──────┘
               ▼            ▼
     ┌──────────────┐ ┌──────────────┐
     │ PostgreSQL 16│ │ Qdrant 1.20  │   volumes Docker persistants
     └──────────────┘ └──────────────┘
```

Il n'y a pas de worker asynchrone : les traitements les plus longs (génération d'exercices, correction) durent de 5 à 30 s et restent acceptables dans la requête. nginx attend jusqu'à 180 s.

## 18.2 Fichiers créés

| Fichier | Rôle |
|---|---|
| [backend/Dockerfile](../intelligent-tutor/backend/Dockerfile) | Image Python 3.12-slim : dépendances d'exécution, puis code, cours et modèles ; utilisateur **non-root** ; healthcheck |
| [backend/docker-entrypoint.sh](../intelligent-tutor/backend/docker-entrypoint.sh) | Au démarrage : migrations, seed, indexation **incrémentale** (un échec ne bloque pas l'API), puis uvicorn `--proxy-headers` |
| [frontend/Dockerfile](../intelligent-tutor/frontend/Dockerfile) | Deux étapes : Node 22 construit `dist/` (`VITE_API_URL=/api`), puis nginx ne sert que les fichiers statiques |
| [frontend/nginx.conf](../intelligent-tutor/frontend/nginx.conf) | Application monopage, relais `/api`, CSP stricte, gzip, cache |
| [docker-compose.yml](../intelligent-tutor/docker-compose.yml) | 4 services ; backend et frontend dans le **profil `app`** |
| `.dockerignore` (×2), `.gitattributes` | Aucun secret ni fichier inutile dans les images ; scripts `.sh` en fins de ligne LF |
| `requirements.txt` / `-dev.txt` / `-dl.txt` | Exécution / tests et outils / expériences Deep Learning |
| [README.md](../README.md) | Installation et lancement (Docker et développement) |

## 18.3 Choix et justifications

| Choix | Raison |
|---|---|
| **Profil `app`** dans le même `docker-compose.yml` | `docker compose up -d` lance toujours seulement Postgres et Qdrant pour le développement (rechargement automatique sous Windows). `--profile app` ajoute l'application complète |
| **Même origine** (nginx relaie `/api`) | Pas de CORS ni d'URL en dur dans le JS ; le backend n'est pas exposé directement |
| **Secrets lus au démarrage** (`env_file`), jamais dans l'image | Une image peut être partagée sans fuite. Vérifié : seul `.env.example` est présent dans l'image |
| **Variables remplacées dans compose** (`DATABASE_URL`, `QDRANT_URL`, `APP_ENV=production`) | Le même `.env` sert au développement (`localhost`) et à Docker (noms des services) |
| **Sans PyTorch** dans l'image (`requirements.txt` d'exécution) | PyTorch ne sert qu'aux expériences de la phase 15 ; l'image backend fait 916 Mo au lieu d'environ 3 Go |
| **scikit-learn fixé à 1.10.0** | Les modèles `.joblib` (pickle) ne se rechargent de façon fiable qu'avec la version qui les a entraînés |
| **Utilisateur non-root** (uid 10001) | Une faille dans l'application ne donne pas les droits root dans le conteneur |
| **Un seul processus uvicorn** | Le compteur anti-force brute (phase 17) est en mémoire |
| **`--proxy-headers`** | La vraie IP du client arrive au backend : vérifié, `172.19.0.1` (la machine hôte) et non l'IP de nginx |
| **CSP stricte** (`script-src 'self'`) | Défense contre l'XSS décidée en phase 17.7 |

**Modèles `.joblib`** : ils ne sont pas versionnés (34 Mo) et sont copiés dans l'image s'ils existent. Sur un clone neuf, sans modèles, le tuteur fonctionne avec les **règles seules** pour les intentions et **sans probabilité ML** pour la maîtrise. Pour les recréer : `python -m scripts.ml.train_intent`, et `scripts.ml.download_assistments` + `train_mastery`.

## 18.4 Lancement

```powershell
cd intelligent-tutor
docker compose --profile app up -d --build     # 1er lancement : quelques minutes
# → http://localhost:8080
docker compose --profile app logs -f backend   # suivre le démarrage
docker compose --profile app down              # arrêt (données conservées)
```

## 18.5 Vérifications réalisées (2026-12-12)

| Vérification | Résultat |
|---|---|
| Construction des images | ✅ backend 916 Mo (209 Mo compressés), frontend 94 Mo (26 Mo compressés) |
| Aucun secret dans l'image | ✅ seul `.env.example` ; processus lancé par `tutor` (non-root) |
| Démarrage | ✅ migrations, seed (données déjà présentes), indexation : **25 cours inchangés, 0 appel à l'API, 0,2 s**, puis healthcheck `healthy` |
| `/api/health` via nginx | ✅ `{"status":"ok", postgres ok, qdrant ok}` |
| En-têtes de sécurité du frontend | ✅ CSP, X-Frame-Options… présents |
| `/docs` et `/openapi.json` en production | ✅ **404** |
| Navigateur réel (Edge) : connexion et 7 pages du menu, puis rechargement d'une route | ✅ aucune erreur JavaScript, **aucun blocage par la CSP** |
| Chat réel depuis le conteneur | ✅ « Qu'est-ce que le dropout ? » → mode `grounded`, source « Le dropout » |
| Vraie IP du client vue par le backend | ✅ |

Le compte créé pour ces vérifications a été supprimé. Son journal de consommation du LLM est conservé de façon anonyme, comme prévu par la clé étrangère `SET NULL`.

## 18.6 Limites et perspectives

- **HTTP sans TLS** : c'est suffisant en local. Pour un vrai serveur, il faudrait HTTPS : un certificat Let's Encrypt devant nginx, ou un reverse proxy comme Caddy ou Traefik.
- **Base de données partagée** : la base Docker est celle du développement (même volume). C'est pratique pour la démonstration, mais un vrai serveur aurait sa propre base et des sauvegardes (`pg_dump`).
- **Un seul processus backend** : pour monter en charge, il faudrait plusieurs workers, donc Redis pour le compteur anti-force brute.
- **Aucune CI** : une perspective serait GitHub Actions (pytest, Vitest, lint, construction des images à chaque push).
