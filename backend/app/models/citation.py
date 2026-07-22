import enum
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class SourceType(str, enum.Enum):
    LEGISLATION = "legislation"
    CASE_LAW = "case_law"
    SCHOLARLY = "scholarly"
    OTHER = "other"


class CitationStatus(str, enum.Enum):
    VERIFIED = "verified"
    UNVERIFIED = "unverified"
    INCONSISTENT = "inconsistent"
    MISSING = "missing"


class Citation(Base):
    """A citation/footnote extracted from the draft. Never invented by the AI."""

    __tablename__ = "citations"

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"))
    chapter_id: Mapped[int | None] = mapped_column(ForeignKey("chapters.id"), default=None)

    raw_text: Mapped[str] = mapped_column(Text)
    normalized_text: Mapped[str | None] = mapped_column(Text, default=None)
    source_type: Mapped[SourceType] = mapped_column(Enum(SourceType), default=SourceType.OTHER)
    status: Mapped[CitationStatus] = mapped_column(Enum(CitationStatus), default=CitationStatus.UNVERIFIED)
    is_ai_suggested: Mapped[bool] = mapped_column(Boolean, default=False)
    issue_notes: Mapped[str | None] = mapped_column(Text, default=None)
    order_index: Mapped[int] = mapped_column(Integer, default=0)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    project: Mapped["Project"] = relationship(back_populates="citations")
