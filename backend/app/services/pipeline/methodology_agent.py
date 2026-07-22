from __future__ import annotations

from app.services.pipeline.base_agent import AgentResult, BaseAgent, FindingPayload

_METHOD_KEYWORDS = [
    "method", "methodology", "منهج", "منهجية", "hypothesis", "فرضية",
    "objective", "أهداف", "problem", "إشكالية", "questions", "أسئلة",
]


class ResearchMethodologyAgent(BaseAgent):
    name = "Research Methodology Agent"
    persona = (
        "a research methodology expert reviewing a thesis for the soundness of its "
        "research questions, objectives, hypotheses, methodology, data collection and "
        "analytical framework"
    )

    @staticmethod
    def relevant_chapters(chapters: list) -> list:
        matches = [c for c in chapters if any(k in c.heading.lower() for k in _METHOD_KEYWORDS)]
        return matches or chapters[:1]

    def run(self, *, project, chapters: list) -> AgentResult:
        targets = self.relevant_chapters(chapters)
        excerpts = "\n\n".join(f"[{c.id}] {c.heading}\n{(c.original_text or '')[:2000]}" for c in targets)

        user_prompt = (
            "Review the research questions, objectives, hypotheses, methodology, data "
            "collection methods and analytical framework in the excerpts below. Check "
            "for logical consistency between the stated objectives and the methods used.\n\n"
            f"{excerpts}\n\n"
            "Return JSON: {\"summary\": str, \"findings\": [{\"chapter_id\": int, "
            "\"severity\": one of [low,medium,high], \"description\": str, \"suggestion\": str}]}"
        )

        mock = {
            "summary": f"Reviewed methodology-related content across {len(targets)} section(s).",
            "findings": [
                {
                    "chapter_id": targets[0].id if targets else None,
                    "severity": "medium",
                    "description": "Confirm that stated research objectives map explicitly onto the chosen "
                    "data collection and analysis methods.",
                    "suggestion": "Add an explicit paragraph linking each research question to its corresponding "
                    "methodological step.",
                }
            ]
            if targets
            else [],
        }

        data = self.call_llm(project=project, user_prompt=user_prompt, mock_response=mock)
        result = AgentResult(agent_name=self.name, summary=data.get("summary", ""))
        for f in data.get("findings", []):
            result.findings.append(
                FindingPayload(
                    category="methodology",
                    severity=f.get("severity", "medium"),
                    description=f.get("description", ""),
                    suggestion=f.get("suggestion"),
                    chapter_id=f.get("chapter_id"),
                )
            )
        return result
