from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.routes.projects import get_project_or_404
from app.core.database import get_db
from app.models.citation import Citation, CitationStatus, SourceType
from app.schemas.schemas import CitationOut

router = APIRouter(prefix="/api/projects/{project_id}/citations", tags=["citations"])


class CitationUpdate(BaseModel):
    normalized_text: str | None = None
    status: CitationStatus | None = None
    source_type: SourceType | None = None
    issue_notes: str | None = None


@router.get("", response_model=list[CitationOut])
def list_citations(project_id: int, db: Session = Depends(get_db)) -> list[Citation]:
    get_project_or_404(project_id, db)
    return (
        db.query(Citation)
        .filter(Citation.project_id == project_id)
        .order_by(Citation.order_index)
        .all()
    )


@router.patch("/{citation_id}", response_model=CitationOut)
def update_citation(project_id: int, citation_id: int, payload: CitationUpdate, db: Session = Depends(get_db)) -> Citation:
    get_project_or_404(project_id, db)
    citation = db.get(Citation, citation_id)
    if citation is None or citation.project_id != project_id:
        raise HTTPException(status_code=404, detail="Citation not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(citation, field, value)
    db.add(citation)
    db.commit()
    db.refresh(citation)
    return citation
