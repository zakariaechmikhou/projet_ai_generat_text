"""Phase 17 : script de réinitialisation du mot de passe."""

import pytest

from app.schemas.auth import RegisterRequest
from app.services.auth_service import authenticate, register_user
from scripts.reset_password import reset_password
from scripts.seed import seed


def test_reset_password_changes_hash(db):
    seed(db)
    register_user(db, RegisterRequest(email="reset@emsi.ma", password="Ancien123", full_name="Re Set"))
    assert reset_password(db, "RESET@emsi.ma", "Nouveau456")                 # email insensible à la casse
    assert authenticate(db, "reset@emsi.ma", "Nouveau456") is not None
    assert authenticate(db, "reset@emsi.ma", "Ancien123") is None


def test_reset_password_rejects_weak_and_unknown(db):
    seed(db)
    with pytest.raises(ValueError):
        reset_password(db, "x@emsi.ma", "court1")
    with pytest.raises(ValueError):
        reset_password(db, "x@emsi.ma", "sanschiffre")
    assert reset_password(db, "inconnu@emsi.ma", "Valide123") is False
