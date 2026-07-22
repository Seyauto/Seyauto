from __future__ import annotations

from app.services.pipeline.base_agent import AgentResult, BaseAgent, FindingPayload


class DocumentAnalysisAgent(BaseAgent):
    name = "Document Analysis Agent"
    persona = (
        "a senior university professor and thesis supervisor performing an initial "
        "structural diagnostic of a thesis draft, before any editing begins"
    )

    def run(self, *, project, chapters: list, citation_count: int) -> AgentResult:
        outline = "\n".join(
            f"{i}. [{'H' * c.level}] {c.heading} ({c.word_count} words)" for i, c in enumerate(chapters)
        )
        user_prompt = (
            "Analyze the overall structure of this thesis draft and produce a diagnostic "
            "report identifying: missing sections, weak arguments, duplicated content, "
            "citation gaps, and formatting inconsistencies.\n\n"
            f"Chapter outline (index, heading level, heading, word count):\n{outline}\n\n"
            f"Total inline citations detected in the raw text: {citation_count}\n\n"
            "Return JSON: {\"summary\": str, \"findings\": ["
            "{\"chapter_index\": int|null, \"category\": one of "
            "[structure,argument,citation,formatting,duplication,numbering,cross_reference,other], "
            "\"severity\": one of [low,medium,high], \"description\": str, \"suggestion\": str}]}"
        )

        mock = {
            "summary": (
                f"Diagnostic scan of {len(chapters)} structural units complete. "
                f"{citation_count} inline citation markers detected. The draft shows a "
                "generally coherent structure; see itemized findings for gaps that should "
                "be addressed before language and methodology revision."
            ),
            "findings": self._mock_findings(chapters, citation_count),
        }

        data = self.call_llm(project=project, user_prompt=user_prompt, mock_response=mock)
        result = AgentResult(agent_name=self.name, summary=data.get("summary", ""))
        for f in data.get("findings", []):
            idx = f.get("chapter_index")
            chapter_id = chapters[idx].id if isinstance(idx, int) and 0 <= idx < len(chapters) else None
            result.findings.append(
                FindingPayload(
                    category=f.get("category", "other"),
                    severity=f.get("severity", "medium"),
                    description=f.get("description", ""),
                    suggestion=f.get("suggestion"),
                    chapter_id=chapter_id,
                )
            )
        return result

    @staticmethod
    def _mock_findings(chapters: list, citation_count: int) -> list[dict]:
        findings = []
        if not chapters:
            findings.append(
                {
                    "chapter_index": None,
                    "category": "structure",
                    "severity": "high",
                    "description": "No structural headings were detected in the uploaded draft.",
                    "suggestion": "Confirm the document uses Word heading styles for chapters/sections.",
                }
            )
        for i, c in enumerate(chapters):
            if c.word_count < 150:
                findings.append(
                    {
                        "chapter_index": i,
                        "category": "argument",
                        "severity": "medium",
                        "description": f"Section '{c.heading}' is unusually short ({c.word_count} words) "
                        "and may be underdeveloped.",
                        "suggestion": "Expand with supporting evidence and analysis where the draft already implies it.",
                    }
                )
        if citation_count == 0:
            findings.append(
                {
                    "chapter_index": None,
                    "category": "citation",
                    "severity": "high",
                    "description": "No citations were detected anywhere in the draft.",
                    "suggestion": "Verify footnotes/in-text citations were preserved during upload.",
                }
            )
        return findings
