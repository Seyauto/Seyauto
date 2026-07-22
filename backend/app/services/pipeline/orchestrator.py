"""Coordinates the ten-step ATIP workflow across all specialist agents."""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import case
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.chapter import Chapter
from app.models.citation import Citation, CitationStatus, SourceType
from app.models.document import Document, DocumentKind
from app.models.edit_log import EditLogEntry
from app.models.finding import Finding, FindingCategory, FindingSeverity, FindingStage
from app.models.pipeline_run import PipelineRun, PipelineStep, RunStatus
from app.models.project import Discipline, Project, ProjectStatus
from app.services import docx_service
from app.services.pipeline.base_agent import AgentResult
from app.services.pipeline.citation_agent import CitationReferenceAgent
from app.services.pipeline.critical_thinking_agent import CriticalThinkingAgent
from app.services.pipeline.document_analysis_agent import DocumentAnalysisAgent
from app.services.pipeline.formatting_agent import FormattingAgent
from app.services.pipeline.language_editor_agent import AcademicLanguageEditorAgent
from app.services.pipeline.legal_research_agent import LegalResearchEnhancementAgent
from app.services.pipeline.methodology_agent import ResearchMethodologyAgent
from app.services.pipeline.qa_agent import QualityAssuranceAgent
from app.services.pipeline.structure_agent import StructureOptimizationAgent
from app.services.vector_store import get_vector_store

STEP_ORDER: list[PipelineStep] = [
    PipelineStep.ANALYZE,
    PipelineStep.REVISE_LANGUAGE,
    PipelineStep.STRENGTHEN_METHODOLOGY,
    PipelineStep.ENHANCE_LEGAL_ANALYSIS,
    PipelineStep.SHARPEN_CRITICAL_THINKING,
    PipelineStep.OPTIMIZE_STRUCTURE,
    PipelineStep.VERIFY_CITATIONS,
    PipelineStep.OPTIMIZE_FORMATTING,
    PipelineStep.PRODUCE_FINAL_VERSIONS,
    PipelineStep.QUALITY_ASSURANCE,
]

_STEP_STATUS: dict[PipelineStep, ProjectStatus] = {
    PipelineStep.ANALYZE: ProjectStatus.ANALYZED,
    PipelineStep.REVISE_LANGUAGE: ProjectStatus.REVISED,
    PipelineStep.VERIFY_CITATIONS: ProjectStatus.VERIFYING_CITATIONS,
    PipelineStep.OPTIMIZE_FORMATTING: ProjectStatus.OPTIMIZING_FORMAT,
    PipelineStep.PRODUCE_FINAL_VERSIONS: ProjectStatus.QA_REVIEW,
    PipelineStep.QUALITY_ASSURANCE: ProjectStatus.COMPLETE,
}


def _now():
    return datetime.now(timezone.utc)


