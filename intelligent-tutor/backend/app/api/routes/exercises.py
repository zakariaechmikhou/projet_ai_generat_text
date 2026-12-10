"""Exercices : génération, consultation (sans réponses), soumission, correction."""

import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.ai.exercises.schemas import ExerciseRequest
from app.ai.llm.base import LLMProvider
from app.ai.rag.vector_store import QdrantVectorStore
from app.api.deps import get_current_user, get_db, get_llm, get_store
from app.models import User
from app.schemas.attempt import AttemptResult, Submission
from app.schemas.exercise import ExercisePublic, ExerciseSummary
from app.services.correction_service import get_attempt_result, submit_attempt
from app.services.exercise_service import generate_exercise, get_exercise_public, list_exercises

router = APIRouter(tags=["exercices"])


@router.post("/exercises/generate", response_model=ExercisePublic, status_code=status.HTTP_201_CREATED)
def generate(request: ExerciseRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user),
             store: QdrantVectorStore = Depends(get_store), llm: LLMProvider = Depends(get_llm)) -> ExercisePublic:
    """Génère un exercice. La réponse ne contient AUCUNE réponse de référence."""
    exercise, _ = generate_exercise(db, user, request, store, llm)
    return get_exercise_public(db, exercise.id, user.id)


@router.get("/exercises", response_model=list[ExerciseSummary])
def my_exercises(db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> list[ExerciseSummary]:
    return list_exercises(db, user.id)


@router.get("/exercises/{exercise_id}", response_model=ExercisePublic)
def get_exercise(exercise_id: uuid.UUID, db: Session = Depends(get_db),
                 user: User = Depends(get_current_user)) -> ExercisePublic:
    return get_exercise_public(db, exercise_id, user.id)


@router.post("/exercises/{exercise_id}/submit", response_model=AttemptResult)
def submit(exercise_id: uuid.UUID, submission: Submission, db: Session = Depends(get_db),
           user: User = Depends(get_current_user), llm: LLMProvider = Depends(get_llm)) -> AttemptResult:
    """Soumet les réponses : correction immédiate, réponses de référence révélées dans le résultat."""
    return submit_attempt(db, user, exercise_id, submission, llm)


@router.get("/correction/{attempt_id}", response_model=AttemptResult, tags=["correction"])
def get_correction(attempt_id: uuid.UUID, db: Session = Depends(get_db),
                   user: User = Depends(get_current_user)) -> AttemptResult:
    """Relit le résultat corrigé d'une tentative passée."""
    return get_attempt_result(db, attempt_id, user.id)
