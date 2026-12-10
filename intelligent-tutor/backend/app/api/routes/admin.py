"""Administration (réservée au rôle admin) : utilisateurs et consommation du LLM.

L'espace administrateur complet (gestion des documents, des rôles…) viendra après le MVP.
"""

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_role
from app.models import LLMUsage, User
from app.models.enums import RoleName
from app.schemas.auth import UserRead
from app.services.auth_service import to_user_read

router = APIRouter(prefix="/admin", tags=["administration"],
                   dependencies=[Depends(require_role(RoleName.ADMIN))])


class LLMUsageStat(BaseModel):
    feature: str
    model: str
    calls: int
    failures: int
    prompt_tokens: int
    completion_tokens: int
    avg_latency_s: float | None


@router.get("/users", response_model=list[UserRead])
def users(db: Session = Depends(get_db)) -> list[UserRead]:
    return [to_user_read(u) for u in db.scalars(select(User).order_by(User.created_at))]


@router.get("/llm-usage", response_model=list[LLMUsageStat])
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
