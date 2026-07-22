"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { api } from "@/lib/api";
import { DOCUMENT_LABELS, type DocumentKind, type DocumentOut } from "@/lib/types";

const ALL_KINDS: DocumentKind[] = [
  "revised",
  "supervisor_ready",
  "print_ready",
  "editing_log",
  "citation_report",
  "bibliography",
  "formatting_report",
  "qa_report",
];

export default function ExportCenterPage() {
  const { id } = useParams<{ id: string }>();
  const projectId = Number(id);
  const [documents, setDocuments] = useState<DocumentOut[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.listExports(projectId).then(setDocuments).catch((e) => setError(String(e)));
  }, [projectId]);

  const byKind = new Map((documents ?? []).map((d) => [d.kind, d]));

  return (
    <div className="card">
      <h2>Export Center</h2>
      <p className="muted small">
        Generated once the "Produce Final Versions" and "Quality Assurance" pipeline steps have run.
      </p>
      {error && <p style={{ color: "var(--danger)" }}>{error}</p>}
      <div className="grid grid-2">
        {ALL_KINDS.map((kind) => {
          const doc = byKind.get(kind);
          return (
            <div key={kind} className="card" style={{ margin: 0 }}>
              <h4 style={{ marginBottom: 4 }}>{DOCUMENT_LABELS[kind]}</h4>
              {doc ? (
                <>
                  <p className="small muted">
                    {doc.filename} · v{doc.version}
                  </p>
                  <a className="btn secondary" href={api.downloadUrl(projectId, kind)}>
                    Download
                  </a>
                </>
              ) : (
                <p className="small muted">Not yet generated.</p>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
