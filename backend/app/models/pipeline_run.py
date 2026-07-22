import enum
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class PipelineStep(str, enum.Enum):
    ANALYZE = "analyze"
    REVISE_LANGUAGE = "revise_language"
    STRENGTHEN_METHODOLOGY = "strengthen_methodology"
    ENHANCE_LEGAL_ANALYSIS = "enhance_legal_analysis"
    SHARPEN_CRITICAL_THINKING = "sharpen_critical_thinking"
    OPTIMIZE_STRUCTURE = "optimize_structure"
    VERIFY_CITATIONS = "verify_citations"
    OPTIMIZE_FORMATTING = "optimize_formatting"
    PRODUCE_FINAL_VERSIONS = "produce_final_versions"
    QUALITY_ASSURANCE = "quality_assurance"


class RunStatus(str, enum.Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETE = "complete"
    FAILED = "failed"


class PipelineRun(Base):
    __tablename__ = "pipeline_runs"

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"))

    step: Mapped[PipelineStep] = mapped_column(Enum(PipelineStep))
    status: Mapped[RunStatus] = mapped_column(Enum(RunStatus), default=RunStatus.PENDING)
    summary: Mapped[str | None] = mapped_column(Text, default=None)
    error: Mapped[str | None] = mapped_column(Text, default=None)

    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    project: Mapped["Project"] = relationship(back_populates="pipeline_runs")
