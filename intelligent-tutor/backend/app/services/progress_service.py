"""Suivi de progression : maîtrise par chapitre, difficultés par notion, recommandations.

MAÎTRISE (règle explicite, phase 13 ; la phase 14 la comparera à un modèle de ML)
Pour un étudiant et un chapitre, on prend toutes ses réponses dans l'ordre chronologique.
Chaque réponse vaut r = score / points max (entre 0 et 1).
1. Moyenne mobile exponentielle (EWMA) : m ← (1 − α)·m + α·r, avec α = 0,3.
   Les réponses récentes comptent davantage : l'étudiant progresse.
2. Facteur de confiance : c = n / (n + 2), n = nombre de réponses.
   Une seule bonne réponse ne prouve pas la maîtrise (n = 1 → c = 0,33).
3. Maîtrise = c × m.
Statut : ≥ 0,70 maîtrisé ; ≥ 0,40 en cours ; < 0,40 à retravailler ; aucune réponse : non commencé.
"""

import uuid
from collections import defaultdict
from datetime import UTC, datetime

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.ai.ml.mastery_model import get_mastery_model
from app.models import (
    Attempt,
    Chapter,
    Concept,
    Correction,
    Exercise,
    Progress,
    Question,
    Recommendation,
    StudentAnswer,
    Subject,
)
from app.models.enums import GraderType, RecommendationSource
from app.schemas.progress import (
    ChapterProgress,
    ChapterStatus,
    ConceptStat,
    ProgressOverview,
    RecommendationRead,
    ScorePoint,
    SubjectProgress,
)

EWMA_ALPHA = 0.3
CONFIDENCE_K = 2
MASTERED, IN_PROGRESS = 0.70, 0.40
WEAK_CONCEPT_RATE, WEAK_CONCEPT_MIN_ANSWERS = 0.5, 2
MAX_RECOMMENDATIONS = 5


# ---------------------------------------------------------------- calculs purs

def compute_mastery(ratios: list[float]) -> float | None:
    """Maîtrise ∈ [0, 1] à partir des scores relatifs, du plus ancien au plus récent."""
    if not ratios:
        return None
    m = ratios[0]
    for r in ratios[1:]:
        m = (1 - EWMA_ALPHA) * m + EWMA_ALPHA * r
    confidence = len(ratios) / (len(ratios) + CONFIDENCE_K)
    return round(confidence * m, 3)


def status_for(mastery: float | None) -> ChapterStatus:
    if mastery is None:
        return "non_commence"
    if mastery >= MASTERED:
        return "maitrise"
    return "en_cours" if mastery >= IN_PROGRESS else "a_retravailler"


def level_for_mastery(mastery: float | None) -> str | None:
    """Niveau d'explication du chat déduit de la maîtrise (None = pas de donnée)."""
    if mastery is None:
        return None
    if mastery >= MASTERED:
        return "avance"
    return "intermediaire" if mastery >= IN_PROGRESS else "debutant"


def _is_correct(grader: GraderType, score: float, max_points: float) -> bool:
    return score >= max_points if grader == GraderType.DETERMINISTIC else score >= max_points / 2


# ---------------------------------------------------------------- lecture des réponses

def _answers(db: Session, user_id: uuid.UUID, chapter_id: int | None = None):
    """Réponses corrigées de l'étudiant : (chapter_id, attempt, question, correction, concept_name)."""
    q = (
        select(Exercise.chapter_id, Attempt, Question, Correction, Concept.name)
        .join(StudentAnswer, StudentAnswer.attempt_id == Attempt.id)
        .join(Correction, Correction.student_answer_id == StudentAnswer.id)
        .join(Question, Question.id == StudentAnswer.question_id)
        .join(Exercise, Exercise.id == Attempt.exercise_id)
        .outerjoin(Concept, Concept.id == Question.concept_id)
        .where(Attempt.user_id == user_id, Attempt.submitted_at.is_not(None))
        .order_by(Attempt.submitted_at, Question.position)
    )
    if chapter_id is not None:
        q = q.where(Exercise.chapter_id == chapter_id)
    return db.execute(q).all()


