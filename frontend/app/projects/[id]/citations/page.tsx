"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { api } from "@/lib/api";
import type { Citation, CitationStatus } from "@/lib/types";

const STATUS_OPTIONS: CitationStatus[] = ["verified", "unverified", "inconsistent", "missing"];

export default function CitationManagerPage() {
  const { id } = useParams<{ id: string }>();
  const projectId = Number(id);
  const [citations, setCitations] = useState<Citation[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  function refresh() {
    api.listCitations(projectId).then(setCitations).catch((e) => setError(String(e)));
  }

  useEffect(refresh, [projectId]);

  async function setStatus(citation: Citation, status: CitationStatus) {
    await api.updateCitation(projectId, citation.id, { status });
    refresh();
  }

  return (
    <div className="card">
      <h2>Citation Manager</h2>
      <p className="muted small">
        Citations extracted verbatim from the draft. Verified references are distinguished from
        AI-suggested additions — the platform never invents a source.
      </p>
      {error && <p style={{ color: "var(--danger)" }}>{error}</p>}
      {citations?.length === 0 && <p className="muted">No citations detected yet.</p>}
      {citations && citations.length > 0 && (
        <table>
          <thead>
            <tr>
              <th>Citation</th>
              <th>Type</th>
              <th>Status</th>
              <th>Notes</th>
              <th>Origin</th>
            </tr>
          </thead>
          <tbody>
            {citations.map((c) => (
              <tr key={c.id}>
                <td className="small">{c.normalized_text || c.raw_text}</td>
                <td>
                  <span className="badge">{c.source_type.replace("_", " ")}</span>
                </td>
                <td>
                  <select
                    value={c.status}
                    onChange={(e) => setStatus(c, e.target.value as CitationStatus)}
                    style={{ padding: "4px 6px", borderRadius: 6, border: "1px solid var(--border)" }}
                  >
                    {STATUS_OPTIONS.map((s) => (
                      <option key={s} value={s}>
                        {s}
                      </option>
                    ))}
                  </select>
                </td>
                <td className="small muted">{c.issue_notes}</td>
                <td>
                  <span className="badge">{c.is_ai_suggested ? "AI-suggested" : "Author-verified"}</span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}
