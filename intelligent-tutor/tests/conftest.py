"""Fixture de session de test : chaque test tourne dans une transaction annulée à la fin.

La base de développement n'est donc jamais modifiée par les tests.
"""

import pytest
from sqlalchemy.orm import Session

from app.database.session import engine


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
