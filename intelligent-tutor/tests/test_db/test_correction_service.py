"""Tests du service de correction (PostgreSQL de test, transaction annulée ; faux LLM)."""

import json

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.ai.llm.base import LLMError, LLMProvider, LLMResponse
from app.models import AnswerKey, Attempt, Chapter, Exercise, LLMUsage, Question
from app.models.enums import Difficulty, GraderType, LLMFeature, QuestionType
from app.schemas.attempt import Submission, SubmissionAnswer
from app.services.correction_service import (
    CorrectionUnavailableError,
    SubmissionError,
    get_attempt_result,
    submit_attempt,
)
from scripts.seed import seed
from tests.test_db.test_models import make_user

RUBRIC = [{"criterion": "Définition", "points": 2, "description": "définit correctement"},
          {"criterion": "Exemple", "points": 1, "description": "donne un exemple"}]
GRADING = json.dumps({
    "criteria": [{"criterion": "Définition", "awarded": 2, "justification": "définition exacte"},
                 {"criterion": "Exemple", "awarded": 0, "justification": "pas d'exemple"}],
    "errors": ["exemple manquant"], "feedback": "Bonne définition, mais sans exemple.",
    "improvement": "Ajoute un exemple de code.",
})


class FakeLLM(LLMProvider):
    model_name = "fake"

    def __init__(self, fail: bool = False) -> None:
        self.fail, self.calls = fail, 0

    def generate(self, messages, temperature=0.2, max_tokens=800):
        self.calls += 1
        if self.fail:
            raise LLMError("HTTP 503 simulé")
        return LLMResponse(content=GRADING, model="fake", prompt_tokens=10, completion_tokens=5, latency_s=0.1)


@pytest.fixture
def setup(db: Session, monkeypatch):
    from app.core.config import get_settings
    monkeypatch.setattr(get_settings(), "grading_samples", 1)
    seed(db)
    user = make_user(db)
    chapter = db.scalar(select(Chapter).where(Chapter.slug == "types-structures"))
    ex = Exercise(created_by=user.id, chapter_id=chapter.id, title="Mixte", difficulty=Difficulty.MEDIUM,
                  exercise_type=QuestionType.MCQ)
    q1 = Question(position=1, question_type=QuestionType.MCQ, statement="Quelle structure est modifiable ?",
                  choices=[{"id": i, "text": t} for i, t in zip("ABCD", ["list", "tuple", "str", "int"])], max_points=1)
    q1.answer_key = AnswerKey(correct_answer={"choice_ids": ["A"]}, explanation="La liste est modifiable.")
    q2 = Question(position=2, question_type=QuestionType.OPEN, statement="Définis une liste.", max_points=3)
    q2.answer_key = AnswerKey(correct_answer={"text": "Séquence ordonnée et modifiable."}, rubric=RUBRIC,
                              explanation="Séquence ordonnée et modifiable.")
    ex.questions.extend([q1, q2])
    db.add(ex)
    db.flush()
    return db, user, ex, q1, q2


def submission(q1, q2, choice="A", text="Une liste est une séquence modifiable."):
    return Submission(answers=[SubmissionAnswer(question_id=q1.id, choice_ids=[choice], time_spent_sec=12),
                               SubmissionAnswer(question_id=q2.id, text=text)])


def test_submission_is_graded_and_saved(setup):
    db, user, ex, q1, q2 = setup
    result = submit_attempt(db, user, ex.id, submission(q1, q2), FakeLLM())
    assert result.total_score == 3 and result.max_score == 4 and result.percentage == 75.0
    mcq, open_ = result.results
    assert mcq.grader == GraderType.DETERMINISTIC and mcq.is_correct and mcq.score == 1
    assert open_.grader == GraderType.LLM and open_.score == 2 and open_.improvement == "Ajoute un exemple de code."
    assert open_.criteria_scores[1].awarded == 0
    # après soumission, la réponse de référence est révélée
    assert mcq.question.correct_answer == {"choice_ids": ["A"]}
    assert db.scalar(select(func.count()).select_from(Attempt).where(Attempt.user_id == user.id)) == 1


def test_unanswered_questions_score_zero(setup):
    db, user, ex, q1, q2 = setup
    llm = FakeLLM()
    result = submit_attempt(db, user, ex.id, Submission(answers=[]), llm)
    assert result.total_score == 0 and llm.calls == 0       # réponse vide : aucun appel au LLM
    assert all("sans réponse" in " ".join(r.errors) for r in result.results)


def test_retake_creates_a_new_attempt(setup):
    db, user, ex, q1, q2 = setup
    submit_attempt(db, user, ex.id, submission(q1, q2, choice="B"), FakeLLM())
    second = submit_attempt(db, user, ex.id, submission(q1, q2), FakeLLM())
    assert second.results[0].score == 1
    assert db.scalar(select(func.count()).select_from(Attempt).where(Attempt.exercise_id == ex.id)) == 2


@pytest.mark.parametrize("make_bad, message", [
    (lambda q1, q2: Submission(answers=[SubmissionAnswer(question_id=q1.id, choice_ids=["Z"])]), "choix inexistant"),
    (lambda q1, q2: Submission(answers=[SubmissionAnswer(question_id=q1.id, choice_ids=["A"]),
                                        SubmissionAnswer(question_id=q1.id, choice_ids=["B"])]), "en double"),
])
def test_invalid_submissions_are_rejected(setup, make_bad, message):
    db, user, ex, q1, q2 = setup
    with pytest.raises(SubmissionError, match=message):
        submit_attempt(db, user, ex.id, make_bad(q1, q2), FakeLLM())


def test_question_from_another_exercise_is_rejected(setup):
    db, user, ex, q1, q2 = setup
    import uuid
    bad = Submission(answers=[SubmissionAnswer(question_id=uuid.uuid4(), choice_ids=["A"])])
    with pytest.raises(SubmissionError, match="n'appartient pas"):
        submit_attempt(db, user, ex.id, bad, FakeLLM())


def test_other_student_cannot_submit(setup):
    db, user, ex, q1, q2 = setup
    with pytest.raises(SubmissionError, match="introuvable"):
        submit_attempt(db, make_user(db, "autre@test.ma"), ex.id, submission(q1, q2), FakeLLM())


def test_llm_failure_saves_nothing(setup):
    db, user, ex, q1, q2 = setup
    with pytest.raises(CorrectionUnavailableError, match="n'ont pas été enregistrées"):
        submit_attempt(db, user, ex.id, submission(q1, q2), FakeLLM(fail=True))
    assert db.scalar(select(func.count()).select_from(Attempt).where(Attempt.user_id == user.id)) == 0


def test_correction_calls_are_logged(setup):
    db, user, ex, q1, q2 = setup
    submit_attempt(db, user, ex.id, submission(q1, q2), FakeLLM())
    features = db.scalars(select(LLMUsage.feature).where(LLMUsage.user_id == user.id)).all()
    assert features == [LLMFeature.CORRECTION]                # 1 seul appel : le QCM n'utilise pas le LLM


def test_result_can_be_reloaded(setup):
    db, user, ex, q1, q2 = setup
    first = submit_attempt(db, user, ex.id, submission(q1, q2), FakeLLM())
    again = get_attempt_result(db, first.attempt_id, user.id)
    assert again.total_score == first.total_score and again.results[1].feedback == first.results[1].feedback
    with pytest.raises(SubmissionError):
        get_attempt_result(db, first.attempt_id, make_user(db, "x@test.ma").id)
