from tests.factories import build_sample_thesis_docx


def _create_project(client, **overrides):
    payload = {
        "name": "Sample Thesis",
        "author": "Test Author",
        "university": "Test University",
        "discipline": "law",
        "citation_style": "oscola",
        "primary_language": "ar",
    }
    payload.update(overrides)
    resp = client.post("/api/projects", json=payload)
    assert resp.status_code == 201, resp.text
    return resp.json()


def _upload_draft(client, project_id, tmp_path):
    docx_path = build_sample_thesis_docx(tmp_path / "draft.docx")
    with open(docx_path, "rb") as fh:
        resp = client.post(
            f"/api/projects/{project_id}/documents/upload",
            files={"file": ("draft.docx", fh, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
        )
    assert resp.status_code == 201, resp.text
    return resp.json()


def test_create_project(client):
    project = _create_project(client)
    assert project["status"] == "draft_uploaded" or project["status"] == "draft_uploaded"
    assert project["discipline"] == "law"


def test_upload_extracts_chapters_and_citations(client, tmp_path):
    project = _create_project(client)
    _upload_draft(client, project["id"], tmp_path)

    chapters = client.get(f"/api/projects/{project['id']}/chapters").json()
    assert len(chapters) >= 3
    headings = [c["heading"] for c in chapters]
    assert "Chapter 1: Introduction" in headings

    citations = client.get(f"/api/projects/{project['id']}/citations").json()
    assert len(citations) >= 3


def test_full_pipeline_run_produces_all_exports(client, tmp_path):
    project = _create_project(client)
    _upload_draft(client, project["id"], tmp_path)

    resp = client.post(f"/api/projects/{project['id']}/pipeline/run", json={})
    assert resp.status_code == 200, resp.text
    runs = resp.json()
    assert len(runs) == 10
    assert all(r["status"] == "complete" for r in runs)

    status = client.get(f"/api/projects/{project['id']}/pipeline/status").json()
    assert status["project"]["status"] == "complete"

    findings = client.get(f"/api/projects/{project['id']}/findings").json()
    assert isinstance(findings, list)

    quality = client.get(f"/api/projects/{project['id']}/quality").json()
    assert "ready_for_submission" in quality

    formatting = client.get(f"/api/projects/{project['id']}/formatting").json()
    assert "findings" in formatting

    exports = client.get(f"/api/projects/{project['id']}/exports").json()
    kinds = {e["kind"] for e in exports}
    expected = {
        "revised",
        "supervisor_ready",
        "editing_log",
        "citation_report",
        "bibliography",
        "formatting_report",
        "qa_report",
    }
    assert expected.issubset(kinds)

    download = client.get(f"/api/projects/{project['id']}/exports/revised/download")
    assert download.status_code == 200
    assert download.headers["content-type"].startswith("application/vnd.openxmlformats")


def test_pipeline_partial_steps(client, tmp_path):
    project = _create_project(client, discipline="general")
    _upload_draft(client, project["id"], tmp_path)

    resp = client.post(f"/api/projects/{project['id']}/pipeline/run", json={"steps": ["analyze"]})
    assert resp.status_code == 200
    runs = resp.json()
    assert len(runs) == 1
    assert runs[0]["step"] == "analyze"

    status = client.get(f"/api/projects/{project['id']}/pipeline/status").json()
    assert status["project"]["status"] == "analyzed"


def test_non_law_project_skips_legal_agent(client, tmp_path):
    project = _create_project(client, discipline="general")
    _upload_draft(client, project["id"], tmp_path)

    resp = client.post(
        f"/api/projects/{project['id']}/pipeline/run",
        json={"steps": ["enhance_legal_analysis"]},
    )
    assert resp.status_code == 200
    run = resp.json()[0]
    assert "Skipped" in run["summary"]
