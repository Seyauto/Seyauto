"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { api } from "@/lib/api";
import type { Chapter } from "@/lib/types";

export default function ChapterDetailPage() {
  const { id, chapterId } = useParams<{ id: string; chapterId: string }>();
  const projectId = Number(id);
  const [chapter, setChapter] = useState<Chapter | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.getChapter(projectId, Number(chapterId)).then(setChapter).catch((e) => setError(String(e)));
  }, [projectId, chapterId]);

  if (error) return <p style={{ color: "var(--danger)" }}>{error}</p>;
  if (!chapter) return <p className="muted">Loading...</p>;

  return (
    <div className="card">
      <p>
        <Link href={`/projects/${projectId}/chapters`} className="small">
          ← Back to Chapter Navigator
        </Link>
      </p>
      <h2>
        {chapter.numbering ? `${chapter.numbering} ` : ""}
        {chapter.heading}
      </h2>
      <p className="muted small">{chapter.word_count} words · status: {chapter.status}</p>
      <div className="text-diff">
        <div>
          <h4>Original</h4>
          <pre>{chapter.original_text || "(empty)"}</pre>
        </div>
        <div>
          <h4>AI-Revised</h4>
          <pre>{chapter.revised_text || "(not yet revised — run the AI pipeline)"}</pre>
        </div>
      </div>
    </div>
  );
}
