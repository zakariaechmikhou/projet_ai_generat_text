"""Service d'authentification : inscription et vérification des identifiants."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.security import hash_password, verify_password
from app.models import Role, User
from app.models.enums import RoleName
from app.schemas.auth import RegisterRequest, UserRead

# Hachage factice : on vérifie quand même un mot de passe si l'email est inconnu,
# pour que le temps de réponse ne révèle pas quels comptes existent.
_DUMMY_HASH = hash_password("mot-de-passe-factice-0")


class EmailAlreadyUsedError(ValueError):
    pass


def register_user(db: Session, data: RegisterRequest, role: RoleName = RoleName.STUDENT) -> User:
    email = data.email.lower()
    if db.scalar(select(User).where(func.lower(User.email) == email)):
        raise EmailAlreadyUsedError("un compte existe déjà avec cet email")
    role_row = db.scalar(select(Role).where(Role.name == role))
    if role_row is None:
        raise RuntimeError("rôles absents de la base : lancer python -m scripts.seed")
    user = User(email=email, password_hash=hash_password(data.password), full_name=data.full_name,
                role_id=role_row.id)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def authenticate(db: Session, email: str, password: str) -> User | None:
    user = db.scalar(select(User).where(func.lower(User.email) == email.lower().strip()))
    if user is None:
        verify_password(password, _DUMMY_HASH)
        return None
    if not user.is_active or not verify_password(password, user.password_hash):
        return None
    return user


def to_user_read(user: User) -> UserRead:
    return UserRead(id=user.id, email=user.email, full_name=user.full_name, role=user.role.name,
                    locale=user.locale, created_at=user.created_at)
