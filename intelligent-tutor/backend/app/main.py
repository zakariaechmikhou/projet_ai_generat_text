"""Point d'entrée de l'API FastAPI.

Lancement (depuis le dossier backend, venv activé) :
    uvicorn app.main:app --reload
Documentation interactive : http://localhost:8000/docs
"""

import logging

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.ai.exercises.generator import ExerciseGenerationError
from app.ai.llm.base import LLMError
from app.api.health import router as health_router
from app.api.routes import admin, auth, chat, exercises, progress, subjects
from app.core.config import get_settings
from app.services.chat_service import ConversationNotFoundError
from app.services.correction_service import CorrectionUnavailableError, SubmissionError
from app.services.exercise_service import ExerciseServiceError
from app.services.llm_usage import QuotaExceededError

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s : %(message)s")
logger = logging.getLogger("app")

settings = get_settings()

PRODUCTION = settings.app_env == "production"

app = FastAPI(
    # Documentation interactive (/docs) désactivée en production : elle décrit toute la surface d'attaque.
    docs_url=None if PRODUCTION else "/docs",
    redoc_url=None if PRODUCTION else "/redoc",
    openapi_url=None if PRODUCTION else "/openapi.json",
    title=settings.app_name,
    version="0.2.0",
    description="API du Tuteur Pédagogique Intelligent (PFE EMSI) : chat RAG, exercices, correction.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)



@app.middleware("http")
async def security_headers(request: Request, call_next):
    """En-têtes de sécurité (phase 17) sur toutes les réponses de l'API JSON."""
    response = await call_next(request)
    if request.url.path.startswith("/api"):
        response.headers["X-Content-Type-Options"] = "nosniff"        # pas d'interprétation du type de contenu
        response.headers["X-Frame-Options"] = "DENY"                  # pas d'affichage dans une iframe
        response.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Cache-Control"] = "no-store"                # données personnelles : jamais en cache
    return response


API = "/api"
app.include_router(health_router, prefix=API)
for module in (auth, subjects, chat, exercises, progress, admin):
    app.include_router(module.router, prefix=API)


# ---------- Traduction des erreurs métier en réponses HTTP claires ----------
# Ordre : les classes les plus spécifiques d'abord (QuotaExceededError hérite de LLMError).

def _error(status_code: int, detail: str) -> JSONResponse:
    return JSONResponse(status_code=status_code, content={"detail": detail})


@app.exception_handler(QuotaExceededError)
def quota_handler(_: Request, exc: QuotaExceededError) -> JSONResponse:
    return _error(status.HTTP_429_TOO_MANY_REQUESTS, str(exc))


@app.exception_handler(CorrectionUnavailableError)
def correction_unavailable_handler(_: Request, exc: CorrectionUnavailableError) -> JSONResponse:
    return _error(status.HTTP_503_SERVICE_UNAVAILABLE, str(exc))


@app.exception_handler(ExerciseGenerationError)
def generation_handler(_: Request, exc: ExerciseGenerationError) -> JSONResponse:
    logger.warning("Génération d'exercice impossible : %s", exc)
    return _error(status.HTTP_503_SERVICE_UNAVAILABLE,
                  "La génération de l'exercice a échoué. Réessaie dans quelques instants.")


@app.exception_handler(LLMError)
def llm_handler(_: Request, exc: LLMError) -> JSONResponse:
    logger.warning("Erreur LLM : %s", exc)
    return _error(status.HTTP_503_SERVICE_UNAVAILABLE,
                  "Le service d'IA est momentanément indisponible. Réessaie dans quelques instants.")


@app.exception_handler(ConversationNotFoundError)
def conversation_handler(_: Request, exc: ConversationNotFoundError) -> JSONResponse:
    return _error(status.HTTP_404_NOT_FOUND, str(exc))


@app.exception_handler(ExerciseServiceError)
@app.exception_handler(SubmissionError)
def business_handler(_: Request, exc: ValueError) -> JSONResponse:
    message = str(exc)
    code = status.HTTP_404_NOT_FOUND if "introuvable" in message or "inconnu" in message else status.HTTP_400_BAD_REQUEST
    return _error(code, message)
