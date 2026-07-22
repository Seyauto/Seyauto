from __future__ import annotations

from app.services.pipeline.base_agent import AgentResult, BaseAgent, FindingPayload


class FormattingAgent(BaseAgent):
    name = "Formatting Agent"
    persona = (
        "a document formatting expert ensuring correct page numbering, consistent "
        "fonts, heading hierarchy, margins, footnotes, tables, figures and an "
        "automatic table of contents"
    )

    def run(self, *, project, chapters: list) -> AgentResult:
        sorted_chapters = sorted(chapters, key=lambda c: c.order_index)
        deterministic_findings: list[FindingPayload] = []

        seen_headings: dict[str, int] = {}
        for c in sorted_chapters:
            key = c.heading.strip().lower()
            if key in seen_headings:
                deterministic_findings.append(
                    FindingPayload(
                        category="formatting",
                        severity="low",
                        description=f"Duplicate heading text found: '{c.heading}'.",
                        suggestion="Rename one of the duplicate headings for clarity in the table of contents.",
                        chapter_id=c.id,
                    )
                )
            seen_headings[key] = seen_headings.get(key, 0) + 1

            if c.word_count == 0:
                deterministic_findings.append(
                    FindingPayload(
                        category="formatting",
                        severity="medium",
                        description=f"Section '{c.heading}' has no body text.",
                        suggestion="Add content or remove the empty heading.",
                        chapter_id=c.id,
                    )
                )

        outline = "\n".join(f"level={c.level}: {c.heading} ({c.word_count} words)" for c in sorted_chapters)
        user_prompt = (
            "Given this thesis outline, produce general formatting guidance covering: "
            "heading hierarchy consistency, recommended margins/fonts for academic "
            "submission, footnote placement, and table/figure captioning conventions. "
            "This will become the platform's Formatting Validation Report.\n\n"
            f"{outline}\n\n"
            "Return JSON: {\"summary\": str, \"findings\": [{\"chapter_id\": int|null, "
            "\"severity\": one of [low,medium,high], \"description\": str, \"suggestion\": str}]}"
        )

        mock = {
            "summary": "Standard academic formatting checklist applied: 12pt serif body font, "
            "1-inch margins, consistent heading hierarchy, footnotes at page bottom, "
            "numbered tables/figures with captions, automatic table of contents.",
            "findings": [],
        }

        data = self.call_llm(project=project, user_prompt=user_prompt, mock_response=mock)
        result = AgentResult(agent_name=self.name, summary=data.get("summary", ""))
        result.findings.extend(deterministic_findings)
        for f in data.get("findings", []):
            result.findings.append(
                FindingPayload(
                    category="formatting",
                    severity=f.get("severity", "low"),
                    description=f.get("description", ""),
                    suggestion=f.get("suggestion"),
                    chapter_id=f.get("chapter_id"),
                )
            )
        return result