def _concept_stats(rows) -> list[ConceptStat]:
    per: dict[str, list[float]] = defaultdict(list)
    for _, _, question, correction, concept in rows:
        if concept:
            per[concept].append(correction.score / question.max_points)
    return sorted(
        (ConceptStat(concept=c, answers=len(v), success_rate=round(sum(v) / len(v), 3)) for c, v in per.items()),
        key=lambda s: s.success_rate,
    )


# ---------------------------------------------------------------- mise à jour (après chaque tentative)

def update_progress(db: Session, user_id: uuid.UUID, chapter_id: int) -> Progress:
    """Recalcule entièrement la ligne `progress` (étudiant, chapitre) à partir des réponses enregistrées."""
    rows = _answers(db, user_id, chapter_id)
    ratios = [c.score / q.max_points for _, _, q, c, _ in rows]
    attempts = {a.id: a for _, a, _, _, _ in rows}
    percentages = [100 * a.total_score / a.max_score for a in attempts.values() if a.max_score]

    progress = db.scalar(select(Progress).where(Progress.user_id == user_id, Progress.chapter_id == chapter_id))
    if progress is None:
        progress = Progress(user_id=user_id, chapter_id=chapter_id)
        db.add(progress)
    progress.exercises_done = len({a.exercise_id for a in attempts.values()})
    progress.correct_answers = sum(_is_correct(c.grader, c.score, q.max_points) for _, _, q, c, _ in rows)
    progress.avg_score = round(sum(percentages) / len(percentages), 1) if percentages else 0
    progress.mastery_score = compute_mastery(ratios)
    progress.updated_at = datetime.now(UTC)
    db.flush()
    return progress


def refresh_recommendations(db: Session, user_id: uuid.UUID) -> None:
    """Remplace les recommandations automatiques non traitées par des recommandations à jour (règles)."""
    db.execute(delete(Recommendation).where(
        Recommendation.user_id == user_id, Recommendation.is_done.is_(False),
        Recommendation.source == RecommendationSource.RULES,
    ))
    # Tous les chapitres, y compris non commencés (nécessaire pour proposer le chapitre suivant)
    chapters = get_chapters_progress(db, user_id, only_started=False)
    recs: list[Recommendation] = []

    # 1) Notions en difficulté (les plus faibles d'abord)
    weak = sorted(
        ((ch, c) for ch in chapters for c in ch.weak_concepts),
        key=lambda pair: pair[1].success_rate,
    )
    for ch, c in weak:
        concept_id = db.scalar(select(Concept.id).where(Concept.chapter_id == ch.chapter_id, Concept.name == c.concept))
        recs.append(Recommendation(
            user_id=user_id, chapter_id=ch.chapter_id, concept_id=concept_id, source=RecommendationSource.RULES,
            reason=f"Notion « {c.concept} » : {round(100 * c.success_rate)} % de réussite sur {c.answers} réponses. "
                   f"Relis la partie du cours correspondante puis refais un exercice.",
        ))
    # 2) Chapitres à retravailler
    for ch in sorted((c for c in chapters if c.status == "a_retravailler"), key=lambda c: c.mastery or 0):
        if not any(r.chapter_id == ch.chapter_id for r in recs):
            recs.append(Recommendation(
                user_id=user_id, chapter_id=ch.chapter_id, source=RecommendationSource.RULES,
                reason=f"Chapitre « {ch.chapter_title} » à retravailler (maîtrise {round(100 * (ch.mastery or 0))} %). "
                       f"Commence par un exercice facile.",
            ))
    # 3) Chapitre maîtrisé → chapitre suivant de la même matière, s'il n'est pas commencé
    by_subject: dict[str, list[ChapterProgress]] = defaultdict(list)
    for ch in chapters:
        by_subject[ch.subject_slug].append(ch)
    for ch in chapters:
        if ch.status == "maitrise":
            nxt = next((c for c in sorted(by_subject[ch.subject_slug], key=lambda c: c.position)
                        if c.position > ch.position and c.status == "non_commence"), None)
            if nxt and not any(r.chapter_id == nxt.chapter_id for r in recs):
                recs.append(Recommendation(
                    user_id=user_id, chapter_id=nxt.chapter_id, source=RecommendationSource.RULES,
                    reason=f"Tu maîtrises « {ch.chapter_title} » : passe au chapitre suivant, « {nxt.chapter_title} ».",
                ))
    db.add_all(recs[:MAX_RECOMMENDATIONS])
    db.flush()


