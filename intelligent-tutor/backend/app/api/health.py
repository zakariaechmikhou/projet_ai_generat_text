"""Route de santé : vérifie que l'API, PostgreSQL et Qdrant répondent."""

from fastapi import APIRouter
from qdrant_client import QdrantClient
from sqlalchemy import text

from app.core.config import get_settings
from app.database.session import engine

router = APIRouter(tags=["health"])


def _check_postgres() -> str:
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return "ok"
    except Exception as exc:  # noqa: BLE001 - on veut remonter toute erreur de connexion
        return f"error: {type(exc).__name__}"


def _check_qdrant(url: str) -> str:
    try:
        QdrantClient(url=url, timeout=3).get_collections()
        return "ok"
    except Exception as exc:  # noqa: BLE001
        return f"error: {type(exc).__name__}"


@router.get("/health")
def health() -> dict:
    settings = get_settings()
    services = {
        "postgres": _check_postgres(),
        "qdrant": _check_qdrant(settings.qdrant_url),
    }
    status = "ok" if all(v == "ok" for v in services.values()) else "degraded"
    return {"status": status, "app": settings.app_name, "services": services}
