from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class EditLogEntry(Base):
    """Records a single AI edit for full transparency/auditability."""

    __tablename__ = "edit_log_entries"

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"))
    chapter_id: Mapped[int | None] = mapped_column(ForeignKey("chapters.id"), default=None)

    agent_name: Mapped[str] = mapped_column(String(128))
    change_type: Mapped[str] = mapped_column(String(64))  # e.g. language, structure, methodology, citation
    before_excerpt: Mapped[str] = mapped_column(Text)
    after_excerpt: Mapped[str] = mapped_column(Text)
    rationale: Mapped[str] = mapped_column(Text)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    project: Mapped["Project"] = relationship(back_populates="edit_log")
