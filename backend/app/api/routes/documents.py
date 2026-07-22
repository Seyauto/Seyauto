from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.api.routes.projects import get_project_or_404
from app.core.config import get_settings
from app.core.database import get_db
from app.models.chapter import Chapter
from app.models.citation import Citation
from app.models.document import Document, DocumentKind
from app.models.project import ProjectStatus
from app.schemas.schemas import ChapterOut, ChapterSummaryOut, DocumentOut
from app.services import docx_service
from app.services.vector_store import get_vector_store

router = APIRouter(prefix="/api/projects/{project_id}", tags=["documents"])


@router.post("/documents/upload", response_model=DocumentOut, status_code=201)
async def upload_draft(project_id: int, file: UploadFile, db: Session = Depends(get_db)) -> Document:
    project = get_project_or_404(project_id, db)
    if not file.filename.lower().endswith(".docx"):
        raise HTTPException(status_code=400, detail="Only .docx files are supported.")

    settings = get_settings()
    upload_dir = settings.storage_dir / "uploads" / f"project_{project_id}"
    upload_dir.mkdir(parents=True, exist_ok=True)
    dest_path = upload_dir / "original_draft.docx"
    contents = await file.read()
    dest_path.write_bytes(contents)

    extraction = docx_service.extract_structure(dest_path)

    # Re-uploading replaces the previously extracted structure.
    db.query(Chapter).filter(Chapter.project_id == project_id).delete()
    db.query(Citation).filter(Citation.project_id == project_id).delete()
    db.commit()

    chapters: list[Chapter] = []
    for i, extracted in enumerate(extraction.chapters):
        chapter = Chapter(
            project_id=project_id,
            order_index=i,
            level=extracted.level,
            heading=extracted.heading,
            numbering=extracted.numbering,
            original_text=extracted.text,
            word_count=extracted.word_count,
            status="pending",
        )
        db.add(chapter)
        chapters.append(chapter)
    db.commit()
    for chapter in chapters:
        db.refresh(chapter)

    for i, extracted in enumerate(extraction.citations):
        db.add(
            Citation(
                project_id=project_id,
                raw_text=extracted.raw_text,
                source_type=extracted.source_type,
                order_index=i,
            )
        )
    db.commit()

    vector_store = get_vector_store()
    vector_store.index_chapters(project_id, [(c.id, c.original_text) for c in chapters])

    document = Document(
        project_id=project_id,
        kind=DocumentKind.ORIGINAL_DRAFT,
        filename=file.filename,
        storage_path=str(dest_path),
        version=1,
    )
    db.add(document)
    project.status = ProjectStatus.DRAFT_UPLOADED
    db.add(project)
    db.commit()
    db.refresh(document)
    return document


@router.get("/chapters", response_model=list[ChapterSummaryOut])
def list_chapters(project_id: int, db: Session = Depends(get_db)) -> list[Chapter]:
    get_project_or_404(project_id, db)
    return db.query(Chapter).filter(Chapter.project_id == project_id).order_by(Chapter.order_index).all()


@router.get("/chapters/{chapter_id}", response_model=ChapterOut)
def get_chapter(project_id: int, chapter_id: int, db: Session = Depends(get_db)) -> Chapter:
    get_project_or_404(project_id, db)
    chapter = db.get(Chapter, chapter_id)
    if chapter is None or chapter.project_id != project_id:
        raise HTTPException(status_code=404, detail="Chapter not found")
    return chapter
