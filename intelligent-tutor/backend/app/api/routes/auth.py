"""Authentification : inscription, connexion (JWT), profil."""

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.core.config import get_settings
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
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)) -> TokenResponse:
    """Connexion par formulaire OAuth2 : `username` = email, `password` = mot de passe."""
    user = authenticate(db, form.username, form.password)
    if user is None:
        # même message pour un email inconnu et un mauvais mot de passe
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="email ou mot de passe incorrect",
                            headers={"WWW-Authenticate": "Bearer"})
    minutes = get_settings().jwt_expire_minutes
    return TokenResponse(access_token=create_access_token(user.id, user.role.name.value), expires_in=minutes * 60)


@router.get("/me", response_model=UserRead)
def me(user: User = Depends(get_current_user)) -> UserRead:
    return to_user_read(user)
