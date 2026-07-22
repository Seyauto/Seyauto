import enum
from datetime import datetime

from sqlalchemy import DateTime, Enum, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Discipline(str, enum.Enum):
    LAW = "law"
    GENERAL = "general"


class CitationStyle(str, enum.Enum):
    CHICAGO = "chicago"
    APA = "apa"
    MLA = "mla"
    OSCOLA = "oscola"


class Language(str, enum.Enum):
    ARABIC = "ar"
    FRENCH = "fr"
    ENGLISH = "en"


class ProjectStatus(str, enum.Enum):
    DRAFT_UPLOADED = "draft_uploaded"
    ANALYZING = "analyzing"
    ANALYZED = "analyzed"
    REVISING = "revising"
    REVISED = "revised"
    VERIFYING_CITATIONS = "verifying_citations"
    OPTIMIZING_FORMAT = "optimizing_format"
    QA_REVIEW = "qa_review"
    COMPLETE = "complete"


class Project(Base):
    __tablename__ = "projects"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255))
    author: Mapped[str | None] = mapped_column(String(255), default=None)
    university: Mapped[str | None] = mapped_column(String(255), default=None)
    discipline: Mapped[Discipline] = mapped_column(Enum(Discipline), default=Discipline.GENERAL)
    citation_style: Mapped[CitationStyle] = mapped_column(Enum(CitationStyle), default=CitationStyle.CHICAGO)
    primary_language: Mapped[Language] = mapped_column(Enum(Language), default=Language.ARABIC)
    status: Mapped[ProjectStatus] = mapped_column(Enum(ProjectStatus), default=ProjectStatus.DRAFT_UPLOADED)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    documents: Mapped[list["Document"]] = relationship(back_populates="project", cascade="all, delete-orphan")
    chapters: Mapped[list["Chapter"]] = relationship(back_populates="project", cascade="all, delete-orphan")
    citations: Mapped[list["Citation"]] = relationship(back_populates="project", cascade="all, delete-orphan")
    findings: Mapped[list["Finding"]] = relationship(back_populates="project", cascade="all, delete-orphan")
    edit_log: Mapped[list["EditLogEntry"]] = relationship(back_populates="project", cascade="all, delete-orphan")
    pipeline_runs: Mapped[list["PipelineRun"]] = relationship(back_populates="project", cascade="all, delete-orphan")
