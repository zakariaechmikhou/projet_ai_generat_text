"""Remplit la base avec les données de référence (rôles, matières, chapitres, notions).

Les notions (concepts) sont lues dans l'en-tête des cours Markdown de data/.
Idempotent : peut être relancé sans créer de doublons ; met à jour les libellés modifiés.
Une notion retirée d'un cours n'est PAS supprimée (des questions peuvent y être liées).

Usage (depuis le dossier backend, venv activé, après `alembic upgrade head`) :
    python -m scripts.seed
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.rag.loader import load_all_documents
from app.database.session import SessionLocal
from app.models import Chapter, Concept, Role, Subject
from app.models.enums import RoleName
from scripts.seed_data import ROLES, SUBJECTS


def seed_concepts(db: Session) -> int:
    """Crée ou met à jour les notions déclarées dans les cours. Retourne le nombre créé."""
    created = 0
    for doc in load_all_documents():
        chapter = db.scalar(
            select(Chapter)
            .join(Subject)
            .where(Subject.slug == doc.meta.subject, Chapter.slug == doc.meta.chapter)
        )
        if chapter is None:  # signalé par validate_docs ; on ignore ici
            continue
        for c in doc.meta.concepts:
            concept = db.scalar(
                select(Concept).where(Concept.chapter_id == chapter.id, Concept.name == c.name)
            )
            if concept is None:
                db.add(Concept(chapter_id=chapter.id, name=c.name, description=c.description))
                created += 1
            else:
                concept.description = c.description
    db.flush()
    return created


def seed(db: Session) -> dict[str, int]:
    """Insère ou met à jour les données de référence. Retourne des compteurs."""
    created = {"roles": 0, "subjects": 0, "chapters": 0, "concepts": 0}

    for name, description in ROLES.items():
        role = db.scalar(select(Role).where(Role.name == RoleName(name)))
        if role is None:
            db.add(Role(name=RoleName(name), description=description))
            created["roles"] += 1
        else:
            role.description = description

    for slug, (name, description, chapters) in SUBJECTS.items():
        subject = db.scalar(select(Subject).where(Subject.slug == slug))
        if subject is None:
            subject = Subject(slug=slug, name=name, description=description)
            db.add(subject)
            db.flush()  # obtient subject.id pour les chapitres
            created["subjects"] += 1
        else:
            subject.name, subject.description = name, description

        for position, (ch_slug, title) in enumerate(chapters, start=1):
            chapter = db.scalar(
                select(Chapter).where(Chapter.subject_id == subject.id, Chapter.slug == ch_slug)
            )
            if chapter is None:
                db.add(Chapter(subject_id=subject.id, slug=ch_slug, title=title, position=position))
                created["chapters"] += 1
            else:
                chapter.title, chapter.position = title, position

    db.flush()
    created["concepts"] = seed_concepts(db)
    return created


def main() -> None:
    with SessionLocal() as db:
        created = seed(db)
        db.commit()
        n_subjects = len(db.scalars(select(Subject)).all())
        n_chapters = len(db.scalars(select(Chapter)).all())
        n_concepts = len(db.scalars(select(Concept)).all())
    print(f"Créés : {created}")
    print(f"Total en base : {n_subjects} matières, {n_chapters} chapitres, {n_concepts} notions")


if __name__ == "__main__":
    main()
