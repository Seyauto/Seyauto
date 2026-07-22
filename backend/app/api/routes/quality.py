from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.routes.projects import get_project_or_404
from app.core.database import get_db
from app.models.citation import Citation, CitationStatus
from app.models.finding import Finding, FindingStage
from app.models.pipeline_run import PipelineRun, PipelineStep
from app.schemas.schemas import FindingOut

router = APIRouter(prefix="/api/projects/{project_id}/quality", tags=["quality"])


class QualityReport(BaseModel):
    summary: str | None
    ready_for_submission: bool
    open_findings_count: int
    unverified_citations_count: int
    findings: list[FindingOut]


@router.get("", response_model=QualityReport)
def get_quality_report(project_id: int, db: Session = Depends(get_db)) -> QualityReport:
    get_project_or_404(project_id, db)
    findings = (
        db.query(Finding)
        .filter(Finding.project_id == project_id, Finding.stage == FindingStage.QA)
        .order_by(Finding.id.asc())
        .all()
    )
    latest_run = (
        db.query(PipelineRun)
        .filter(PipelineRun.project_id == project_id, PipelineRun.step == PipelineStep.QUALITY_ASSURANCE)
        .order_by(PipelineRun.id.desc())
        .first()
    )
    open_findings_count = (
        db.query(Finding).filter(Finding.project_id == project_id, Finding.resolved.is_(False)).count()
    )
    unverified_citations_count = (
        db.query(Citation)
        .filter(Citation.project_id == project_id, Citation.status != CitationStatus.VERIFIED)
        .count()
    )
    return QualityReport(
        summary=latest_run.summary if latest_run else None,
        ready_for_submission=open_findings_count == 0 and unverified_citations_count == 0,
        open_findings_count=open_findings_count,
        unverified_citations_count=unverified_citations_count,
        findings=findings,
    )
