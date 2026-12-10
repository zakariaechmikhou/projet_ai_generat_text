"""Service exercices : génère, enregistre (questions ≠ réponses) et restitue la vue publique."""

import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.ai.exercises.generator import ExerciseGenerator, GenerationResult
from app.ai.exercises.schemas import ExerciseRequest
from app.ai.llm.base import LLMProvider
from app.ai.rag.vector_store import QdrantVectorStore
from app.models import AnswerKey, Attempt, Chapter, Concept, Exercise, Question, Subject, User
from app.models.enums import LLMFeature, QuestionType
from app.schemas.exercise import ExercisePublic, ExerciseSummary, QuestionPublic, QuestionWithKey
from app.services.llm_usage import TrackedLLM


class ExerciseServiceError(ValueError):
    """Demande invalide (matière ou chapitre inconnu, exercice introuvable…)."""


def _get_chapter(db: Session, subject: str, chapter: str) -> Chapter:
    ch = db.scalar(
        select(Chapter).join(Subject).where(Subject.slug == subject, Chapter.slug == chapter)
    )
    if ch is None:
        raise ExerciseServiceError(f"chapitre inconnu : {subject}/{chapter}")
    return ch


def _save(db: Session, user: User, chapter: Chapter, request: ExerciseRequest,
          result: GenerationResult, concepts: dict[str, int]) -> Exercise:
    exercise = Exercise(
        created_by=user.id,
        chapter_id=chapter.id,
        title=result.exercise.title,
        difficulty=request.difficulty,
        exercise_type=QuestionType(request.exercise_type.value),
        llm_model=result.model,
    )
    for position, q in enumerate(result.exercise.questions, start=1):
        question = Question(
            position=position,
            question_type=QuestionType(request.exercise_type.value),  # même type pour toutes les questions
            statement=q.statement,
            choices=[c.model_dump() for c in q.choices] if q.choices else None,
            max_points=q.max_points,
            skill=q.skill,
            concept_id=concepts.get(q.skill),
        )
        # Réponse de référence : table séparée answer_keys
        question.answer_key = AnswerKey(
            correct_answer=(
                {"choice_ids": q.correct_choice_ids} if q.correct_choice_ids else {"text": q.reference_answer}
            ),
            rubric=[c.model_dump() for c in q.rubric] if q.rubric else None,
            explanation=q.explanation,
            references=[
                {"number": n, "chunk_id": result.chunks[n - 1].id, "section": result.chunks[n - 1].section,
                 "source_path": result.chunks[n - 1].source_path}
                for n in q.source_numbers
            ],
        )
        exercise.questions.append(question)
    db.add(exercise)
    db.commit()
    return exercise


def generate_exercise(db: Session, user: User, request: ExerciseRequest,
                      store: QdrantVectorStore, llm: LLMProvider) -> tuple[Exercise, GenerationResult]:
    """Génère un exercice pour l'étudiant et l'enregistre. Les appels LLM sont journalisés et soumis au quota."""
    chapter = _get_chapter(db, request.subject, request.chapter)
    concepts = {c.name: c.id for c in db.scalars(select(Concept).where(Concept.chapter_id == chapter.id))}
    tracked = TrackedLLM(llm, db, LLMFeature.EXERCISE_GENERATION, user_id=user.id)
    result = ExerciseGenerator(store, tracked).generate(request, chapter.title, list(concepts))
    return _save(db, user, chapter, request, result, concepts), result


def _load(db: Session, exercise_id: uuid.UUID, user_id: uuid.UUID, with_keys: bool) -> Exercise:
    load_questions = selectinload(Exercise.questions)
    if with_keys:
        load_questions = load_questions.selectinload(Question.answer_key)
    exercise = db.scalar(select(Exercise).options(load_questions).where(Exercise.id == exercise_id))
    if exercise is None or exercise.created_by != user_id:
        # même message dans les deux cas : on ne révèle pas l'existence de l'exercice d'un autre
        raise ExerciseServiceError("exercice introuvable")
    return exercise


def get_exercise_public(db: Session, exercise_id: uuid.UUID, user_id: uuid.UUID) -> ExercisePublic:
    """Vue étudiant AVANT réponse : les réponses de référence ne sont même pas chargées."""
    ex = _load(db, exercise_id, user_id, with_keys=False)
    chapter = db.get(Chapter, ex.chapter_id)
    return ExercisePublic(
        id=ex.id, title=ex.title, difficulty=ex.difficulty, exercise_type=ex.exercise_type,
        chapter_id=ex.chapter_id, chapter_title=chapter.title, created_at=ex.created_at,
        total_points=sum(q.max_points for q in ex.questions),
        questions=[QuestionPublic.model_validate(q) for q in ex.questions],
    )


def get_questions_with_keys(db: Session, exercise_id: uuid.UUID, user_id: uuid.UUID) -> list[QuestionWithKey]:
    """Vue complète : à n'utiliser qu'après soumission (phase 10) ou pour un enseignant."""
    ex = _load(db, exercise_id, user_id, with_keys=True)
    return [
        QuestionWithKey(
            **QuestionPublic.model_validate(q).model_dump(),
            correct_answer=q.answer_key.correct_answer, rubric=q.answer_key.rubric,
            explanation=q.answer_key.explanation, references=q.answer_key.references,
        )
        for q in ex.questions
    ]


def list_exercises(db: Session, user_id: uuid.UUID) -> list[ExerciseSummary]:
    """Exercices de l'étudiant, du plus récent au plus ancien, avec nombre de tentatives et meilleur score."""
    questions = (select(Question.exercise_id, func.count(Question.id).label("n"))
                 .group_by(Question.exercise_id).subquery())
    attempts = (select(Attempt.exercise_id, func.count(Attempt.id).label("n"),
                       func.max(Attempt.total_score * 100.0 / Attempt.max_score).label("best"))
                .where(Attempt.user_id == user_id, Attempt.max_score > 0)
                .group_by(Attempt.exercise_id).subquery())
    rows = db.execute(
        select(Exercise, Chapter.title, questions.c.n, attempts.c.n, attempts.c.best)
        .join(Chapter, Chapter.id == Exercise.chapter_id)
        .outerjoin(questions, questions.c.exercise_id == Exercise.id)
        .outerjoin(attempts, attempts.c.exercise_id == Exercise.id)
        .where(Exercise.created_by == user_id)
        .order_by(Exercise.created_at.desc())
    ).all()
    return [ExerciseSummary(id=e.id, title=e.title, difficulty=e.difficulty, exercise_type=e.exercise_type,
                            chapter_title=title, created_at=e.created_at, question_count=nq or 0,
                            attempt_count=na or 0, best_percentage=round(best, 1) if best is not None else None)
            for e, title, nq, na, best in rows]
