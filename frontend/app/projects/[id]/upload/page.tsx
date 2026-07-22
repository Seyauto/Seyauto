"use client";

import { useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { api } from "@/lib/api";

export default function UploadPage() {
  const { id } = useParams<{ id: string }>();
  const projectId = Number(id);
  const router = useRouter();
  const [file, setFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    if (!file) return;
    setUploading(true);
    setError(null);
    try {
      await api.uploadDraft(projectId, file);
      setSuccess(true);
      setTimeout(() => router.push(`/projects/${projectId}/chapters`), 800);
    } catch (e) {
      setError(String(e));
    } finally {
      setUploading(false);
    }
  }

  return (
    <div className="card">
      <h2>Upload Thesis Draft</h2>
      <p className="muted small">
        Upload the initial thesis draft as a Word document (.docx). The platform will extract chapters,
        headings, and citations, then index the content for retrieval-grounded AI editing.
      </p>
      <form onSubmit={submit}>
        <div className="field">
          <label>Draft file (.docx)</label>
          <input
            type="file"
            accept=".docx"
            onChange={(e) => setFile(e.target.files?.[0] ?? null)}
            required
          />
        </div>
        {error && <p style={{ color: "var(--danger)" }}>{error}</p>}
        {success && <p style={{ color: "var(--success)" }}>Uploaded successfully. Redirecting...</p>}
        <button className="btn" type="submit" disabled={uploading || !file}>
          {uploading ? "Uploading & analyzing structure..." : "Upload Draft"}
        </button>
      </form>
    </div>
  );
}
