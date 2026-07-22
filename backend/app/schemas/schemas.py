from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.chapter import Chapter as ChapterModel
from app.models.citation import CitationStatus, SourceType
from app.models.document import DocumentKind
from app.models.finding import FindingCategory, FindingSeverity, FindingStage
from app.models.pipeline_run import PipelineStep, RunStatus
from app.models.project import CitationStyle, Discipline, Language, ProjectStatus


class ProjectCreate(BaseModel):
    name: str
    author: str | None = None
    university: str | None = None
    discipline: Discipline = Discipline.GENERAL
    citation_style: CitationStyle = CitationStyle.CHICAGO
    primary_language: Language = Language.ARABIC


class ProjectOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    author: str | None
    university: str | None
    discipline: Discipline
    citation_style: CitationStyle
    primary_language: Language
    status: ProjectStatus
    created_at: datetime
    updated_at: datetime


class ChapterOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    order_index: int
    level: int
    heading: str
    numbering: str | None
    original_text: str
    revised_text: str | None
    word_count: int
    status: str


class ChapterSummaryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    order_index: int
    level: int
    heading: str
    numbering: str | None
    word_count: int
    status: str


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    kind: DocumentKind
    filename: str
    version: int
    created_at: datetime


class CitationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    chapter_id: int | None
    raw_text: str
    normalized_text: str | None
    source_type: SourceType
    status: CitationStatus
    is_ai_suggested: bool
    issue_notes: str | None


class FindingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    chapter_id: int | None
    stage: FindingStage
    agent_name: str
    category: FindingCategory
    severity: FindingSeverity
    description: str
    suggestion: str | None
    resolved: bool


class EditLogEntryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    chapter_id: int | None
    agent_name: str
    change_type: str
    before_excerpt: str
    after_excerpt: str
    rationale: str
    created_at: datetime


class PipelineRunOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    step: PipelineStep
    status: RunStatus
    summary: str | None
    error: str | None
    started_at: datetime | None
    finished_at: datetime | None


class PipelineRunRequest(BaseModel):
    steps: list[PipelineStep] | None = None  # None = run full workflow


class ProjectStatusOut(BaseModel):
    project: ProjectOut
    runs: list[PipelineRunOut]


def chapter_to_out(chapter: ChapterModel) -> ChapterOut:
    return ChapterOut.model_validate(chapter)
