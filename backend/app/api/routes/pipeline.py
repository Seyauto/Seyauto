from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.routes.projects import get_project_or_404
from app.core.database import get_db
from app.models.finding import Finding, FindingStage
from app.models.pipeline_run import PipelineRun
from app.schemas.schemas import FindingOut, PipelineRunOut, PipelineRunRequest, ProjectStatusOut
from app.services.pipeline.orchestrator import PipelineOrchestrator

router = APIRouter(prefix="/api/projects/{project_id}", tags=["pipeline"])


@router.post("/pipeline/run", response_model=list[PipelineRunOut])
def run_pipeline(project_id: int, payload: PipelineRunRequest, db: Session = Depends(get_db)) -> list[PipelineRun]:
    project = get_project_or_404(project_id, db)
    orchestrator = PipelineOrchestrator(db)
    try:
        return orchestrator.run_steps(project, steps=payload.steps)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=f"Pipeline step failed: {exc}") from exc


@router.get("/pipeline/status", response_model=ProjectStatusOut)
def pipeline_status(project_id: int, db: Session = Depends(get_db)) -> ProjectStatusOut:
    project = get_project_or_404(project_id, db)
    runs = (
        db.query(PipelineRun)
        .filter(PipelineRun.project_id == project_id)
        .order_by(PipelineRun.id.asc())
        .all()
    )
    return ProjectStatusOut(project=project, runs=runs)


@router.get("/findings", response_model=list[FindingOut])
def list_findings(
    project_id: int,
    stage: FindingStage | None = None,
    resolved: bool | None = None,
    db: Session = Depends(get_db),
) -> list[Finding]:
    get_project_or_404(project_id, db)
    query = db.query(Finding).filter(Finding.project_id == project_id)
    if stage is not None:
        query = query.filter(Finding.stage == stage)
    if resolved is not None:
        query = query.filter(Finding.resolved == resolved)
    return query.order_by(Finding.id.asc()).all()


@router.post("/findings/{finding_id}/resolve", response_model=FindingOut)
def resolve_finding(project_id: int, finding_id: int, db: Session = Depends(get_db)) -> Finding:
    get_project_or_404(project_id, db)
    finding = db.get(Finding, finding_id)
    if finding is None or finding.project_id != project_id:
        raise HTTPException(status_code=404, detail="Finding not found")
    finding.resolved = True
    db.add(finding)
    db.commit()
    db.refresh(finding)
    return finding
