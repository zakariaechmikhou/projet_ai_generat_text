"""Administration des comptes et suivi des étudiants par l'équipe pédagogique.

Règles de sécurité :
- le mot de passe n'est jamais lu ni renvoyé : l'administrateur en DÉFINIT un nouveau (haché Argon2) ;
- pas de suppression définitive : on DÉSACTIVE le compte (connexion refusée, historique conservé
  pour les statistiques et la traçabilité) ;
- un administrateur ne peut pas se désactiver ni se retirer le rôle admin (éviter de perdre
  le dernier accès à l'administration).
"""

import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models import Attempt, Role, User
from app.models.enums import RoleName
from app.schemas.admin import AdminUserRead, StudentDetail, UserCreateRequest, UserUpdateRequest
from app.services import progress_service
from app.services.auth_service import EmailAlreadyUsedError


class AdminActionError(ValueError):
    """Action refusée (ex. se désactiver soi-même)."""


class UserNotFoundError(LookupError):
    pass


def _activity(db: Session, user_ids: list[uuid.UUID]) -> dict[uuid.UUID, tuple[int, float | None, object]]:
    """Nombre de tentatives soumises, moyenne des pourcentages, dernière soumission, par utilisateur."""
    if not user_ids:
        return {}
    pct = 100.0 * Attempt.total_score / func.nullif(Attempt.max_score, 0)
    rows = db.execute(
        select(Attempt.user_id, func.count(Attempt.id), func.avg(pct), func.max(Attempt.submitted_at))
        .where(Attempt.user_id.in_(user_ids), Attempt.submitted_at.is_not(None))
        .group_by(Attempt.user_id)
    ).all()
    return {uid: (n, round(avg, 1) if avg is not None else None, last) for uid, n, avg, last in rows}


def _to_read(user: User, activity: tuple | None = None) -> AdminUserRead:
    n, avg, last = activity or (0, None, None)
    return AdminUserRead(id=user.id, email=user.email, full_name=user.full_name, role=user.role.name,
                         is_active=user.is_active, created_at=user.created_at,
                         attempts=n, average_score=avg, last_activity=last)


def list_users(db: Session, role: RoleName | None = None) -> list[AdminUserRead]:
    query = select(User).order_by(User.created_at)
    if role is not None:
        query = query.join(Role).where(Role.name == role)
    users = list(db.scalars(query))
    activity = _activity(db, [u.id for u in users])
    return [_to_read(u, activity.get(u.id)) for u in users]


def _get_user(db: Session, user_id: uuid.UUID) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise UserNotFoundError("compte introuvable")
    return user


def _role_id(db: Session, role: RoleName) -> int:
    role_id = db.scalar(select(Role.id).where(Role.name == role))
    if role_id is None:
        raise RuntimeError("rôles absents de la base : lancer python -m scripts.seed")
    return role_id


def _email_taken(db: Session, email: str, except_id: uuid.UUID | None = None) -> bool:
    query = select(User.id).where(func.lower(User.email) == email.lower())
    if except_id is not None:
        query = query.where(User.id != except_id)
    return db.scalar(query) is not None


def create_user(db: Session, data: UserCreateRequest) -> AdminUserRead:
    email = data.email.lower()
    if _email_taken(db, email):
        raise EmailAlreadyUsedError("un compte existe déjà avec cet email")
    user = User(email=email, full_name=data.full_name, password_hash=hash_password(data.password),
                role_id=_role_id(db, data.role))
    db.add(user)
    db.commit()
    db.refresh(user)
    return _to_read(user)


def update_user(db: Session, admin: User, user_id: uuid.UUID, data: UserUpdateRequest) -> AdminUserRead:
    user = _get_user(db, user_id)
    if user.id == admin.id:
        if data.is_active is False:
            raise AdminActionError("tu ne peux pas désactiver ton propre compte")
        if data.role is not None and data.role != RoleName.ADMIN:
            raise AdminActionError("tu ne peux pas retirer ton propre rôle d'administrateur")
    if data.email is not None:
        email = data.email.lower()
        if _email_taken(db, email, except_id=user.id):
            raise EmailAlreadyUsedError("un compte existe déjà avec cet email")
        user.email = email
    if data.full_name is not None:
        user.full_name = data.full_name
    if data.role is not None:
        user.role_id = _role_id(db, data.role)
    if data.is_active is not None:
        user.is_active = data.is_active
    db.commit()
    db.refresh(user)
    db.expire(user, ["role"])  # recharger le rôle modifié
    return _to_read(user, _activity(db, [user.id]).get(user.id))


def set_password(db: Session, user_id: uuid.UUID, new_password: str) -> None:
    """Définit un nouveau mot de passe (déjà validé par le schéma). L'ancien n'est jamais lisible."""
    user = _get_user(db, user_id)
    user.password_hash = hash_password(new_password)
    db.commit()


def get_student_detail(db: Session, student_id: uuid.UUID) -> StudentDetail:
    user = _get_user(db, student_id)
    if user.role.name != RoleName.STUDENT:
        raise UserNotFoundError("étudiant introuvable")
    return StudentDetail(
        student=_to_read(user, _activity(db, [user.id]).get(user.id)),
        overview=progress_service.get_overview(db, user.id),
        chapters=progress_service.get_chapters_progress(db, user.id),
    )


def attempt_owner(db: Session, attempt_id: uuid.UUID) -> uuid.UUID:
    owner = db.scalar(select(Attempt.user_id).where(Attempt.id == attempt_id))
    if owner is None:
        raise UserNotFoundError("tentative introuvable")
    return owner
