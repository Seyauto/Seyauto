"""python-docx based parsing and generation of Word documents."""
from __future__ import annotations

import re
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

import docx
from docx import Document as DocxDocument
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt

_HEADING_LEVEL_RE = re.compile(r"heading\s*(\d+)", re.IGNORECASE)
_NUMBERING_RE = re.compile(r"^\s*((?:\d+\.)+\d*|\d+)[\s.\-:]")

# Heuristic patterns for inline citation detection (kept intentionally
# conservative: this only *extracts* text the author already wrote, it
# never invents references).
_CITATION_PATTERNS = [
    ("case_law", re.compile(r"\[\d{4}\]\s*[A-Z]{2,}[A-Za-z ]*\d+")),  # OSCOLA-style neutral citation
    ("case_law", re.compile(r"\b[A-Z][a-zA-Z.'-]+\s+v\.?\s+[A-Z][a-zA-Z.'-]+")),  # X v Y
    ("legislation", re.compile(r"\b(?:art(?:icle)?s?\.?|المادة)\s*\d+", re.IGNORECASE)),
    ("scholarly", re.compile(r"\([A-Za-z؀-ۿ][^()]{0,60},?\s*\d{4}\)")),  # (Author, 2020)
    ("scholarly", re.compile(r"\[\d{1,3}\]")),  # [12] footnote-style marker
]


@dataclass
class ExtractedChapter:
    level: int
    heading: str
    numbering: str | None
    text: str
    word_count: int


@dataclass
class ExtractedCitation:
    raw_text: str
    source_type: str


@dataclass
class ExtractionResult:
    chapters: list[ExtractedChapter] = field(default_factory=list)
    citations: list[ExtractedCitation] = field(default_factory=list)


def _heading_level(style_name: str) -> int | None:
    if style_name.lower() in ("title",):
        return 1
    match = _HEADING_LEVEL_RE.match(style_name or "")
    if match:
        return min(int(match.group(1)), 3)
    return None


def _guess_numbering(heading_text: str) -> str | None:
    match = _NUMBERING_RE.match(heading_text)
    return match.group(1) if match else None


def extract_citations(text: str) -> list[ExtractedCitation]:
    found: list[ExtractedCitation] = []
    seen: set[str] = set()
    for source_type, pattern in _CITATION_PATTERNS:
        for m in pattern.finditer(text):
            raw = m.group(0).strip()
            if raw and raw not in seen:
                seen.add(raw)
                found.append(ExtractedCitation(raw_text=raw, source_type=source_type))
    return found


def extract_structure(path: Path) -> ExtractionResult:
    document = docx.Document(str(path))
    result = ExtractionResult()
    current: ExtractedChapter | None = None
    buffer: list[str] = []

    def flush() -> None:
        nonlocal current, buffer
        if current is not None:
            text = "\n".join(buffer).strip()
            current.text = text
            current.word_count = len(text.split())
            result.chapters.append(current)
            result.citations.extend(extract_citations(text))
        buffer = []

    for para in document.paragraphs:
        text = para.text.strip()
        if not text:
            continue
        style_name = para.style.name if para.style else "Normal"
        level = _heading_level(style_name)
        if level:
            flush()
            current = ExtractedChapter(
                level=level,
                heading=text,
                numbering=_guess_numbering(text),
                text="",
                word_count=0,
            )
        else:
            if current is None:
                current = ExtractedChapter(level=1, heading="Introduction", numbering=None, text="", word_count=0)
            buffer.append(text)
    flush()
    return result


def _add_page_number_field(paragraph) -> None:
    run = paragraph.add_run()
    fld_char_begin = OxmlElement("w:fldChar")
    fld_char_begin.set(qn("w:fldCharType"), "begin")
    instr_text = OxmlElement("w:instrText")
    instr_text.set(qn("xml:space"), "preserve")
    instr_text.text = "PAGE"
    fld_char_end = OxmlElement("w:fldChar")
    fld_char_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_char_begin)
    run._r.append(instr_text)
    run._r.append(fld_char_end)


def _add_toc_field(document: DocxDocument) -> None:
    paragraph = document.add_paragraph()
    run = paragraph.add_run()
    fld_char_begin = OxmlElement("w:fldChar")
    fld_char_begin.set(qn("w:fldCharType"), "begin")
    instr_text = OxmlElement("w:instrText")
    instr_text.set(qn("xml:space"), "preserve")
    instr_text.text = 'TOC \\o "1-3" \\h \\z \\u'
    fld_char_separate = OxmlElement("w:fldChar")
    fld_char_separate.set(qn("w:fldCharType"), "separate")
    fld_char_end = OxmlElement("w:fldChar")
    fld_char_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_char_begin)
    run._r.append(instr_text)
    run._r.append(fld_char_separate)
    run._r.append(fld_char_end)


def build_thesis_docx(
    *,
    title: str,
    author: str | None,
    university: str | None,
    chapters: list[dict],
    output_path: Path,
    include_toc: bool = True,
) -> Path:
    """chapters: list of {level, heading, numbering, text}."""
    document = DocxDocument()

    title_paragraph = document.add_paragraph()
    title_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title_run = title_paragraph.add_run(title)
    title_run.bold = True
    title_run.font.size = Pt(20)

    if author:
        p = document.add_paragraph(author)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if university:
        p = document.add_paragraph(university)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    document.add_page_break()

    if include_toc:
        document.add_heading("Table of Contents", level=1)
        _add_toc_field(document)
        document.add_page_break()

    section = document.sections[0]
    footer_paragraph = section.footer.paragraphs[0]
    footer_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _add_page_number_field(footer_paragraph)

    for chapter in chapters:
        heading_text = chapter["heading"]
        if chapter.get("numbering"):
            heading_text = f"{chapter['numbering']} {heading_text}"
        document.add_heading(heading_text, level=min(chapter.get("level", 1), 3))
        for paragraph_text in (chapter.get("text") or "").split("\n"):
            if paragraph_text.strip():
                document.add_paragraph(paragraph_text.strip())

    output_path.parent.mkdir(parents=True, exist_ok=True)
    document.save(str(output_path))
    return output_path


def build_report_docx(*, title: str, sections: list[tuple[str, str]], output_path: Path) -> Path:
    document = DocxDocument()
    heading = document.add_heading(title, level=0)
    heading.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for section_title, body in sections:
        document.add_heading(section_title, level=1)
        for line in body.split("\n"):
            if line.strip():
                document.add_paragraph(line.strip())
    output_path.parent.mkdir(parents=True, exist_ok=True)
    document.save(str(output_path))
    return output_path


def convert_to_pdf(docx_path: Path, output_dir: Path) -> Path | None:
    """Best-effort docx -> pdf conversion via LibreOffice, for the print-ready export."""
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if not soffice:
        return None
    output_dir.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [soffice, "--headless", "--convert-to", "pdf", "--outdir", str(output_dir), str(docx_path)],
        check=True,
        capture_output=True,
        timeout=120,
    )
    pdf_path = output_dir / (docx_path.stem + ".pdf")
    return pdf_path if pdf_path.exists() else None
