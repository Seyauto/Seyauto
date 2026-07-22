from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.routes.projects import get_project_or_404
from app.core.database import get_db
from app.models.finding import Finding, FindingCategory
from app.models.pipeline_run import PipelineRun, PipelineStep
from app.schemas.schemas import FindingOut

router = APIRouter(prefix="/api/projects/{project_id}/formatting", tags=["formatting"])


class FormattingReport(BaseModel):
    summary: str | None
    findings: list[FindingOut]


@router.get("", response_model=FormattingReport)
def get_formatting_report(project_id: int, db: Session = Depends(get_db)) -> FormattingReport:
    get_project_or_404(project_id, db)
    findings = (
        db.query(Finding)
        .filter(Finding.project_id == project_id, Finding.category == FindingCategory.FORMATTING)
        .order_by(Finding.id.asc())
        .all()
    )
    latest_run = (
        db.query(PipelineRun)
        .filter(PipelineRun.project_id == project_id, PipelineRun.step == PipelineStep.OPTIMIZE_FORMATTING)
        .order_by(PipelineRun.id.desc())
        .first()
    )
    return FormattingReport(summary=latest_run.summary if latest_run else None, findings=findings)
