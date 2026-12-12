"""Administration et suivi pédagogique.

Deux niveaux d'accès :
- ADMIN seulement : gestion des comptes (créer, modifier, désactiver, nouveau mot de passe)
  et consommation du LLM ;
- ADMIN ou ENSEIGNANT : suivi des étudiants (liste, fiche de progression, corrections).
Un étudiant reçoit 403 sur toutes ces routes.
"""

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_role
from app.models import LLMUsage, User
from app.models.enums import RoleName
from app.schemas.admin import (
    AdminUserRead,
    PasswordResetRequest,
    StudentDetail,
    UserCreateRequest,
    UserUpdateRequest,
)
from app.schemas.attempt import AttemptResult
from app.services import admin_service
from app.services.admin_service import AdminActionError, UserNotFoundError
from app.services.auth_service import EmailAlreadyUsedError
from app.services.correction_service import get_attempt_result

router = APIRouter(prefix="/admin", tags=["administration"])

admin_only = require_role(RoleName.ADMIN)
staff = require_role(RoleName.ADMIN, RoleName.TEACHER)


def _not_found(exc: Exception) -> HTTPException:
    return HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc))


class LLMUsageStat(BaseModel):
    feature: str
    model: str
    calls: int
    failures: int
    prompt_tokens: int
    completion_tokens: int
    avg_latency_s: float | None


# ---------- Comptes (administrateur) ----------
@router.get("/users", response_model=list[AdminUserRead], dependencies=[Depends(admin_only)])
def users(role: RoleName | None = None, db: Session = Depends(get_db)) -> list[AdminUserRead]:
    """Tous les comptes (filtre facultatif par rôle), avec l'activité de chacun."""
    return admin_service.list_users(db, role)


@router.post("/users", response_model=AdminUserRead, status_code=status.HTTP_201_CREATED,
             dependencies=[Depends(admin_only)])
def create_user(data: UserCreateRequest, db: Session = Depends(get_db)) -> AdminUserRead:
    """Crée un compte avec le rôle choisi (étudiant, enseignant ou administrateur)."""
    try:
        return admin_service.create_user(db, data)
    except EmailAlreadyUsedError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.patch("/users/{user_id}", response_model=AdminUserRead)
def update_user(user_id: uuid.UUID, data: UserUpdateRequest, db: Session = Depends(get_db),
                admin: User = Depends(admin_only)) -> AdminUserRead:
    """Modifie le nom, l'email, le rôle ou l'état (actif / désactivé) d'un compte."""
    try:
        return admin_service.update_user(db, admin, user_id, data)
    except UserNotFoundError as exc:
        raise _not_found(exc) from exc
    except EmailAlreadyUsedError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except AdminActionError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.put("/users/{user_id}/password", status_code=status.HTTP_204_NO_CONTENT,
            dependencies=[Depends(admin_only)])
def set_password(user_id: uuid.UUID, data: PasswordResetRequest, db: Session = Depends(get_db)) -> None:
    """Définit un nouveau mot de passe. L'ancien n'est jamais lisible (seule son empreinte Argon2 est stockée)."""
    try:
        admin_service.set_password(db, user_id, data.new_password)
    except UserNotFoundError as exc:
        raise _not_found(exc) from exc


@router.get("/llm-usage", response_model=list[LLMUsageStat], dependencies=[Depends(admin_only)])
def llm_usage(db: Session = Depends(get_db)) -> list[LLMUsageStat]:
    rows = db.execute(
        select(LLMUsage.feature, LLMUsage.model, func.count(LLMUsage.id),
               func.count(LLMUsage.id).filter(LLMUsage.success.is_(False)),
               func.coalesce(func.sum(LLMUsage.prompt_tokens), 0), func.coalesce(func.sum(LLMUsage.completion_tokens), 0),
               func.avg(LLMUsage.latency_s))
        .group_by(LLMUsage.feature, LLMUsage.model).order_by(LLMUsage.feature)
    ).all()
    return [LLMUsageStat(feature=f.value, model=m, calls=n, failures=ko, prompt_tokens=pt, completion_tokens=ct,
                         avg_latency_s=round(lat, 2) if lat is not None else None)
            for f, m, n, ko, pt, ct, lat in rows]


# ---------- Suivi des étudiants (administrateur ou enseignant) ----------
@router.get("/students", response_model=list[AdminUserRead], dependencies=[Depends(staff)])
def students(db: Session = Depends(get_db)) -> list[AdminUserRead]:
    """Étudiants avec leur nombre de tentatives, leur score moyen et leur dernière activité."""
    return admin_service.list_users(db, RoleName.STUDENT)


@router.get("/students/{student_id}", response_model=StudentDetail, dependencies=[Depends(staff)])
def student_detail(student_id: uuid.UUID, db: Session = Depends(get_db)) -> StudentDetail:
    """Fiche d'un étudiant : scores, évolution, maîtrise par chapitre, notions en difficulté."""
    try:
        return admin_service.get_student_detail(db, student_id)
    except UserNotFoundError as exc:
        raise _not_found(exc) from exc


@router.get("/attempts/{attempt_id}", response_model=AttemptResult, dependencies=[Depends(staff)])
def attempt(attempt_id: uuid.UUID, db: Session = Depends(get_db)) -> AttemptResult:
    """Correction détaillée d'une tentative (pour vérifier la note donnée par l'IA)."""
    try:
        owner = admin_service.attempt_owner(db, attempt_id)
    except UserNotFoundError as exc:
        raise _not_found(exc) from exc
    return get_attempt_result(db, attempt_id, owner)
