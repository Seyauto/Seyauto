"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { api } from "@/lib/api";
import { PIPELINE_STEPS, type PipelineStep, type ProjectStatusResponse } from "@/lib/types";

export default function ProjectOverviewTab() {
  const { id } = useParams<{ id: string }>();
  const projectId = Number(id);
  const [status, setStatus] = useState<ProjectStatusResponse | null>(null);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);

  function refresh() {
    api.getPipelineStatus(projectId).then(setStatus).catch((e) => setError(String(e)));
  }

  useEffect(refresh, [projectId]);

  async function runFullPipeline() {
    setRunning(true);
    setError(null);
    try {
      await api.runPipeline(projectId);
      refresh();
    } catch (e) {
      setError(String(e));
    } finally {
      setRunning(false);
    }
  }

  if (!status) return <p className="muted">Loading...</p>;
  const { project, runs } = status;
  const latestRunByStep = new Map<PipelineStep, ProjectStatusResponse["runs"][number]>(
    runs.map((r) => [r.step, r] as const)
  );

  return (
    <div>
      <div className="card">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start" }}>
          <div>
            <h2 style={{ marginBottom: 4 }}>{project.name}</h2>
            <p className="muted small">
              {project.author ?? "Unknown author"} {project.university ? `· ${project.university}` : ""}
            </p>
            <span className="badge">{project.discipline}</span>{" "}
            <span className="badge">{project.citation_style.toUpperCase()}</span>{" "}
            <span className="badge">{project.primary_language.toUpperCase()}</span>{" "}
            <span className={`badge ${project.status === "complete" ? "complete" : "pending"}`}>{project.status}</span>
          </div>
          <button className="btn" onClick={runFullPipeline} disabled={running}>
            {running ? "Running full pipeline..." : "▶ Run Full AI Pipeline"}
          </button>
        </div>
        {error && <p style={{ color: "var(--danger)" }}>{error}</p>}
        <p className="small muted" style={{ marginTop: 10 }}>
          Runs the complete ten-step academic team workflow: diagnostic analysis, chapter-by-chapter
          language revision, methodology review, legal analysis (law theses), critical thinking,
          structure &amp; numbering, citation verification, formatting, final document production, and
          quality assurance.
        </p>
      </div>

      <div className="card">
        <h3>Workflow Progress</h3>
        <ul className="step-list">
          {PIPELINE_STEPS.map(({ step, label }) => {
            const run = latestRunByStep.get(step);
            return (
              <li key={step}>
                <span>{label}</span>
                <span className={`badge ${run?.status ?? "pending"}`}>{run?.status ?? "not run"}</span>
              </li>
            );
          })}
        </ul>
      </div>
    </div>
  );
}
