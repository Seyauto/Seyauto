from __future__ import annotations

from app.services.pipeline.base_agent import AgentResult, BaseAgent, FindingPayload


class LegalResearchEnhancementAgent(BaseAgent):
    name = "Legal Research Enhancement Agent"
    persona = (
        "a legal researcher strengthening legal analysis in a law thesis: comparing "
        "legislation, identifying where comparative jurisprudence or doctrinal "
        "perspectives could be added, and clearly distinguishing legislation, case law "
        "and scholarly opinion. You never fabricate a statute, case citation or doctrinal "
        "source -- you only point to where the author should verify and add one"
    )

    def run(self, *, project, chapter, existing_citations: list[str]) -> AgentResult:
        citations_block = "\n".join(f"- {c}" for c in existing_citations) or "- (none detected)"
        user_prompt = (
            f"Section: {chapter.heading}\n\nText:\n{chapter.original_text}\n\n"
            f"Citations already present in this section:\n{citations_block}\n\n"
            "Identify where legal analysis could be strengthened: comparison of "
            "legislation, comparative jurisprudence, or doctrinal perspectives. For each "
            "suggestion, name the *area of law* to research further -- do NOT output an "
            "invented statute name, case name, or citation. Also flag anywhere the draft "
            "blurs the distinction between legislation, case law and scholarly opinion.\n\n"
            "Return JSON: {\"findings\": [{\"severity\": one of [low,medium,high], "
            "\"description\": str, \"suggestion\": str}]}"
        )

        mock = {
            "findings": [
                {
                    "severity": "low",
                    "description": f"'{chapter.heading}' could be strengthened with comparative legal analysis.",
                    "suggestion": "Consider researching how comparable jurisdictions treat this issue and "
                    "citing verified primary sources once identified.",
                }
            ]
        }

        data = self.call_llm(project=project, user_prompt=user_prompt, mock_response=mock)
        result = AgentResult(agent_name=self.name, summary=f"Legal review of '{chapter.heading}' complete.")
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
