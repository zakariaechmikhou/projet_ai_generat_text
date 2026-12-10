"""Soumet des réponses à un exercice et affiche la correction.

Usage (backend, venv activé) — une option --answer par question, dans l'ordre :
    python -m scripts.submit_answers --exercise <id> --answer C --answer B --answer "A,C"
    python -m scripts.submit_answers --exercise <id> --answer "Ma réponse rédigée..." --answer ""
    python -m scripts.submit_answers --list        # liste les exercices du compte de démonstration
"""

import argparse
import textwrap
import uuid

from sqlalchemy import select

from app.ai.llm.nvidia import get_llm_provider
from app.database.session import SessionLocal
from app.models import Exercise, Question
from app.models.enums import QuestionType
from app.schemas.attempt import Submission, SubmissionAnswer
from app.services.correction_service import submit_attempt
from scripts.generate_exercise import get_demo_user


def wrap(text: str, indent: str = "   ") -> str:
    return "\n".join(textwrap.fill(line, 100, initial_indent=indent, subsequent_indent=indent) if line.strip() else ""
                     for line in text.split("\n"))


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--exercise")
    p.add_argument("--answer", action="append", default=[])
    p.add_argument("--list", action="store_true")
    a = p.parse_args()

    with SessionLocal() as db:
        user = get_demo_user(db)
        if a.list or not a.exercise:
            for ex in db.scalars(select(Exercise).where(Exercise.created_by == user.id).order_by(Exercise.created_at)):
                print(f"{ex.id}  {ex.exercise_type.value:4s}  {ex.difficulty.value:6s}  {ex.title}")
            return
        questions = db.scalars(select(Question).where(Question.exercise_id == uuid.UUID(a.exercise))
                               .order_by(Question.position)).all()
        answers = []
        for q, value in zip(questions, a.answer):
            if q.question_type == QuestionType.MCQ:
                answers.append(SubmissionAnswer(question_id=q.id, choice_ids=[x.strip() for x in value.split(",") if x.strip()]))
            else:
                answers.append(SubmissionAnswer(question_id=q.id, text=value))
        result = submit_attempt(db, user, uuid.UUID(a.exercise), Submission(answers=answers), get_llm_provider())

    print(f"📊 {result.exercise_title} : {result.total_score:g} / {result.max_score:g}  ({result.percentage:g} %)\n")
    for r in result.results:
        icon = "✅" if r.is_correct else "❌"
        print(f"{icon} Q{r.question.position} — {r.score:g}/{r.max_points:g} pt  [{r.grader.value}]")
        for c in r.criteria_scores or []:
            print(wrap(f"• {c.criterion} : {c.awarded:g}/{c.max:g} — {c.justification}", "      "))
        for e in r.errors:
            print(wrap(f"⚠ {e}", "      "))
        print(wrap("💬 " + r.feedback))
        if r.improvement:
            print(wrap("🎯 " + r.improvement))
        print()


if __name__ == "__main__":
    main()
