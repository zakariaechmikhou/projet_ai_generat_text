"""Tests du schéma PostgreSQL (nécessite Docker + `alembic upgrade head`)."""

import pytest
from sqlalchemy import func, inspect, select
from sqlalchemy.exc import IntegrityError, InvalidRequestError
from sqlalchemy.orm import Session, selectinload

from app.database.session import engine
from app.models import (
    AnswerKey,
    Chapter,
    Exercise,
    Progress,
    Question,
    Role,
    Subject,
    User,
)
from app.models.enums import Difficulty, QuestionType, RoleName
from scripts.seed import seed

EXPECTED_TABLES = {
    "roles", "users", "subjects", "chapters", "concepts", "documents",
    "conversations", "messages", "exercises", "questions", "answer_keys",
    "attempts", "student_answers", "corrections", "progress", "recommendations",
}


# ---------- Helpers ----------

def make_user(db: Session, email: str = "etudiant@test.ma") -> User:
    role = db.scalar(select(Role).where(Role.name == RoleName.STUDENT))
    if role is None:
        role = Role(name=RoleName.STUDENT)
        db.add(role)
        db.flush()
    user = User(email=email, password_hash="x", full_name="Test", role_id=role.id)
    db.add(user)
    db.flush()
    return user


def make_exercise_with_key(db: Session) -> Question:
    user = make_user(db)
    subject = Subject(slug="test-subject", name="Test")
    db.add(subject)
    db.flush()
    chapter = Chapter(subject_id=subject.id, slug="ch1", title="Chapitre 1", position=1)
    db.add(chapter)
    db.flush()
    exercise = Exercise(
        created_by=user.id, chapter_id=chapter.id, title="QCM test",
        difficulty=Difficulty.EASY, exercise_type=QuestionType.MCQ,
    )
    question = Question(
        position=1, question_type=QuestionType.MCQ, statement="2 + 2 ?",
        choices=[{"id": "A", "text": "3"}, {"id": "B", "text": "4"}], max_points=1,
    )
    question.answer_key = AnswerKey(correct_answer={"choice_ids": ["B"]}, explanation="2+2=4")
    exercise.questions.append(question)
    db.add(exercise)
    db.flush()
    return question


# ---------- Tests ----------

def test_all_tables_exist():
    tables = set(inspect(engine).get_table_names())
    assert EXPECTED_TABLES <= tables
    assert "alembic_version" in tables


def test_user_email_is_unique(db: Session):
    make_user(db, "doublon@test.ma")
    with pytest.raises(IntegrityError):
        make_user(db, "doublon@test.ma")


def test_answer_key_cannot_be_loaded_by_accident(db: Session):
    """ENF02 : la réponse de référence n'est jamais chargée implicitement."""
    question_id = make_exercise_with_key(db).id
    db.expunge_all()  # repart d'une session "propre", comme une nouvelle requête API

    question = db.get(Question, question_id)
    with pytest.raises(InvalidRequestError):
        _ = question.answer_key  # lazy="raise"

    # Chargement explicite (ce que fera le service de correction) : autorisé
    db.expunge_all()
    question = db.scalar(
        select(Question).options(selectinload(Question.answer_key)).where(Question.id == question_id)
    )
    assert question.answer_key.correct_answer == {"choice_ids": ["B"]}


def test_deleting_exercise_cascades_to_questions_and_keys(db: Session):
    question = make_exercise_with_key(db)
    exercise_id, question_id = question.exercise_id, question.id
    db.delete(db.get(Exercise, exercise_id))
    db.flush()
    db.expunge_all()
    assert db.get(Question, question_id) is None
    assert db.scalar(select(func.count()).select_from(AnswerKey)
                     .where(AnswerKey.question_id == question_id)) == 0


def test_mastery_score_must_be_between_0_and_1(db: Session):
    user = make_user(db)
    seed(db)
    chapter = db.scalar(select(Chapter).limit(1))
    db.add(Progress(user_id=user.id, chapter_id=chapter.id, mastery_score=1.5))
    with pytest.raises(IntegrityError):
        db.flush()


def test_invalid_enum_value_is_rejected_by_database(db: Session):
    """La contrainte CHECK protège même contre une insertion SQL directe."""
    from sqlalchemy import text

    with pytest.raises(IntegrityError):
        db.execute(text("INSERT INTO roles (name) VALUES ('superuser')"))


def test_seed_is_idempotent(db: Session):
    seed(db)
    seed(db)
    assert db.scalar(select(func.count()).select_from(Subject)) == 5
    assert db.scalar(select(func.count()).select_from(Chapter)) == 25
    assert db.scalar(select(func.count()).select_from(Role)) == 3
