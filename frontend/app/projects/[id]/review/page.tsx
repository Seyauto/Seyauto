"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { api } from "@/lib/api";
import { PIPELINE_STEPS, type Finding, type PipelineStep } from "@/lib/types";

export default function AiReviewPage() {
  const { id } = useParams<{ id: string }>();
  const projectId = Number(id);
  const [findings, setFindings] = useState<Finding[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [runningStep, setRunningStep] = useState<PipelineStep | null>(null);

  function refresh() {
    api.listFindings(projectId).then(setFindings).catch((e) => setError(String(e)));
  }

  useEffect(refresh, [projectId]);

  async function runStep(step: PipelineStep) {
    setRunningStep(step);
    setError(null);
    try {
      await api.runPipeline(projectId, [step]);
      refresh();
    } catch (e) {
      setError(String(e));
    } finally {
      setRunningStep(null);
    }
  }

  async function resolve(findingId: number) {
    await api.resolveFinding(projectId, findingId);
    refresh();
  }

  return (
    <div>
      <div className="card">
        <h2>AI Review — Run Individual Agents</h2>
        <p className="muted small">
          Run each specialist agent independently, or use "Run Full AI Pipeline" from the Overview tab.
        </p>
        <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
          {PIPELINE_STEPS.map(({ step, label }) => (
            <button
              key={step}
              className="btn secondary"
              disabled={runningStep !== null}
              onClick={() => runStep(step)}
            >
              {runningStep === step ? "Running..." : label}
            </button>
          ))}
        </div>
        {error && <p style={{ color: "var(--danger)" }}>{error}</p>}
      </div>

      <div className="card">
        <h3>Diagnostic Findings</h3>
        {findings?.length === 0 && <p className="muted">No findings yet. Run the analysis agents.</p>}
        {findings && findings.length > 0 && (
          <table>
            <thead>
              <tr>
                <th>Agent</th>
                <th>Category</th>
                <th>Severity</th>
                <th>Description</th>
                <th>Suggestion</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {findings.map((f) => (
                <tr key={f.id} style={{ opacity: f.resolved ? 0.5 : 1 }}>
                  <td className="small">{f.agent_name}</td>
                  <td>
                    <span className="badge">{f.category}</span>
                  </td>
                  <td>
                    <span className={`badge ${f.severity}`}>{f.severity}</span>
                  </td>
                  <td className="small">{f.description}</td>
                  <td className="small muted">{f.suggestion}</td>
                  <td>
                    {!f.resolved && (
                      <button className="btn secondary" onClick={() => resolve(f.id)}>
                        Mark resolved
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
