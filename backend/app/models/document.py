import enum
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class DocumentKind(str, enum.Enum):
    ORIGINAL_DRAFT = "original_draft"
    REVISED = "revised"
    SUPERVISOR_READY = "supervisor_ready"
    PRINT_READY = "print_ready"
    EDITING_LOG = "editing_log"
    CITATION_REPORT = "citation_report"
    BIBLIOGRAPHY = "bibliography"
    FORMATTING_REPORT = "formatting_report"
    QA_REPORT = "qa_report"


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"))
    kind: Mapped[DocumentKind] = mapped_column(Enum(DocumentKind))
    filename: Mapped[str] = mapped_column(String(512))
    storage_path: Mapped[str] = mapped_column(String(1024))
    version: Mapped[int] = mapped_column(Integer, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    project: Mapped["Project"] = relationship(back_populates="documents")
