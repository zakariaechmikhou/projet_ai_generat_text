"""Matières et chapitres (lecture seule pour les étudiants)."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.api.deps import get_current_user, get_db
from app.ai.rag.loader import DATA_DIR, DocumentError, load_document
from app.models import Chapter, Document, Subject, User
from app.schemas.chat import ChapterDetail, ChapterRead, SubjectRead

router = APIRouter(tags=["matières"])


@router.get("/subjects", response_model=list[SubjectRead])
def list_subjects(db: Session = Depends(get_db), _: User = Depends(get_current_user)) -> list[SubjectRead]:
    rows = db.execute(
        select(Subject, func.count(Chapter.id)).outerjoin(Chapter).group_by(Subject.id).order_by(Subject.id)
    ).all()
    return [SubjectRead(id=s.id, slug=s.slug, name=s.name, description=s.description, chapter_count=n)
            for s, n in rows]


@router.get("/subjects/{subject_id}/chapters", response_model=list[ChapterRead])
def list_chapters(subject_id: int, db: Session = Depends(get_db),
                  _: User = Depends(get_current_user)) -> list[ChapterRead]:
    subject = db.scalar(select(Subject).options(selectinload(Subject.chapters).selectinload(Chapter.concepts))
                        .where(Subject.id == subject_id))
    if subject is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="matière introuvable")
    return [ChapterRead(id=c.id, slug=c.slug, title=c.title, position=c.position,
                        concepts=[k.name for k in c.concepts]) for c in subject.chapters]


@router.get("/chapters/{chapter_id}", response_model=ChapterDetail, include_in_schema=True)
def chapter_detail(chapter_id: int, db: Session = Depends(get_db),
                   _: User = Depends(get_current_user)) -> ChapterDetail:
    """Contenu Markdown du cours d'un chapitre (lu depuis data/ grâce au registre `documents`)."""
    chapter = db.scalar(select(Chapter).options(selectinload(Chapter.concepts), selectinload(Chapter.subject))
                        .where(Chapter.id == chapter_id))
    if chapter is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="chapitre introuvable")
    doc_row = db.scalar(select(Document).where(Document.chapter_id == chapter.id).order_by(Document.file_path))
    content, sections, level = None, [], None
    if doc_row is not None:
        try:
            doc = load_document(DATA_DIR / doc_row.file_path)
            content, sections, level = doc.body.strip(), doc.sections, doc.meta.level.value
        except (OSError, DocumentError):
            content = None
    return ChapterDetail(id=chapter.id, slug=chapter.slug, title=chapter.title, position=chapter.position,
                         subject_id=chapter.subject.id, subject_slug=chapter.subject.slug,
                         subject_name=chapter.subject.name, level=level,
                         concepts=[k.name for k in chapter.concepts], sections=sections, content=content)
