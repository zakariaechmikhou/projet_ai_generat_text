"""Recalcule la progression et les recommandations de tous les étudiants à partir des tentatives.

Utile après une mise à jour du calcul de maîtrise, ou pour les tentatives antérieures à la phase 13.
Usage (backend, venv activé) :  python -m scripts.recompute_progress
"""

from sqlalchemy import select

from app.database.session import SessionLocal
from app.models import Attempt, Exercise
from app.services.progress_service import refresh_recommendations, update_progress


def main() -> None:
    with SessionLocal() as db:
        pairs = db.execute(
            select(Attempt.user_id, Exercise.chapter_id).join(Exercise, Exercise.id == Attempt.exercise_id)
            .where(Attempt.submitted_at.is_not(None)).distinct()
        ).all()
        for user_id, chapter_id in pairs:
            update_progress(db, user_id, chapter_id)
        for user_id in {u for u, _ in pairs}:
            refresh_recommendations(db, user_id)
        db.commit()
    print(f"Progression recalculée : {len(pairs)} couple(s) étudiant/chapitre, {len({u for u, _ in pairs})} étudiant(s).")


if __name__ == "__main__":
    main()
