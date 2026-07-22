from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.api.routes.projects import get_project_or_404
from app.core.database import get_db
from app.models.document import Document, DocumentKind
from app.schemas.schemas import DocumentOut

router = APIRouter(prefix="/api/projects/{project_id}/exports", tags=["export"])

_MEDIA_TYPES = {
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".pdf": "application/pdf",
}


@router.get("", response_model=list[DocumentOut])
def list_exports(project_id: int, db: Session = Depends(get_db)) -> list[Document]:
    get_project_or_404(project_id, db)
    return db.query(Document).filter(Document.project_id == project_id).order_by(Document.kind).all()


@router.get("/{kind}/download")
def download_export(project_id: int, kind: DocumentKind, db: Session = Depends(get_db)) -> FileResponse:
    get_project_or_404(project_id, db)
    document = (
        db.query(Document).filter(Document.project_id == project_id, Document.kind == kind).one_or_none()
    )
    if document is None:
        raise HTTPException(status_code=404, detail=f"No '{kind.value}' document has been generated yet.")
    path = Path(document.storage_path)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Generated file is no longer available on disk.")
    media_type = _MEDIA_TYPES.get(path.suffix.lower(), "application/octet-stream")
    return FileResponse(path=str(path), filename=document.filename, media_type=media_type)
