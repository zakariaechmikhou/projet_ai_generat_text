"""Tests du suivi de progression et des recommandations (PostgreSQL de test, faux LLM)."""

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import AnswerKey, Chapter, Concept, Exercise, Progress, Question
from app.models.enums import Difficulty, QuestionType
from app.schemas.attempt import Submission, SubmissionAnswer
from app.services.correction_service import submit_attempt
from app.services.progress_service import (
    compute_mastery,
    get_chapters_progress,
    get_overview,
    get_recommendations,
    level_for_mastery,
    mark_recommendation_done,
    status_for,
    suggested_level,
)
from scripts.seed import seed
from tests.test_db.test_correction_service import FakeLLM
from tests.test_db.test_models import make_user

# ---------------- Calculs purs ----------------


def test_mastery_needs_several_answers():
    assert compute_mastery([]) is None
    assert compute_mastery([1.0]) == pytest.approx(1 / 3, abs=1e-3)          # une seule réponse ne suffit pas
    assert compute_mastery([1.0] * 5) == pytest.approx(5 / 7, abs=1e-3)      # 5 réponses parfaites → 0,714


def test_recent_answers_weigh_more():
    improving = compute_mastery([0, 0, 1, 1, 1])
    declining = compute_mastery([1, 1, 1, 0, 0])
    assert improving > declining


@pytest.mark.parametrize("mastery, status, level", [
    (None, "non_commence", None), (0.2, "a_retravailler", "debutant"),
    (0.5, "en_cours", "intermediaire"), (0.8, "maitrise", "avance"),
])
def test_status_and_level_thresholds(mastery, status, level):
    assert status_for(mastery) == status and level_for_mastery(mastery) == level


# ---------------- Service (avec base de données) ----------------


def make_mcq_exercise(db: Session, user, chapter_slug: str, n: int = 2) -> Exercise:
    chapter = db.scalar(select(Chapter).where(Chapter.slug == chapter_slug))
    concept = db.scalar(select(Concept).where(Concept.chapter_id == chapter.id).order_by(Concept.id))
    ex = Exercise(created_by=user.id, chapter_id=chapter.id, title=f"QCM {chapter_slug}",
                  difficulty=Difficulty.EASY, exercise_type=QuestionType.MCQ)
    for i in range(1, n + 1):
        q = Question(position=i, question_type=QuestionType.MCQ, statement=f"Question {i} ?", max_points=1,
                     choices=[{"id": c, "text": c} for c in "ABCD"], concept_id=concept.id, skill=concept.name)
        q.answer_key = AnswerKey(correct_answer={"choice_ids": ["A"]}, explanation="Parce que A.")
        ex.questions.append(q)
    db.add(ex)
    db.flush()
    return ex


def answer_all(db, user, ex, choice: str):
    sub = Submission(answers=[SubmissionAnswer(question_id=q.id, choice_ids=[choice]) for q in ex.questions])
    return submit_attempt(db, user, ex.id, sub, FakeLLM())


@pytest.fixture
def student(db: Session):
    seed(db)
    return make_user(db)


def test_progress_is_updated_after_each_attempt(db, student):
    ex = make_mcq_exercise(db, student, "poo")
    answer_all(db, student, ex, "B")                       # 0/2
    [ch] = get_chapters_progress(db, student.id)
    assert ch.status == "a_retravailler" and ch.mastery == 0 and ch.answers == 2
    for _ in range(3):
        answer_all(db, student, ex, "A")                   # puis 3 fois 2/2
    [ch] = get_chapters_progress(db, student.id)
    p = db.scalar(select(Progress).where(Progress.user_id == student.id))
    assert p.exercises_done == 1 and p.correct_answers == 6 and p.avg_score == 75.0
    # 2 erreurs puis 6 bonnes réponses : les réponses récentes pèsent plus → 0,706, maîtrisé
    assert ch.answers == 8 and ch.mastery == pytest.approx(0.706, abs=1e-3) and ch.status == "maitrise"


def test_weak_concept_creates_recommendation(db, student):
    ex = make_mcq_exercise(db, student, "poo")
    answer_all(db, student, ex, "C")
    [ch] = get_chapters_progress(db, student.id)
    assert ch.weak_concepts and ch.weak_concepts[0].success_rate == 0
    recs = get_recommendations(db, student.id)
    assert recs and recs[0].chapter_slug == "poo" and recs[0].concept == ch.weak_concepts[0].concept
    assert "0 % de réussite" in recs[0].reason


def test_mastered_chapter_recommends_next_chapter(db, student):
    ex = make_mcq_exercise(db, student, "introduction-python", n=4)
    for _ in range(3):
        answer_all(db, student, ex, "A")                   # 12 réponses parfaites → maîtrisé
    assert get_chapters_progress(db, student.id)[0].status == "maitrise"
    recs = get_recommendations(db, student.id)
    assert any(r.chapter_slug == "types-structures" and "chapitre suivant" in r.reason for r in recs)


def test_recommendations_are_refreshed_and_can_be_marked_done(db, student):
    ex = make_mcq_exercise(db, student, "poo")
    answer_all(db, student, ex, "C")
    first = get_recommendations(db, student.id)
    mark_recommendation_done(db, student.id, first[0].id)
    assert all(r.id != first[0].id for r in get_recommendations(db, student.id))
    answer_all(db, student, ex, "C")                       # nouvelle tentative : recommandations recalculées
    assert len(get_recommendations(db, student.id)) <= 5
    with pytest.raises(ValueError):
        mark_recommendation_done(db, make_user(db, "autre@test.ma").id, first[0].id)


def test_overview_and_isolation(db, student):
    ex = make_mcq_exercise(db, student, "poo")
    answer_all(db, student, ex, "A")
    answer_all(db, student, ex, "B")
    ov = get_overview(db, student.id)
    assert ov.attempts == 2 and ov.exercises_done == 1 and ov.average_score == 50.0
    assert [p.percentage for p in ov.timeline] == [100.0, 0.0]
    python = next(s for s in ov.subjects if s.subject_slug == "python")
    assert python.chapters_started == 1 and python.chapters_total == 5
    other = make_user(db, "vide@test.ma")
    assert get_overview(db, other.id).attempts == 0 and get_chapters_progress(db, other.id) == []


def test_suggested_level_follows_mastery(db, student):
    assert suggested_level(db, student.id, "python", "poo") is None        # aucune donnée
    ex = make_mcq_exercise(db, student, "poo")
    answer_all(db, student, ex, "B")
    assert suggested_level(db, student.id, "python", "poo") == "debutant"
    assert suggested_level(db, student.id, None, None) is None
