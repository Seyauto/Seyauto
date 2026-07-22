from __future__ import annotations

from app.services.pipeline.base_agent import AgentResult, BaseAgent, FindingPayload


def renumber_chapters(chapters: list) -> dict[int, str]:
    """Deterministically recompute heading numbering (1, 1.1, 1.2, 2, ...) from
    heading levels in document order. Returns {chapter_id: numbering}."""
    counters = [0, 0, 0]
    numbering: dict[int, str] = {}
    for chapter in sorted(chapters, key=lambda c: c.order_index):
        level = min(max(chapter.level, 1), 3)
        counters[level - 1] += 1
        for i in range(level, 3):
            counters[i] = 0
        numbering[chapter.id] = ".".join(str(n) for n in counters[:level])
    return numbering


class StructureOptimizationAgent(BaseAgent):
    name = "Structure Optimization Agent"
    persona = (
        "a document structure expert reviewing chapter and section organization, "
        "heading hierarchy, numbering consistency and cross-references"
    )

    def run(self, *, project, chapters: list) -> AgentResult:
        outline = "\n".join(
            f"[{c.id}] level={c.level} order={c.order_index}: {c.heading}" for c in sorted(chapters, key=lambda c: c.order_index)
        )
        user_prompt = (
            "Review this document outline for structural issues: illogical chapter "
            "ordering, heading level jumps (e.g. H1 followed directly by H3), duplicated "
            "headings, or likely broken cross-references.\n\n"
            f"{outline}\n\n"
            "Numbering will be recomputed automatically and does not need to be "
            "addressed. Return JSON: {\"summary\": str, \"findings\": [{\"chapter_id\": "
            "int|null, \"severity\": one of [low,medium,high], \"description\": str, "
            "\"suggestion\": str}]}"
        )

        mock_findings = []
        sorted_chapters = sorted(chapters, key=lambda c: c.order_index)
        for prev, cur in zip(sorted_chapters, sorted_chapters[1:]):
            if cur.level - prev.level > 1:
                mock_findings.append(
                    {
                        "chapter_id": cur.id,
                        "severity": "medium",
                        "description": f"Heading level jumps from H{prev.level} ('{prev.heading}') "
                        f"directly to H{cur.level} ('{cur.heading}').",
                        "suggestion": "Insert an intermediate heading level or adjust styles for a "
                        "consistent hierarchy.",
                    }
                )
        mock = {
            "summary": f"Reviewed structure across {len(chapters)} sections; "
            f"{len(mock_findings)} hierarchy issue(s) found.",
            "findings": mock_findings,
        }

        data = self.call_llm(project=project, user_prompt=user_prompt, mock_response=mock)
        result = AgentResult(agent_name=self.name, summary=data.get("summary", ""))
        for f in data.get("findings", []):
            result.findings.append(
                FindingPayload(
                    category="structure",
                    severity=f.get("severity", "medium"),
                    description=f.get("description", ""),
                    suggestion=f.get("suggestion"),
                    chapter_id=f.get("chapter_id"),
                )
            )
        result.extra["numbering"] = renumber_chapters(chapters)
        return result
