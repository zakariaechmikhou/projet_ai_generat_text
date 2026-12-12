"""Configuration commune des tests (phase 16 : base de données de TEST séparée).

1. Avant tout import de l'application, DATABASE_URL est redirigée vers une base dédiée
   (par défaut `<base de dev>_test`, soit `tutor_db_test`, même serveur Postgres que le développement ; modifiable avec
   la variable d'environnement TEST_DATABASE_URL). La base de développement n'est jamais touchée.
2. Au début de la session de tests : la base est créée si besoin, migrée (alembic upgrade head)
   et remplie avec les données de référence (seed : rôles, matières, chapitres, notions).
3. Fixture `db` : chaque test tourne dans une transaction annulée à la fin.
"""

import os

from sqlalchemy.engine import make_url

from app.core.config import get_settings

_dev_url = make_url(get_settings().database_url)
TEST_URL = make_url(os.environ.get("TEST_DATABASE_URL") or _dev_url.set(database=f"{_dev_url.database}_test"))
# Garde-fou : on refuse de lancer les tests sur une base dont le nom ne se termine pas par « _test ».
assert TEST_URL.database.endswith("_test"), f"base de test invalide : {TEST_URL.database}"
os.environ["DATABASE_URL"] = TEST_URL.render_as_string(hide_password=False)
get_settings.cache_clear()

import pytest  # noqa: E402
from sqlalchemy import create_engine, text  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.database.session import engine  # noqa: E402  (créé APRÈS la redirection ci-dessus)


def _prepare_test_database() -> None:
    from alembic import command
    from alembic.config import Config

    from app.database.session import SessionLocal
    from scripts.seed import seed

    admin = create_engine(TEST_URL.set(database="postgres"), isolation_level="AUTOCOMMIT")
    with admin.connect() as conn:
        if conn.scalar(text("SELECT 1 FROM pg_database WHERE datname = :n"), {"n": TEST_URL.database}) is None:
            conn.execute(text(f'CREATE DATABASE "{TEST_URL.database}"'))
    admin.dispose()

    cfg = Config()  # sans fichier .ini : ne reconfigure pas la journalisation de pytest
    cfg.set_main_option("script_location", str(os.path.join(os.path.dirname(__file__), "..", "backend", "alembic")))
    command.upgrade(cfg, "head")
    with SessionLocal() as s:
        seed(s)
        s.commit()


def pytest_sessionstart(session) -> None:
    assert engine.url.database == TEST_URL.database
    _prepare_test_database()


@pytest.fixture
def db() -> Session:
    connection = engine.connect()
    transaction = connection.begin()
    # create_savepoint : les commit()/rollback() internes au test ne sortent pas de la transaction
    session = Session(bind=connection, join_transaction_mode="create_savepoint")
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()
