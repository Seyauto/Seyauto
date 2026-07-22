"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { api } from "@/lib/api";
import type { QualityReport } from "@/lib/types";

export default function QualityDashboardPage() {
  const { id } = useParams<{ id: string }>();
  const projectId = Number(id);
  const [report, setReport] = useState<QualityReport | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.getQualityReport(projectId).then(setReport).catch((e) => setError(String(e)));
  }, [projectId]);

  return (
    <div>
      <div className="card">
        <h2>Quality Dashboard</h2>
        {error && <p style={{ color: "var(--danger)" }}>{error}</p>}
        {report && (
          <>
            <div className="grid grid-2">
              <div>
                <p className="muted small">Submission readiness</p>
                <span className={`badge ${report.ready_for_submission ? "complete" : "medium"}`}>
                  {report.ready_for_submission ? "Ready for submission" : "Not yet ready"}
                </span>
              </div>
              <div>
                <p className="muted small">Open findings</p>
                <strong>{report.open_findings_count}</strong>
              </div>
              <div>
                <p className="muted small">Unverified citations</p>
                <strong>{report.unverified_citations_count}</strong>
              </div>
            </div>
            {report.summary && <p style={{ marginTop: 12 }}>{report.summary}</p>}
          </>
        )}
      </div>

      {report && report.findings.length > 0 && (
        <div className="card">
          <h3>QA Findings</h3>
          <table>
            <thead>
              <tr>
                <th>Severity</th>
                <th>Description</th>
                <th>Suggestion</th>
              </tr>
            </thead>
            <tbody>
              {report.findings.map((f) => (
                <tr key={f.id}>
                  <td>
                    <span className={`badge ${f.severity}`}>{f.severity}</span>
                  </td>
                  <td className="small">{f.description}</td>
                  <td className="small muted">{f.suggestion}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
