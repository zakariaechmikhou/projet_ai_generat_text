"""Moteur et sessions SQLAlchemy partagés par toute l'application."""

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings

engine = create_engine(get_settings().database_url, pool_pre_ping=True)

SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
    """Dépendance FastAPI : une session par requête, toujours fermée à la fin."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
