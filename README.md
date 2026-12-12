# Tuteur Pédagogique Intelligent

Assistant éducatif fondé sur le NLP, le Machine Learning et le Deep Learning. C'est un projet de fin d'études (PFE) de l'EMSI, option IA et Data Science.

Le tuteur explique les cours de **Python, Machine Learning, Deep Learning, NLP et IA** à partir de documents pédagogiques (RAG, avec citation des sources). Il génère des exercices, corrige les réponses, suit la progression et recommande les notions à retravailler.

| Couche | Technologies |
|---|---|
| Frontend | React 19, TypeScript, Tailwind CSS, React Router, Axios, Recharts |
| Backend | Python 3.12, FastAPI, Pydantic, SQLAlchemy, Alembic, JWT et Argon2 |
| Données | PostgreSQL 16 (données métier), Qdrant 1.20 (recherche vectorielle) |
| IA | LLM et embeddings via l'API NVIDIA NIM ; RAG maison ; scikit-learn (intentions, maîtrise) ; expériences PyTorch, sentence-transformers et CamemBERT |
| Déploiement | Docker Compose (4 services) et nginx |

## Démarrage rapide avec Docker (application complète)

**Prérequis** : Docker Desktop et une clé gratuite NVIDIA NIM ([build.nvidia.com](https://build.nvidia.com)).

**1. Configuration.** Les secrets vont dans `backend\.env`, ignoré par Git :
```powershell
cd intelligent-tutor
copy backend\.env.example backend\.env
```
Dans `backend\.env`, remplir `NVIDIA_API_KEY` et `JWT_SECRET_KEY`. Pour générer la clé JWT :
```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

**2. Lancement** (le premier lancement prend quelques minutes) :
```powershell
docker compose --profile app up -d --build
```
Le conteneur backend applique les migrations, insère les données de référence (matières, chapitres, notions), puis indexe les cours dans Qdrant. Cette indexation est incrémentale.

**3. Ouvrir** http://localhost:8080 et créer un compte étudiant.

Pour un compte administrateur :
```powershell
docker compose exec backend python -m scripts.create_user --email admin@exemple.ma --name "Admin" --role admin
```

**Arrêt** : `docker compose --profile app down`. Les données sont conservées. Pour **tout effacer**, utiliser `down -v`.

## Développement (rechargement automatique)

```powershell
cd intelligent-tutor
docker compose up -d                                   # PostgreSQL et Qdrant seulement
cd backend
py -3.12 -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt                    # requirements-dl.txt pour les expériences Deep Learning
alembic upgrade head
python -m scripts.seed
python -m scripts.index_documents
$env:WATCHFILES_FORCE_POLLING="true"; uvicorn app.main:app --reload   # API : http://localhost:8000/docs
```
Dans un second terminal :
```powershell
cd intelligent-tutor\frontend
npm install
npm run dev                                            # http://localhost:5173
```

## Tests

| Suite | Commande |
|---|---|
| Backend (unitaires, base de données, RAG, API), sur une base de test séparée | `cd intelligent-tutor` puis `backend\.venv\Scripts\python -m pytest` |
| Intégration (vraies API NVIDIA) | `... -m pytest -m integration` |
| Frontend (composants) | `cd intelligent-tutor\frontend` puis `npm test` |
| Bout en bout (navigateur Edge) | `cd intelligent-tutor\frontend` puis `npm run e2e` |

## Arborescence

```
intelligent-tutor/
├── backend/        API FastAPI : app/ (api, core, models, schemas, services, ai/{rag,llm,nlp,ml,exercises,evaluation}),
│                   alembic/, scripts/ (seed, indexation, expériences ML/DL), Dockerfile
├── frontend/       Application React : src/, e2e/ (Playwright), Dockerfile, nginx.conf
├── data/           Cours en Markdown (5 matières, 25 chapitres)
├── datasets/       Jeux de test annotés (intentions, recherche, RAG, correction)
├── ml_models/      Modèles entraînés (.joblib, non versionnés) et résultats des expériences
├── tests/          Tests pytest
└── docker-compose.yml
docs/               Documentation de chaque phase (conception → déploiement) et suivi d'avancement
```

## Documentation

Le suivi du projet est dans [docs/avancement.md](docs/avancement.md). Chaque phase a son document dans `docs/`, de la conception (phase 1) au déploiement (phase 18).

## Honnêteté scientifique

- Le LLM et les modèles d'embeddings sont **pré-entraînés et utilisés via une API**. Ils n'ont pas été entraînés dans ce projet.
- Les modèles **entraînés dans ce projet** sont :
  - les classifieurs scikit-learn (intentions, maîtrise sur le jeu public ASSISTments) ;
  - le fine-tuning expérimental de CamemBERT.
- Les cours ont été rédigés avec l'aide d'une IA et sont relus progressivement (champ `reviewed`).
- Les jeux de test sont décrits avec leurs limites dans les documents des phases 14 à 16.
