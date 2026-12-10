"""Point d'entrée de l'API FastAPI.

Lancement (depuis le dossier backend, venv activé) :
    uvicorn app.main:app --reload
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.health import router as health_router
from app.core.config import get_settings

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="API du Tuteur Pédagogique Intelligent (PFE EMSI).",
)

# Autorise le frontend React (Vite, port 5173) à appeler l'API
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router, prefix="/api")
