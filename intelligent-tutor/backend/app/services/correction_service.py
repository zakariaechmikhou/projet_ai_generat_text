"""Service de correction : soumission → validation → correction → enregistrement → résultat.

Ordre volontaire : on CORRIGE TOUTES les questions AVANT d'écrire quoi que ce soit.
Si le LLM échoue sur une question ouverte, rien n'est enregistré et l'étudiant peut
resoumettre : jamais de copie à moitié notée. (Le suivi de progression, phase 13,
est mise à jour juste après l'enregistrement.)
"""

import logging
import uuid
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.ai.evaluation.mcq import grade_mcq
from app.ai.evaluation.open_grader import grade_open_answer
from app.ai.evaluation.schemas import CriterionScore, GradeResult
from app.ai.llm.base import LLMError, LLMProvider
from app.models import Attempt, Correction, Exercise, Question, StudentAnswer, User
from app.models.enums import GraderType, LLMFeature, QuestionType
from app.schemas.attempt import AttemptResult, QuestionResult, Submission, SubmissionAnswer
from app.schemas.exercise import QuestionPublic, QuestionWithKey
from app.services.llm_usage import TrackedLLM
from app.services.progress_service import on_attempt_submitted

logger = logging.getLogger(__name__)


class SubmissionError(ValueError):
    """Soumission invalide (question étrangère à l'exercice, choix inexistant, doublon…)."""


class CorrectionUnavailableError(RuntimeError):
    """La correction automatique a échoué : rien n'a été enregistré, l'étudiant peut resoumettre."""


def _load_exercise(db: Session, exercise_id: uuid.UUID, user_id: uuid.UUID) -> Exercise:
    ex = db.scalar(
        select(Exercise)
        .options(selectinload(Exercise.questions).selectinload(Question.answer_key))
        .where(Exercise.id == exercise_id)
    )
    if ex is None or ex.created_by != user_id:
        raise SubmissionError("exercice introuvable")
    return ex


def _validate(ex: Exercise, submission: Submission) -> dict[uuid.UUID, SubmissionAnswer]:
    questions = {q.id: q for q in ex.questions}
    answers: dict[uuid.UUID, SubmissionAnswer] = {}
    for a in submission.answers:
        q = questions.get(a.question_id)
        if q is None:
            raise SubmissionError(f"la question {a.question_id} n'appartient pas à cet exercice")
        if a.question_id in answers:
            raise SubmissionError(f"réponse en double pour la question {q.position}")
        if q.question_type == QuestionType.MCQ:
            valid_ids = {c["id"] for c in q.choices or []}
            unknown = set(a.choice_ids or []) - valid_ids
            if unknown:
                raise SubmissionError(f"question {q.position} : choix inexistant(s) {sorted(unknown)}")
        answers[a.question_id] = a
    return answers


def _grade(q: Question, a: SubmissionAnswer | None, llm: LLMProvider) -> tuple[dict, GradeResult]:
    key = q.answer_key
    if q.question_type == QuestionType.MCQ:
        selected = sorted(set(a.choice_ids or [])) if a else []
        return {"choice_ids": selected}, grade_mcq(selected, key.correct_answer["choice_ids"],
                                                    q.max_points, key.explanation)
    text = (a.text or "") if a else ""
    return {"text": text}, grade_open_answer(llm, q.statement, key.correct_answer["text"],
                                             key.rubric or [], q.max_points, text)


def _question_with_key(q: Question) -> QuestionWithKey:
    k = q.answer_key
    return QuestionWithKey(**QuestionPublic.model_validate(q).model_dump(), correct_answer=k.correct_answer,
                           rubric=k.rubric, explanation=k.explanation, references=k.references)


def submit_attempt(db: Session, user: User, exercise_id: uuid.UUID, submission: Submission,
                   llm: LLMProvider) -> AttemptResult:
    ex = _load_exercise(db, exercise_id, user.id)
    answers = _validate(ex, submission)
    tracked = TrackedLLM(llm, db, LLMFeature.CORRECTION, user_id=user.id)

    # 1) Corriger tout (aucune écriture en base des résultats tant que ce n'est pas fini)
    graded: list[tuple[Question, SubmissionAnswer | None, dict, GradeResult]] = []
    try:
        for q in ex.questions:
            a = answers.get(q.id)
            stored, grade = _grade(q, a, tracked)
            graded.append((q, a, stored, grade))
    except LLMError as exc:
        raise CorrectionUnavailableError(
            f"La correction automatique est momentanément indisponible ({exc}). Tes réponses n'ont pas "
            f"été enregistrées : réessaie dans quelques instants."
        ) from exc

    # 2) Enregistrer la tentative complète
    now = datetime.now(UTC)
    attempt = Attempt(user_id=user.id, exercise_id=ex.id, started_at=submission.started_at or now,
                      submitted_at=now, total_score=round(sum(g.score for *_, g in graded), 2),
                      max_score=sum(q.max_points for q in ex.questions))
    for q, a, stored, g in graded:
        sa = StudentAnswer(question_id=q.id, answer=stored, time_spent_sec=a.time_spent_sec if a else None)
        sa.correction = Correction(
            score=g.score,
            criteria_scores=[c.model_dump() for c in g.criteria_scores] if g.criteria_scores else None,
            errors=g.errors or None, feedback=g.feedback, improvement=g.improvement, grader=g.grader,
        )
        attempt.answers.append(sa)
    db.add(attempt)
    db.commit()

    # 3) Progression + recommandations. La tentative est déjà enregistrée : un échec ici ne doit
    #    pas la faire perdre ; on le journalise (la progression sera recalculée à la prochaine tentative).
    try:
        on_attempt_submitted(db, user.id, ex.id)
    except Exception:  # noqa: BLE001
        db.rollback()
        logger.exception("Mise à jour de la progression impossible (tentative %s)", attempt.id)
    return get_attempt_result(db, attempt.id, user.id)


def get_attempt_result(db: Session, attempt_id: uuid.UUID, user_id: uuid.UUID) -> AttemptResult:
    attempt = db.scalar(
        select(Attempt).options(selectinload(Attempt.answers).selectinload(StudentAnswer.correction))
        .where(Attempt.id == attempt_id)
    )
    if attempt is None or attempt.user_id != user_id:
        raise SubmissionError("tentative introuvable")
    ex = _load_exercise(db, attempt.exercise_id, user_id)
    by_question = {sa.question_id: sa for sa in attempt.answers}

    results = []
    for q in ex.questions:
        sa = by_question[q.id]
        c = sa.correction
        is_correct = c.score >= q.max_points if c.grader == GraderType.DETERMINISTIC else c.score >= q.max_points / 2
        results.append(QuestionResult(
            question=_question_with_key(q), answer=sa.answer, score=c.score, max_points=q.max_points,
            is_correct=is_correct,
            criteria_scores=[CriterionScore(**cs) for cs in c.criteria_scores] if c.criteria_scores else None,
            errors=c.errors or [], feedback=c.feedback, improvement=c.improvement, grader=c.grader,
        ))
    max_score = attempt.max_score or 0
    return AttemptResult(
        attempt_id=attempt.id, exercise_id=ex.id, exercise_title=ex.title, submitted_at=attempt.submitted_at,
        total_score=attempt.total_score, max_score=max_score,
        percentage=round(100 * attempt.total_score / max_score, 1) if max_score else 0.0,
        results=results,
    )
