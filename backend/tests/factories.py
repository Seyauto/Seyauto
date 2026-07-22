from pathlib import Path

import docx


def build_sample_thesis_docx(path: Path) -> Path:
    document = docx.Document()
    document.add_heading("Chapter 1: Introduction", level=1)
    document.add_paragraph(
        "This introductory chapter frames the research problem. Prior scholarship "
        "(Smith, 2020) has addressed related questions, but a gap remains regarding "
        "art. 5 of the relevant statute."
    )
    document.add_heading("Research Methodology", level=2)
    document.add_paragraph(
        "This section states the research questions, objectives and hypotheses, and "
        "describes the methodology used to collect and analyze data, per (Doe, 2019)."
    )
    document.add_heading("Chapter 2: Legal Analysis", level=1)
    document.add_paragraph(
        "Smith v Jones illustrates the doctrinal tension at the heart of this thesis. "
        "See also [1] for further discussion of the comparative framework."
    )
    document.save(str(path))
    return path
