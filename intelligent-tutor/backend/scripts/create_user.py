"""Crée un compte (notamment enseignant ou administrateur, impossibles via l'inscription publique).

Usage (backend, venv activé) :
    python -m scripts.create_user --email admin@emsi.ma --name "Admin" --role admin
Le mot de passe est demandé de façon masquée (il n'apparaît ni à l'écran ni dans l'historique).
Option --password réservée aux tests automatisés.
"""

import argparse
import getpass
import sys

from pydantic import ValidationError

from app.database.session import SessionLocal
from app.models.enums import RoleName
from app.schemas.auth import RegisterRequest
from app.services.auth_service import EmailAlreadyUsedError, register_user


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--email", required=True)
    p.add_argument("--name", required=True)
    p.add_argument("--role", choices=[r.value for r in RoleName], default="student")
    p.add_argument("--password", help="(tests uniquement) sinon demandé de façon masquée")
    a = p.parse_args()

    password = a.password or getpass.getpass("Mot de passe (8 caractères min., lettres et chiffres) : ")
    try:
        data = RegisterRequest(email=a.email, password=password, full_name=a.name)
    except ValidationError as exc:
        print("Données invalides :", "; ".join(e["msg"] for e in exc.errors()))
        return 1
    with SessionLocal() as db:
        try:
            user = register_user(db, data, role=RoleName(a.role))
        except EmailAlreadyUsedError as exc:
            print(exc)
            return 1
        print(f"Compte créé : {user.email} (rôle {a.role})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
