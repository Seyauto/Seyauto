# ATIP — Academic Thesis Intelligence Platform

An AI-powered academic writing platform that transforms an initial thesis draft into a
professionally structured, publication-quality academic document — while preserving the
author's research intent and complying with university standards.

The system acts as a multidisciplinary academic team: a senior professor, thesis
supervisor, academic editor, legal researcher, language specialist, methodology expert,
citation specialist, formatting expert, proofreader and QA reviewer, implemented as nine
cooperating AI agents orchestrated through a ten-step workflow.

## Architecture

```
seyauto/
├── backend/     FastAPI service: agents, document processing, RAG, exports
└── frontend/    Next.js dashboard
```

### Technology stack

| Layer               | Technology                                             |
|---------------------|---------------------------------------------------------|
| Frontend            | Next.js (App Router) + TypeScript                        |
| Backend             | Python + FastAPI                                         |
| Database            | PostgreSQL (SQLAlchemy ORM; SQLite fallback for local dev)|
| Vector store (RAG)  | ChromaDB, with an in-process lexical fallback              |
| Document processing | python-docx, LibreOffice (docx → PDF for print-ready output) |
| AI                  | Anthropic Claude, via a thin agent framework (RAG-grounded) |

### AI agent pipeline

Nine specialist agents run through a ten-step workflow, orchestrated by
`app/services/pipeline/orchestrator.py`:

1. **Document Analysis Agent** — structural diagnostic report (missing sections, weak
   arguments, duplication, citation gaps, formatting issues).
2. **Academic Language Editor** — rewrites each section in formal academic prose
   (grammar, coherence, terminology, transitions), grounded in the author's own text via
   retrieval-augmented context so it never invents facts.
3. **Research Methodology Agent** — checks research questions, objectives, hypotheses,
   methodology and analytical framework for logical consistency.
4. **Legal Research Enhancement Agent** — for law theses only: flags where comparative
   legislation, jurisprudence or doctrine could strengthen the argument. It never
   fabricates a statute or case citation — only points to what should be researched.
5. **Critical Thinking Agent** — flags missing counterarguments, weak comparative
   analysis, and undiscussed limitations.
6. **Structure Optimization Agent** — reviews heading hierarchy and cross-references,
   and deterministically recomputes chapter/section numbering.
7. **Citation and Reference Agent** — verifies/standardizes citations already present in
   the text against the project's citation style (Chicago, APA, MLA, OSCOLA) and compiles
   the bibliography. Citations are never invented; unverified ones are clearly flagged.
8. **Formatting Agent** — checks heading consistency, empty sections, duplicate
   headings, and produces formatting guidance for submission.
9. **Final version production** — generates the revised thesis, a supervisor-review copy
   (with an appended reviewer-notes section), a print-ready PDF, the editing log, the
   citation report, the bibliography, and the formatting report — all as real `.docx`
   files with an automatic table of contents and page numbers.
10. **Quality Assurance Agent** — final validation pass and submission-readiness report.

Every agent call site supplies both a real LLM prompt and a deterministic mock
response, so the whole pipeline runs (and is unit-tested) without an API key by setting
`MOCK_LLM=true`.

## Getting started

### Option A: Docker Compose (recommended)

```bash
cp backend/.env.example backend/.env   # optionally set ANTHROPIC_API_KEY
docker compose up --build
```

- Backend: http://localhost:8000 (docs at `/docs`)
- Frontend: http://localhost:3000

### Option B: run services manually

**Backend**

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # DATABASE_URL defaults to a local sqlite file if unset
uvicorn app.main:app --reload
```

**Frontend**

```bash
cd frontend
npm install
cp .env.example .env.local
npm run dev
```

### Running tests

```bash
cd backend
source .venv/bin/activate
pytest
```

Tests run entirely in mock LLM mode against an isolated sqlite database, so no network
access or API key is required.

## Dashboard

The frontend exposes one project workspace per thesis, with tabs matching the platform's
dashboard sections: **Project Overview**, **Upload Documents**, **Chapter Navigator**,
**AI Review**, **Citation Manager**, **Formatting Checker**, **Quality Dashboard**, and
**Export Center**.

## Quality principles

- The author's intellectual contribution and argument are preserved; agents edit and
  strengthen, they do not replace.
- No agent invents a citation, statute, case, or source. AI-suggested additions are
  always distinguished from verified references already present in the draft.
- Citation and bibliography generation is grounded strictly in text extracted from the
  uploaded draft.
- Multilingual sources (Arabic, French, English) are supported throughout.
