"""Authentification : inscription, connexion (JWT), profil."""

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.core.config import get_settings
from app.core.rate_limit import login_throttle
from app.core.security import create_access_token
from app.models import User
from app.schemas.auth import RegisterRequest, TokenResponse, UserRead
from app.services.auth_service import EmailAlreadyUsedError, authenticate, register_user, to_user_read

router = APIRouter(prefix="/auth", tags=["authentification"])


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def register(data: RegisterRequest, db: Session = Depends(get_db)) -> UserRead:
    """Crée un compte ÉTUDIANT (les rôles enseignant et administrateur sont attribués par un administrateur)."""
    try:
        return to_user_read(register_user(db, data))
    except EmailAlreadyUsedError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.post("/login", response_model=TokenResponse)
def login(request: Request, form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)) -> TokenResponse:
    """Connexion par formulaire OAuth2 : `username` = email, `password` = mot de passe.

    Force brute : après 5 échecs en 15 min (même IP + même email), ou 20 depuis la même IP → 429.
    """
    ip = request.client.host if request.client else "inconnue"
    wait = login_throttle.retry_after(ip, form.username)
    if wait:
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS,
                            detail=f"trop de tentatives de connexion, réessaie dans {wait // 60 + 1} min",
                            headers={"Retry-After": str(wait)})
    user = authenticate(db, form.username, form.password)
    if user is None:
        login_throttle.record_failure(ip, form.username)
        # même message pour un email inconnu et un mauvais mot de passe
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="email ou mot de passe incorrect",
                            headers={"WWW-Authenticate": "Bearer"})
    login_throttle.record_success(ip, form.username)
    minutes = get_settings().jwt_expire_minutes
    return TokenResponse(access_token=create_access_token(user.id, user.role.name.value), expires_in=minutes * 60)


@router.get("/me", response_model=UserRead)
def me(user: User = Depends(get_current_user)) -> UserRead:
    return to_user_read(user)