class PipelineOrchestrator:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.vector_store = get_vector_store()
        self.settings = get_settings()

    # -- public API ---------------------------------------------------
    def run_steps(self, project: Project, steps: list[PipelineStep] | None = None) -> list[PipelineRun]:
        steps = steps or STEP_ORDER
        runs: list[PipelineRun] = []
        for step in steps:
            run = self._start_run(project, step)
            try:
                summary = self._execute_step(project, step)
            except Exception as exc:  # noqa: BLE001 - persist failure and re-raise
                run.status = RunStatus.FAILED
                run.error = str(exc)
                run.finished_at = _now()
                self.db.commit()
                runs.append(run)
                raise
            run.status = RunStatus.COMPLETE
            run.summary = summary
            run.finished_at = _now()
            if step in _STEP_STATUS:
                project.status = _STEP_STATUS[step]
            self.db.add(project)
            self.db.commit()
            self.db.refresh(run)
            runs.append(run)
        return runs

    # -- internals ------------------------------------------------------
    def _start_run(self, project: Project, step: PipelineStep) -> PipelineRun:
        run = PipelineRun(project_id=project.id, step=step, status=RunStatus.RUNNING, started_at=_now())
        self.db.add(run)
        self.db.commit()
        self.db.refresh(run)
        return run

    def _chapters(self, project: Project) -> list[Chapter]:
        return (
            self.db.query(Chapter)
            .filter(Chapter.project_id == project.id)
            .order_by(Chapter.order_index)
            .all()
        )

    def _citations(self, project: Project) -> list[Citation]:
        return (
            self.db.query(Citation)
            .filter(Citation.project_id == project.id)
            .order_by(Citation.order_index)
            .all()
        )

    def _replace_agent_findings(self, project: Project, agent_name: str, stage: FindingStage, result: AgentResult) -> None:
        self.db.query(Finding).filter(
            Finding.project_id == project.id, Finding.agent_name == agent_name
        ).delete()
        for payload in result.findings:
            self.db.add(
                Finding(
                    project_id=project.id,
                    chapter_id=payload.chapter_id,
                    stage=stage,
                    agent_name=agent_name,
                    category=FindingCategory(payload.category),
                    severity=FindingSeverity(payload.severity),
                    description=payload.description,
                    suggestion=payload.suggestion,
                )
            )
        self.db.commit()

    def _save_document(self, project: Project, kind: DocumentKind, path: Path) -> Document:
        existing = (
            self.db.query(Document)
            .filter(Document.project_id == project.id, Document.kind == kind)
            .one_or_none()
        )
        if existing:
            existing.filename = path.name
            existing.storage_path = str(path)
            existing.version += 1
            self.db.add(existing)
            self.db.commit()
            return existing
        doc = Document(project_id=project.id, kind=kind, filename=path.name, storage_path=str(path), version=1)
        self.db.add(doc)
        self.db.commit()
        self.db.refresh(doc)
        return doc

    def _export_dir(self, project: Project) -> Path:
        return self.settings.storage_dir / "exports" / f"project_{project.id}"

    # -- step implementations -------------------------------------------
    def _execute_step(self, project: Project, step: PipelineStep) -> str:
        chapters = self._chapters(project)
        handler = getattr(self, f"_step_{step.value}")
        return handler(project, chapters)

    def _step_analyze(self, project: Project, chapters: list[Chapter]) -> str:
        citations = self._citations(project)
        agent = DocumentAnalysisAgent()
        result = agent.run(project=project, chapters=chapters, citation_count=len(citations))
        self._replace_agent_findings(project, agent.name, FindingStage.DIAGNOSTIC, result)
        return result.summary

    def _step_revise_language(self, project: Project, chapters: list[Chapter]) -> str:
        agent = AcademicLanguageEditorAgent()
        self.db.query(EditLogEntry).filter(
            EditLogEntry.project_id == project.id, EditLogEntry.agent_name == agent.name
        ).delete()
        findings_by_chapter: dict[int, list[str]] = {}
        for f in self.db.query(Finding).filter(Finding.project_id == project.id).all():
            if f.chapter_id:
                findings_by_chapter.setdefault(f.chapter_id, []).append(f.description)

        revised_count = 0
        for chapter in chapters:
            context = self.vector_store.relevant_context(
                project.id, f"{chapter.heading} {chapter.original_text[:300]}", top_k=3
            )
            context = [c for c in context if c.strip() != (chapter.original_text or "").strip()][:2]
            result = agent.run(
                project=project,
                chapter=chapter,
                related_findings=findings_by_chapter.get(chapter.id, []),
                context_passages=context,
            )
            chapter.revised_text = result.revised_chapter_text.get(chapter.id, chapter.original_text)
            chapter.status = "revised"
            self.db.add(chapter)
            for edit in result.edits:
                self.db.add(
                    EditLogEntry(
                        project_id=project.id,
                        chapter_id=edit.chapter_id,
                        agent_name=agent.name,
                        change_type=edit.change_type,
                        before_excerpt=edit.before_excerpt,
                        after_excerpt=edit.after_excerpt,
                        rationale=edit.rationale,
                    )
                )
            revised_count += 1
        self.db.commit()
        return f"Revised academic language for {revised_count} section(s)."

    def _step_strengthen_methodology(self, project: Project, chapters: list[Chapter]) -> str:
        agent = ResearchMethodologyAgent()
        result = agent.run(project=project, chapters=chapters)
        self._replace_agent_findings(project, agent.name, FindingStage.DIAGNOSTIC, result)
        return result.summary or "Methodology review complete."

    def _step_enhance_legal_analysis(self, project: Project, chapters: list[Chapter]) -> str:
        agent = LegalResearchEnhancementAgent()
        self.db.query(Finding).filter(
            Finding.project_id == project.id, Finding.agent_name == agent.name
        ).delete()
        if project.discipline != Discipline.LAW:
            self.db.commit()
            return "Skipped: project discipline is not law."

        citations_by_chapter: dict[int, list[str]] = {}
        for c in self._citations(project):
            if c.chapter_id:
                citations_by_chapter.setdefault(c.chapter_id, []).append(c.raw_text)

        for chapter in chapters:
            result = agent.run(
                project=project, chapter=chapter, existing_citations=citations_by_chapter.get(chapter.id, [])
            )
            for payload in result.findings:
                self.db.add(
                    Finding(
                        project_id=project.id,
                        chapter_id=payload.chapter_id,
                        stage=FindingStage.DIAGNOSTIC,
                        agent_name=agent.name,
                        category=FindingCategory(payload.category),
                        severity=FindingSeverity(payload.severity),
                        description=payload.description,
                        suggestion=payload.suggestion,
                    )
                )
        self.db.commit()
        return f"Legal analysis review complete for {len(chapters)} section(s)."

    def _step_sharpen_critical_thinking(self, project: Project, chapters: list[Chapter]) -> str:
        agent = CriticalThinkingAgent()
        self.db.query(Finding).filter(
            Finding.project_id == project.id, Finding.agent_name == agent.name
        ).delete()
        for chapter in chapters:
            result = agent.run(project=project, chapter=chapter)
            for payload in result.findings:
                self.db.add(
                    Finding(
                        project_id=project.id,
                        chapter_id=payload.chapter_id,
                        stage=FindingStage.DIAGNOSTIC,
                        agent_name=agent.name,
                        category=FindingCategory(payload.category),
                        severity=FindingSeverity(payload.severity),
                        description=payload.description,
                        suggestion=payload.suggestion,
                    )
                )
        self.db.commit()
        return f"Critical-thinking review complete for {len(chapters)} section(s)."

    def _step_optimize_structure(self, project: Project, chapters: list[Chapter]) -> str:
        agent = StructureOptimizationAgent()
        result = agent.run(project=project, chapters=chapters)
        self._replace_agent_findings(project, agent.name, FindingStage.DIAGNOSTIC, result)
        numbering: dict[int, str] = result.extra.get("numbering", {})
        for chapter in chapters:
            if chapter.id in numbering:
                chapter.numbering = numbering[chapter.id]
                self.db.add(chapter)
        self.db.commit()
        return result.summary or "Structure and numbering review complete."

    def _step_verify_citations(self, project: Project, chapters: list[Chapter]) -> str:
        citations = self._citations(project)
        agent = CitationReferenceAgent()
        result = agent.run(project=project, raw_citations=[c.raw_text for c in citations])
        self._replace_agent_findings(project, agent.name, FindingStage.DIAGNOSTIC, result)

        for entry in result.extra.get("citations", []):
            idx = entry.get("index")
            if not isinstance(idx, int) or not (0 <= idx < len(citations)):
                continue
            citation = citations[idx]
            citation.normalized_text = entry.get("normalized_text") or citation.raw_text
            try:
                citation.source_type = SourceType(entry.get("source_type", citation.source_type.value))
            except ValueError:
                pass
            try:
                citation.status = CitationStatus(entry.get("status", citation.status.value))
            except ValueError:
                pass
            citation.issue_notes = entry.get("issue_notes")
            self.db.add(citation)
        self.db.commit()
        return result.summary or f"Verified {len(citations)} citation(s)."

    def _step_optimize_formatting(self, project: Project, chapters: list[Chapter]) -> str:
        agent = FormattingAgent()
        result = agent.run(project=project, chapters=chapters)
        self._replace_agent_findings(project, agent.name, FindingStage.DIAGNOSTIC, result)
        return result.summary or "Formatting review complete."

    def _step_produce_final_versions(self, project: Project, chapters: list[Chapter]) -> str:
        export_dir = self._export_dir(project)
        chapters_payload = [
            {
                "level": c.level,
                "heading": c.heading,
                "numbering": c.numbering,
                "text": c.revised_text or c.original_text,
            }
            for c in chapters
        ]

        revised_path = docx_service.build_thesis_docx(
            title=project.name,
            author=project.author,
            university=project.university,
            chapters=chapters_payload,
            output_path=export_dir / "revised_thesis.docx",
        )
        self._save_document(project, DocumentKind.REVISED, revised_path)

        severity_rank = case(
            (Finding.severity == FindingSeverity.HIGH, 0),
            (Finding.severity == FindingSeverity.MEDIUM, 1),
            else_=2,
        )
        open_findings = (
            self.db.query(Finding)
            .filter(Finding.project_id == project.id, Finding.resolved.is_(False))
            .order_by(severity_rank)
            .limit(30)
            .all()
        )
        reviewer_notes = "\n".join(
            f"- [{f.severity.value.upper()}] ({f.agent_name}) {f.description}"
            + (f" Suggestion: {f.suggestion}" if f.suggestion else "")
            for f in open_findings
        ) or "No open findings."
        supervisor_payload = chapters_payload + [
            {"level": 1, "heading": "Reviewer Notes for Supervisor", "numbering": None, "text": reviewer_notes}
        ]
        supervisor_path = docx_service.build_thesis_docx(
            title=f"{project.name} (Supervisor Review Copy)",
            author=project.author,
            university=project.university,
            chapters=supervisor_payload,
            output_path=export_dir / "supervisor_ready.docx",
        )
        self._save_document(project, DocumentKind.SUPERVISOR_READY, supervisor_path)

        pdf_path = docx_service.convert_to_pdf(revised_path, export_dir)
        if pdf_path:
            self._save_document(project, DocumentKind.PRINT_READY, pdf_path)

        edit_log_entries = (
            self.db.query(EditLogEntry).filter(EditLogEntry.project_id == project.id).all()
        )
        by_chapter: dict[int | None, list[EditLogEntry]] = {}
        for e in edit_log_entries:
            by_chapter.setdefault(e.chapter_id, []).append(e)
        editing_log_sections = [
            (
                next((c.heading for c in chapters if c.id == chapter_id), "General"),
                "\n".join(
                    f"[{e.agent_name}] {e.rationale}\nBefore: {e.before_excerpt}\nAfter: {e.after_excerpt}"
                    for e in entries
                ),
            )
            for chapter_id, entries in by_chapter.items()
        ] or [("Editing Log", "No edits recorded.")]
        editing_log_path = docx_service.build_report_docx(
            title="Editing Log", sections=editing_log_sections, output_path=export_dir / "editing_log.docx"
        )
        self._save_document(project, DocumentKind.EDITING_LOG, editing_log_path)

        citations = self._citations(project)
        citation_report_sections = [
            (
                "Citation Consistency Report",
                "\n".join(
                    f"- [{c.status.value}] ({c.source_type.value}) {c.normalized_text or c.raw_text}"
                    + (f" -- {c.issue_notes}" if c.issue_notes else "")
                    for c in citations
                )
                or "No citations detected.",
            )
        ]
        citation_report_path = docx_service.build_report_docx(
            title="Citation Consistency Report",
            sections=citation_report_sections,
            output_path=export_dir / "citation_report.docx",
        )
        self._save_document(project, DocumentKind.CITATION_REPORT, citation_report_path)

        bibliography_entries = sorted({(c.normalized_text or c.raw_text) for c in citations})
        bibliography_path = docx_service.build_report_docx(
            title="Bibliography",
            sections=[("Sources", "\n".join(bibliography_entries) or "No sources detected.")],
            output_path=export_dir / "bibliography.docx",
        )
        self._save_document(project, DocumentKind.BIBLIOGRAPHY, bibliography_path)

        formatting_findings = (
            self.db.query(Finding)
            .filter(Finding.project_id == project.id, Finding.category == FindingCategory.FORMATTING)
            .all()
        )
        formatting_run = (
            self.db.query(PipelineRun)
            .filter(PipelineRun.project_id == project.id, PipelineRun.step == PipelineStep.OPTIMIZE_FORMATTING)
            .order_by(PipelineRun.id.desc())
            .first()
        )
        formatting_report_path = docx_service.build_report_docx(
            title="Formatting Validation Report",
            sections=[
                ("Summary", formatting_run.summary if formatting_run else "Not yet run."),
                (
                    "Findings",
                    "\n".join(f"- {f.description}" for f in formatting_findings) or "No formatting issues found.",
                ),
            ],
            output_path=export_dir / "formatting_report.docx",
        )
        self._save_document(project, DocumentKind.FORMATTING_REPORT, formatting_report_path)

        return "Produced revised thesis, supervisor-ready, print-ready, editing log, citation report, bibliography and formatting report."

    def _step_quality_assurance(self, project: Project, chapters: list[Chapter]) -> str:
        agent = QualityAssuranceAgent()
        open_findings = (
            self.db.query(Finding).filter(Finding.project_id == project.id, Finding.resolved.is_(False)).count()
        )
        unverified_citations = (
            self.db.query(Citation)
            .filter(Citation.project_id == project.id, Citation.status != CitationStatus.VERIFIED)
            .count()
        )
        result = agent.run(
            project=project,
            chapters=chapters,
            open_findings_count=open_findings,
            unverified_citations_count=unverified_citations,
        )
        self._replace_agent_findings(project, agent.name, FindingStage.QA, result)

        export_dir = self._export_dir(project)
        ready = result.extra.get("ready_for_submission", False)
        qa_report_path = docx_service.build_report_docx(
            title="Quality Assurance Report",
            sections=[
                ("Summary", result.summary),
                ("Ready for submission", "Yes" if ready else "No"),
                (
                    "Outstanding items",
                    "\n".join(f"- {f.description}" for f in result.findings) or "None.",
                ),
            ],
            output_path=export_dir / "qa_report.docx",
        )
        self._save_document(project, DocumentKind.QA_REPORT, qa_report_path)
        return result.summary
