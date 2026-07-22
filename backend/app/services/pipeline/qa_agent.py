from __future__ import annotations

from app.services.pipeline.base_agent import AgentResult, BaseAgent, FindingPayload


class QualityAssuranceAgent(BaseAgent):
    name = "Quality Assurance Agent"
    persona = (
        "a quality assurance reviewer performing the final validation pass over "
        "grammar, formatting, citations, numbering, cross-references, duplicate text "
        "and overall logical consistency before submission"
    )

    def run(
        self,
        *,
        project,
        chapters: list,
        open_findings_count: int,
        unverified_citations_count: int,
    ) -> AgentResult:
        user_prompt = (
            f"The thesis has {len(chapters)} structural sections, {open_findings_count} "
            f"unresolved diagnostic findings, and {unverified_citations_count} citations "
            "not yet marked verified. Produce a final QA validation report: an overall "
            "readiness verdict and a short list of any remaining blocking issues.\n\n"
            "Return JSON: {\"summary\": str, \"ready_for_submission\": bool, "
            "\"findings\": [{\"chapter_id\": int|null, \"severity\": one of "
            "[low,medium,high], \"description\": str, \"suggestion\": str}]}"
        )

        ready = open_findings_count == 0 and unverified_citations_count == 0
        mock = {
            "summary": (
                "Final QA pass complete. "
                + ("No blocking issues remain; the thesis is ready for submission."
                   if ready else
                   f"{open_findings_count} open finding(s) and {unverified_citations_count} "
                   "unverified citation(s) should be resolved before final submission.")
            ),
            "ready_for_submission": ready,
            "findings": [],
        }

        data = self.call_llm(project=project, user_prompt=user_prompt, mock_response=mock)
        result = AgentResult(agent_name=self.name, summary=data.get("summary", ""))
        result.extra["ready_for_submission"] = data.get("ready_for_submission", ready)
        for f in data.get("findings", []):
            result.findings.append(
                FindingPayload(
                    category="other",
                    severity=f.get("severity", "medium"),
                    description=f.get("description", ""),
                    suggestion=f.get("suggestion"),
                    chapter_id=f.get("chapter_id"),
                )
            )
        return result
