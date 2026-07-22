from __future__ import annotations

from app.services.pipeline.base_agent import AgentResult, BaseAgent, FindingPayload


class CriticalThinkingAgent(BaseAgent):
    name = "Critical Thinking Agent"
    persona = (
        "a scholarly evaluator improving argument quality, counterarguments, "
        "comparative analysis and discussion of limitations"
    )

    def run(self, *, project, chapter) -> AgentResult:
        user_prompt = (
            f"Section: {chapter.heading}\n\nText:\n{chapter.original_text}\n\n"
            "Evaluate the strength of the argument. Identify: missing counterarguments, "
            "weak comparative analysis, and any unacknowledged limitations. Suggest "
            "concrete improvements grounded in what the author has already written -- do "
            "not introduce new factual claims.\n\n"
            "Return JSON: {\"findings\": [{\"severity\": one of [low,medium,high], "
            "\"description\": str, \"suggestion\": str}]}"
        )

        mock = {
            "findings": [
                {
                    "severity": "low",
                    "description": f"'{chapter.heading}' would benefit from an explicit counterargument "
                    "or limitations discussion.",
                    "suggestion": "Add a short paragraph addressing the strongest objection to this "
                    "section's central claim.",
                }
            ]
        }

        data = self.call_llm(project=project, user_prompt=user_prompt, mock_response=mock)
        result = AgentResult(agent_name=self.name, summary=f"Critical review of '{chapter.heading}' complete.")
        for f in data.get("findings", []):
            result.findings.append(
                FindingPayload(
                    category="argument",
                    severity=f.get("severity", "medium"),
                    description=f.get("description", ""),
                    suggestion=f.get("suggestion"),
                    chapter_id=chapter.id,
                )
            )
        return result
