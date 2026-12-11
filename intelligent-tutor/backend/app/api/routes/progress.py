"""Suivi de progression et recommandations (données de l'étudiant connecté uniquement)."""

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.models import User
from app.schemas.progress import ChapterProgress, ProgressOverview, RecommendationRead, SubjectProgress
from app.services import progress_service

router = APIRouter(tags=["progression"])


@router.get("/progress", response_model=ProgressOverview)
def overview(db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> ProgressOverview:
    """Vue d'ensemble : score moyen, évolution des notes, chapitres maîtrisés et à retravailler."""
    return progress_service.get_overview(db, user.id)


@router.get("/progress/subjects", response_model=list[SubjectProgress])
def by_subject(db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> list[SubjectProgress]:
    return progress_service.get_subjects_progress(db, user.id)


@router.get("/progress/chapters", response_model=list[ChapterProgress])
def by_chapter(all_chapters: bool = False, db: Session = Depends(get_db),
               user: User = Depends(get_current_user)) -> list[ChapterProgress]:
    """Progression par chapitre (`all_chapters=true` inclut les chapitres non commencés)."""
    return progress_service.get_chapters_progress(db, user.id, only_started=not all_chapters)


@router.get("/recommendations", response_model=list[RecommendationRead])
def recommendations(db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> list[RecommendationRead]:
    return progress_service.get_recommendations(db, user.id)


@router.post("/recommendations/{recommendation_id}/done", status_code=status.HTTP_204_NO_CONTENT)
def done(recommendation_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> None:
    try:
        progress_service.mark_recommendation_done(db, user.id, recommendation_id)
    except ValueError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
