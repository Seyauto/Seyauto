"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { api } from "@/lib/api";
import type { FormattingReport } from "@/lib/types";

export default function FormattingCheckerPage() {
  const { id } = useParams<{ id: string }>();
  const projectId = Number(id);
  const [report, setReport] = useState<FormattingReport | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.getFormattingReport(projectId).then(setReport).catch((e) => setError(String(e)));
  }, [projectId]);

  return (
    <div className="card">
      <h2>Formatting Checker</h2>
      {error && <p style={{ color: "var(--danger)" }}>{error}</p>}
      {!report && !error && <p className="muted">Loading...</p>}
      {report && (
        <>
          <p>{report.summary ?? "Run the Optimize Formatting step to generate a report."}</p>
          {report.findings.length === 0 ? (
            <p className="muted small">No formatting issues found.</p>
          ) : (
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
          )}
        </>
      )}
    </div>
  );
}
