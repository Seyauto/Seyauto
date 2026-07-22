from app.services import docx_service
from tests.factories import build_sample_thesis_docx


def test_extract_structure(tmp_path):
    path = build_sample_thesis_docx(tmp_path / "draft.docx")
    result = docx_service.extract_structure(path)

    assert len(result.chapters) == 3
    assert result.chapters[0].heading == "Chapter 1: Introduction"
    assert result.chapters[0].level == 1
    assert result.chapters[1].heading == "Research Methodology"
    assert result.chapters[1].level == 2
    assert result.chapters[0].word_count > 0

    raw_citations = {c.raw_text for c in result.citations}
    assert any("Smith" in c for c in raw_citations)
    assert any("art. 5" in c for c in raw_citations)


def test_build_thesis_docx_roundtrip(tmp_path):
    output_path = docx_service.build_thesis_docx(
        title="Test Thesis",
        author="Author",
        university="University",
        chapters=[{"level": 1, "heading": "Intro", "numbering": "1", "text": "Body text."}],
        output_path=tmp_path / "out.docx",
    )
    assert output_path.exists()

    import docx as docx_lib

    document = docx_lib.Document(str(output_path))
    text = "\n".join(p.text for p in document.paragraphs)
    assert "Test Thesis" in text
    assert "Intro" in text
    assert "Body text." in text
