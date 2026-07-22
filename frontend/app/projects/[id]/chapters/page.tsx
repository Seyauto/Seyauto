"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { api } from "@/lib/api";
import type { ChapterSummary } from "@/lib/types";

export default function ChapterNavigatorPage() {
  const { id } = useParams<{ id: string }>();
  const projectId = Number(id);
  const [chapters, setChapters] = useState<ChapterSummary[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.listChapters(projectId).then(setChapters).catch((e) => setError(String(e)));
  }, [projectId]);

  return (
    <div className="card">
      <h2>Chapter Navigator</h2>
      {error && <p style={{ color: "var(--danger)" }}>{error}</p>}
      {chapters?.length === 0 && <p className="muted">No chapters yet — upload a draft first.</p>}
      {chapters && chapters.length > 0 && (
        <table>
          <thead>
            <tr>
              <th>#</th>
              <th>Heading</th>
              <th>Level</th>
              <th>Words</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            {chapters.map((c) => (
              <tr key={c.id}>
                <td>{c.numbering ?? c.order_index + 1}</td>
                <td>
                  <Link href={`/projects/${projectId}/chapters/${c.id}`}>
                    {"—".repeat(c.level - 1)} {c.heading}
                  </Link>
                </td>
                <td>H{c.level}</td>
                <td>{c.word_count}</td>
                <td>
                  <span className={`badge ${c.status === "revised" ? "complete" : "pending"}`}>{c.status}</span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}
