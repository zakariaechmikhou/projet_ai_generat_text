"""Réinitialise le mot de passe d'un compte existant (par exemple l'administrateur), en local.

Usage (backend, venv activé) :
    python -m scripts.reset_password --email admin@emsi.ma
Le nouveau mot de passe est demandé DEUX fois, de façon masquée (jamais affiché, jamais dans
l'historique du terminal). Il est haché avec Argon2 ; l'ancien n'est pas récupérable (et n'a pas
besoin de l'être). Les jetons déjà émis restent valides jusqu'à leur expiration (120 min).
Option --password réservée aux tests automatisés.
"""

import argparse
import getpass
import sys

from sqlalchemy import func, select

from app.core.security import hash_password
from app.database.session import SessionLocal
from app.models import User
from app.schemas.auth import check_password_strength


def reset_password(db, email: str, new_password: str) -> bool:
    """Renvoie False si le compte n'existe pas. Lève ValueError si le mot de passe est trop faible."""
    check_password_strength(new_password)
    user = db.scalar(select(User).where(func.lower(User.email) == email.lower()))
    if user is None:
        return False
    user.password_hash = hash_password(new_password)
    db.commit()
    return True


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--email", required=True)
    p.add_argument("--password", help="(tests uniquement) sinon demandé de façon masquée")
    a = p.parse_args()
    password = a.password
    if password is None:
        password = getpass.getpass("Nouveau mot de passe (8 caractères min., lettres et chiffres) : ")
        if getpass.getpass("Confirme le mot de passe : ") != password:
            print("Les deux mots de passe sont différents : rien n'a été modifié.")
            return 1
    with SessionLocal() as db:
        try:
            found = reset_password(db, a.email, password)
        except ValueError as exc:
            print(f"Mot de passe refusé : {exc}")
            return 1
    print(f"Mot de passe de {a.email} modifié." if found else f"Aucun compte avec l'email {a.email}.")
    return 0 if found else 1


if __name__ == "__main__":
    sys.exit(main())
