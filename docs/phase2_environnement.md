# PHASE 2 — Initialisation du projet et de l'environnement

**Objectif** : avoir un environnement de développement complet et vérifié. PostgreSQL et Qdrant tournent dans Docker, le backend FastAPI y est connecté, le frontend React appelle le backend, et le LLM Hugging Face répond.

## 1. Arborescence créée

```
projet/                          ← dépôt Git (inclut docs/ et CLAUDE.md)
├── .gitignore                   ← ignore .env, .venv, node_modules, modèles…
├── CLAUDE.md · Etapes_projet_complet.md · docs/
└── intelligent-tutor/
    ├── docker-compose.yml       ← PostgreSQL 16 + Qdrant
    ├── pytest.ini               ← les tests trouvent le package "app" dans backend/
    ├── backend/
    │   ├── .venv/               ← environnement Python 3.12 (non versionné)
    │   ├── .env.example         ← modèle de configuration (versionné)
    │   ├── .env                 ← TA configuration + token HF (NON versionné)
    │   ├── requirements.txt
    │   ├── app/
    │   │   ├── main.py          ← application FastAPI + CORS
    │   │   ├── core/config.py   ← lecture du .env (pydantic-settings)
    │   │   └── api/health.py    ← GET /api/health
    │   └── scripts/test_llm.py    ← test du LLM (API NVIDIA ; remplace test_hf_llm.py le 2026-12-11)
    ├── frontend/                ← Vite + React + TypeScript + Tailwind v4
    │   └── src/ App.tsx · index.css (charte) · services/api.ts (Axios)
    ├── data/                    ← documents de cours (phase 4)
    └── tests/test_api/test_health.py
```

Les autres dossiers (`models/`, `ai/`…) seront créés au moment où on en aura besoin.

## 2. Bibliothèques installées

| Bibliothèque | Rôle |
|--------------|------|
| `fastapi`, `uvicorn` | Framework de l'API et serveur qui l'exécute |
| `pydantic`, `pydantic-settings` | Validation des données ; lecture de la configuration depuis `.env` |
| `sqlalchemy`, `psycopg` | ORM et pilote PostgreSQL |
| `qdrant-client` | Client de la base vectorielle |
| `httpx` | Client HTTP : appels à l'API NVIDIA (LLM et embeddings) et tests. (`huggingface_hub` a été retiré le 2026-12-11, voir phase 1 § 8.3) |
| `pytest`, `httpx` | Tests automatisés |
| `axios`, `react-router-dom`, `recharts` | Appels HTTP, navigation et graphiques côté frontend |
| `tailwindcss`, `@tailwindcss/vite` | Styles (Tailwind v4 : la configuration se fait dans `index.css`) |

## 3. Commandes (PowerShell, à refaire ou pour comprendre)

### 3.1 Infrastructure Docker
```powershell
cd "D:\s5\AI GENERATIF TEXTUELE\projet\intelligent-tutor"
docker compose up -d          # démarre PostgreSQL et Qdrant
docker compose ps             # tutor-postgres doit être "healthy"
```
Interface web de Qdrant : <http://localhost:6333/dashboard>

### 3.2 Backend (une seule fois)
```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
copy .env.example .env        # déjà fait, ne pas refaire, sinon ton token est écrasé
```
> Si `Activate.ps1` est refusé (exécution de scripts désactivée), lance une fois :
> `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

### 3.3 Frontend (une seule fois)
```powershell
cd ..\frontend
npm install
```

### 3.4 Lancement quotidien (3 terminaux)
```powershell
# Terminal 1 — infrastructure
cd "D:\s5\AI GENERATIF TEXTUELE\projet\intelligent-tutor"; docker compose up -d

# Terminal 2 — backend
cd "D:\s5\AI GENERATIF TEXTUELE\projet\intelligent-tutor\backend"
.\.venv\Scripts\Activate.ps1
# Scrutation des fichiers : la détection native des modifications est peu fiable sur cette machine
$env:WATCHFILES_FORCE_POLLING="true"
uvicorn app.main:app --reload

# Terminal 3 — frontend
cd "D:\s5\AI GENERATIF TEXTUELE\projet\intelligent-tutor\frontend"
npm run dev
```

## 4. Clé API NVIDIA (LLM et embeddings)

> Mis à jour le 2026-12-11 : le LLM passe par l'API NVIDIA (le crédit Hugging Face était épuisé, voir phase 1 § 8.3).

1. Ouvre `intelligent-tutor/backend/.env`.
2. Colle ta clé après `NVIDIA_API_KEY=` (elle commence par `nvapi-`), sans guillemets ni espaces.
3. Enregistre. Le fichier est ignoré par Git.
4. Teste :
```powershell
cd "D:\s5\AI GENERATIF TEXTUELE\projet\intelligent-tutor\backend"
.\.venv\Scripts\Activate.ps1
python -m scripts.test_llm
```

## 5. Tests et résultats attendus

| Test | Commande / URL | Résultat attendu | Statut |
|------|----------------|------------------|--------|
| Docker | `docker compose ps` | 2 conteneurs `Up`, postgres `healthy` | ✅ vérifié |
| Qdrant | <http://localhost:6333> | JSON avec `"version":"1.20.0"` | ✅ vérifié |
| API | <http://localhost:8000/api/health> | `{"status":"ok", ... "postgres":"ok","qdrant":"ok"}` | ✅ vérifié |
| Swagger | <http://localhost:8000/docs> | Documentation interactive | ✅ |
| Test automatisé | `pytest` (depuis `intelligent-tutor/`, venv activé) | `1 passed` | ✅ vérifié |
| Frontend | <http://localhost:5173> | Carte bleu marine, 3 lignes « ✓ connecté » | ✅ vérifié (build + CORS) |
| LLM | `python -m scripts.test_llm` | Une phrase en français + « OK » | ✅ vérifié le 2026-12-11 (0,8 s) |

## 6. Erreurs possibles et solutions

| Erreur | Cause | Solution |
|--------|-------|----------|
| `port is already allocated` (5432) | Un PostgreSQL installé sous Windows occupe déjà le port | Arrêter le service Windows PostgreSQL, ou changer le port dans le compose (`"5433:5432"`) et dans `DATABASE_URL` |
| `/health` → `postgres: error` | Docker n'est pas lancé | Démarrer Docker Desktop, puis `docker compose up -d` |
| Frontend : « Impossible de joindre l'API » | Backend non lancé, ou erreur CORS | Lancer uvicorn ; vérifier `CORS_ORIGINS` dans `.env` |
| `test_llm` → HTTP 401 | Clé NVIDIA invalide | Régénérer la clé sur build.nvidia.com |
| `test_llm` → réponse vide | Mode raisonnement du modèle actif | Vérifier `enable_thinking: false` (déjà dans le script) |
| `test_llm` → HTTP 404 / 410 | Modèle retiré du catalogue NVIDIA | Changer `LLM_MODEL` dans `.env` (voir `.env.example`) |

## 7. Critères de validation avant la phase 3

- [x] PostgreSQL et Qdrant tournent dans Docker
- [x] `/api/health` renvoie `ok` pour les deux bases
- [x] Le test pytest passe
- [x] Le frontend s'affiche et est autorisé par le CORS
- [x] La clé NVIDIA est dans `.env` et `test_llm` répond
- [ ] Tu sais relancer l'environnement seul avec les commandes du § 3.4
