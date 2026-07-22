"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { api } from "@/lib/api";
import type { CitationStyle, Discipline, Language, Project } from "@/lib/types";

const STATUS_LABELS: Record<string, string> = {
  draft_uploaded: "Draft Uploaded",
  analyzing: "Analyzing",
  analyzed: "Analyzed",
  revising: "Revising",
  revised: "Revised",
  verifying_citations: "Verifying Citations",
  optimizing_format: "Optimizing Format",
  qa_review: "QA Review",
  complete: "Complete",
};

export default function ProjectOverviewPage() {
  const [projects, setProjects] = useState<Project[] | null>(null);
  const [showForm, setShowForm] = useState(false);
  const [error, setError] = useState<string | null>(null);

  function refresh() {
    api.listProjects().then(setProjects).catch((e) => setError(String(e)));
  }

  useEffect(refresh, []);

  return (
    <div className="container">
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 20 }}>
        <div>
          <h1 style={{ marginBottom: 4 }}>Project Overview</h1>
          <p className="muted">
            Upload a thesis draft and let the AI academic team analyze, revise, verify citations, and
            produce a submission-ready document.
          </p>
        </div>
        <button className="btn" onClick={() => setShowForm((s) => !s)}>
          {showForm ? "Cancel" : "+ New Project"}
        </button>
      </div>

      {error && (
        <div className="card" style={{ borderColor: "#fecaca", background: "#fef2f2" }}>
          Could not reach the ATIP backend at the configured API URL: {error}
        </div>
      )}

      {showForm && (
        <NewProjectForm
          onCreated={(p) => {
            setShowForm(false);
            refresh();
            window.location.href = `/projects/${p.id}`;
          }}
        />
      )}

      <div className="grid grid-2">
        {projects?.length === 0 && (
          <div className="card empty-state">No projects yet. Create one to get started.</div>
        )}
        {projects?.map((p) => (
          <Link key={p.id} href={`/projects/${p.id}`} className="card" style={{ display: "block", color: "inherit" }}>
            <h3 style={{ marginBottom: 6 }}>{p.name}</h3>
            <p className="small muted" style={{ margin: "0 0 10px" }}>
              {p.author ?? "Unknown author"} {p.university ? `· ${p.university}` : ""}
            </p>
            <span className={`badge ${p.status === "complete" ? "complete" : "pending"}`}>
              {STATUS_LABELS[p.status] ?? p.status}
            </span>{" "}
            <span className="badge">{p.discipline}</span>{" "}
            <span className="badge">{p.citation_style.toUpperCase()}</span>{" "}
            <span className="badge">{p.primary_language.toUpperCase()}</span>
          </Link>
        ))}
      </div>
    </div>
  );
}

function NewProjectForm({ onCreated }: { onCreated: (p: Project) => void }) {
  const [name, setName] = useState("");
  const [author, setAuthor] = useState("");
  const [university, setUniversity] = useState("");
  const [discipline, setDiscipline] = useState<Discipline>("general");
  const [citationStyle, setCitationStyle] = useState<CitationStyle>("chicago");
  const [primaryLanguage, setPrimaryLanguage] = useState<Language>("ar");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      const project = await api.createProject({
        name,
        author: author || null,
        university: university || null,
        discipline,
        citation_style: citationStyle,
        primary_language: primaryLanguage,
      });
      onCreated(project);
    } catch (e) {
      setError(String(e));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <form className="card" onSubmit={submit}>
      <h2>New Thesis Project</h2>
      <div className="grid grid-2">
        <div className="field">
          <label>Thesis title</label>
          <input required value={name} onChange={(e) => setName(e.target.value)} placeholder="e.g. أثر القانون المدني..." />
        </div>
        <div className="field">
          <label>Author</label>
          <input value={author} onChange={(e) => setAuthor(e.target.value)} />
        </div>
        <div className="field">
          <label>University</label>
          <input value={university} onChange={(e) => setUniversity(e.target.value)} />
        </div>
        <div className="field">
          <label>Discipline</label>
          <select value={discipline} onChange={(e) => setDiscipline(e.target.value as Discipline)}>
            <option value="general">General</option>
            <option value="law">Law</option>
          </select>
        </div>
        <div className="field">
          <label>Citation style</label>
          <select value={citationStyle} onChange={(e) => setCitationStyle(e.target.value as CitationStyle)}>
            <option value="chicago">Chicago Notes-Bibliography</option>
            <option value="apa">APA</option>
            <option value="mla">MLA</option>
            <option value="oscola">OSCOLA</option>
          </select>
        </div>
        <div className="field">
          <label>Primary language</label>
          <select value={primaryLanguage} onChange={(e) => setPrimaryLanguage(e.target.value as Language)}>
            <option value="ar">Arabic</option>
            <option value="fr">French</option>
            <option value="en">English</option>
          </select>
        </div>
      </div>
      {error && <p style={{ color: "var(--danger)" }}>{error}</p>}
      <button className="btn" disabled={submitting} type="submit">
        {submitting ? "Creating..." : "Create Project"}
      </button>
    </form>
  );
}