def on_attempt_submitted(db: Session, user_id: uuid.UUID, exercise_id: uuid.UUID) -> None:
    """Appelé après l'enregistrement d'une tentative : progression du chapitre + recommandations."""
    chapter_id = db.scalar(select(Exercise.chapter_id).where(Exercise.id == exercise_id))
    update_progress(db, user_id, chapter_id)
    refresh_recommendations(db, user_id)
    db.commit()


# ---------------------------------------------------------------- lecture (API)

def get_chapters_progress(db: Session, user_id: uuid.UUID, only_started: bool = True) -> list[ChapterProgress]:
    rows = _answers(db, user_id)
    by_chapter = defaultdict(list)
    for row in rows:
        by_chapter[row[0]].append(row)
    progress = {p.chapter_id: p for p in db.scalars(select(Progress).where(Progress.user_id == user_id))}
    chapters = db.execute(select(Chapter, Subject).join(Subject).order_by(Subject.id, Chapter.position)).all()
    ml = _ml_predictions(rows, by_chapter)

    result = []
    for ch, subj in chapters:
        p = progress.get(ch.id)
        if only_started and p is None:
            continue
        ch_rows = by_chapter.get(ch.id, [])
        concepts = _concept_stats(ch_rows)
        mastery = p.mastery_score if p else None
        result.append(ChapterProgress(
            chapter_id=ch.id, chapter_slug=ch.slug, chapter_title=ch.title, subject_slug=subj.slug,
            subject_name=subj.name, position=ch.position, status=status_for(mastery), mastery=mastery,
            exercises_done=p.exercises_done if p else 0, answers=len(ch_rows),
            correct_answers=p.correct_answers if p else 0,
            avg_score=p.avg_score if p and p.exercises_done else None,
            weak_concepts=[c for c in concepts if c.success_rate < WEAK_CONCEPT_RATE and c.answers >= WEAK_CONCEPT_MIN_ANSWERS],
            updated_at=p.updated_at if p else None,
            ml_success_probability=ml.get(ch.id),
        ))
    return result


def _ml_predictions(rows, by_chapter) -> dict[int, float]:
    """P(réussite de la prochaine réponse) par chapitre commencé, avec le modèle de la phase 14.

    Le modèle a été entraîné au niveau d'une compétence ASSISTments ; on l'applique au niveau du
    chapitre (historique binaire juste/faux), et à l'historique global de l'étudiant.
    """
    model = get_mastery_model()
    if model is None or not rows:
        return {}
    as_binary = lambda rs: [int(_is_correct(c.grader, c.score, q.max_points)) for _, _, q, c, _ in rs]  # noqa: E731
    user_history = as_binary(rows)
    chapter_ids = list(by_chapter)
    probs = model.predict_many([(as_binary(by_chapter[cid]), user_history) for cid in chapter_ids])
    return dict(zip(chapter_ids, probs))


