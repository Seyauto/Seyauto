import enum
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class FindingCategory(str, enum.Enum):
    STRUCTURE = "structure"
    ARGUMENT = "argument"
    CITATION = "citation"
    FORMATTING = "formatting"
    LANGUAGE = "language"
    METHODOLOGY = "methodology"
    DUPLICATION = "duplication"
    NUMBERING = "numbering"
    CROSS_REFERENCE = "cross_reference"
    OTHER = "other"


class FindingSeverity(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class FindingStage(str, enum.Enum):
    DIAGNOSTIC = "diagnostic"  # produced by initial Document Analysis Agent
    QA = "qa"  # produced by final Quality Assurance Agent


class Finding(Base):
    """A diagnostic or QA finding produced by an agent."""

    __tablename__ = "findings"

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"))
    chapter_id: Mapped[int | None] = mapped_column(ForeignKey("chapters.id"), default=None)

    stage: Mapped[FindingStage] = mapped_column(Enum(FindingStage), default=FindingStage.DIAGNOSTIC)
    agent_name: Mapped[str] = mapped_column(String(128))
    category: Mapped[FindingCategory] = mapped_column(Enum(FindingCategory), default=FindingCategory.OTHER)
    severity: Mapped[FindingSeverity] = mapped_column(Enum(FindingSeverity), default=FindingSeverity.MEDIUM)
    description: Mapped[str] = mapped_column(Text)
    suggestion: Mapped[str | None] = mapped_column(Text, default=None)
    resolved: Mapped[bool] = mapped_column(default=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    project: Mapped["Project"] = relationship(back_populates="findings")