def get_subjects_progress(db: Session, user_id: uuid.UUID) -> list[SubjectProgress]:
    started = get_chapters_progress(db, user_id)
    subjects = db.execute(select(Subject, Chapter.id).join(Chapter).order_by(Subject.id)).all()
    totals: dict[int, int] = defaultdict(int)
    info: dict[int, Subject] = {}
    for s, _ in subjects:
        totals[s.id] += 1
        info[s.id] = s
    out = []
    for sid, s in info.items():
        mine = [c for c in started if c.subject_slug == s.slug]
        masteries = [c.mastery for c in mine if c.mastery is not None]
        out.append(SubjectProgress(
            subject_id=sid, subject_slug=s.slug, subject_name=s.name, chapters_total=totals[sid],
            chapters_started=len(mine), chapters_mastered=sum(c.status == "maitrise" for c in mine),
            mastery=round(sum(masteries) / len(masteries), 3) if masteries else None,
        ))
    return out


def get_overview(db: Session, user_id: uuid.UUID, timeline_size: int = 20) -> ProgressOverview:
    chapters = get_chapters_progress(db, user_id)
    attempts = db.execute(
        select(Attempt, Exercise.title, Chapter.title)
        .join(Exercise, Exercise.id == Attempt.exercise_id).join(Chapter, Chapter.id == Exercise.chapter_id)
        .where(Attempt.user_id == user_id, Attempt.submitted_at.is_not(None), Attempt.max_score > 0)
        .order_by(Attempt.submitted_at)
    ).all()
    percentages = [100 * a.total_score / a.max_score for a, _, _ in attempts]
    return ProgressOverview(
        exercises_done=len({a.exercise_id for a, _, _ in attempts}),
        attempts=len(attempts),
        answers=sum(c.answers for c in chapters),
        average_score=round(sum(percentages) / len(percentages), 1) if percentages else None,
        chapters_started=len(chapters),
        chapters_mastered=sum(c.status == "maitrise" for c in chapters),
        subjects=get_subjects_progress(db, user_id),
        timeline=[ScorePoint(attempt_id=a.id, submitted_at=a.submitted_at, percentage=round(p, 1),
                             exercise_title=et, chapter_title=ct)
                  for (a, et, ct), p in list(zip(attempts, percentages))[-timeline_size:]],
        to_improve=sorted([c for c in chapters if c.status in ("a_retravailler", "en_cours")], key=lambda c: c.mastery or 0),
        mastered=[c for c in chapters if c.status == "maitrise"],
    )


def get_recommendations(db: Session, user_id: uuid.UUID, include_done: bool = False) -> list[RecommendationRead]:
    q = (select(Recommendation, Chapter, Subject.slug, Concept.name)
         .join(Chapter, Chapter.id == Recommendation.chapter_id).join(Subject, Subject.id == Chapter.subject_id)
         .outerjoin(Concept, Concept.id == Recommendation.concept_id)
         .where(Recommendation.user_id == user_id).order_by(Recommendation.created_at))
    if not include_done:
        q = q.where(Recommendation.is_done.is_(False))
    return [RecommendationRead(id=r.id, chapter_id=ch.id, chapter_slug=ch.slug, chapter_title=ch.title,
                               subject_slug=subj, concept=concept, reason=r.reason, source=r.source.value,
                               is_done=r.is_done, created_at=r.created_at)
            for r, ch, subj, concept in db.execute(q).all()]


def mark_recommendation_done(db: Session, user_id: uuid.UUID, recommendation_id: uuid.UUID) -> None:
    rec = db.get(Recommendation, recommendation_id)
    if rec is None or rec.user_id != user_id:
        raise ValueError("recommandation introuvable")
    rec.is_done = True
    db.commit()


def suggested_level(db: Session, user_id: uuid.UUID, subject: str | None, chapter: str | None) -> str | None:
    """Niveau d'explication pour le chat : maîtrise du chapitre, sinon moyenne de la matière."""
    if not subject and not chapter:
        return None
    q = select(Progress.mastery_score).join(Chapter, Chapter.id == Progress.chapter_id).join(Subject)
    q = q.where(Progress.user_id == user_id, Progress.mastery_score.is_not(None))
    if chapter:
        q = q.where(Chapter.slug == chapter)
    if subject:
        q = q.where(Subject.slug == subject)
    values = list(db.scalars(q))
    return level_for_mastery(sum(values) / len(values)) if values else None
