from __future__ import annotations

from app.services.pipeline.base_agent import AgentResult, BaseAgent, FindingPayload

_STYLE_GUIDANCE = {
    "chicago": "Chicago Notes-Bibliography style (numbered footnotes + bibliography)",
    "apa": "APA style (author-date in-text citations + reference list)",
    "mla": "MLA style (author-page in-text citations + works cited)",
    "oscola": "OSCOLA style (footnotes, no in-text author-date, legal-specific ordering)",
}


class CitationReferenceAgent(BaseAgent):
    name = "Citation and Reference Agent"
    persona = (
        "a citation and bibliography specialist who verifies citation formatting, "
        "standardizes footnotes, detects missing references and inconsistencies, and "
        "compiles a bibliography strictly from citations already present in the text -- "
        "never inventing a source"
    )

    def run(self, *, project, raw_citations: list[str]) -> AgentResult:
        style_guidance = _STYLE_GUIDANCE.get(project.citation_style.value, project.citation_style.value)
        citations_block = "\n".join(f"{i}. {c}" for i, c in enumerate(raw_citations)) or "(none detected)"

        user_prompt = (
            f"Target citation style: {style_guidance}.\n\n"
            f"Raw citations extracted verbatim from the thesis text:\n{citations_block}\n\n"
            "For each citation: assess whether it is correctly/consistently formatted for "
            "the target style, classify its source type, and normalize its formatting "
            "WITHOUT changing which source it refers to (do not invent authors, years, "
            "titles, or case names not present in the raw text). Also list any citation "
            "that appears malformed or duplicated.\n\n"
            "Return JSON: {\"citations\": [{\"index\": int, \"normalized_text\": str, "
            "\"source_type\": one of [legislation,case_law,scholarly,other], \"status\": "
            "one of [verified,unverified,inconsistent,missing], \"issue_notes\": str|null}], "
            "\"summary\": str}"
        )

        mock = {
            "summary": f"Reviewed {len(raw_citations)} citation(s) against {style_guidance}.",
            "citations": [
                {
                    "index": i,
                    "normalized_text": c,
                    "source_type": "other",
                    "status": "unverified",
                    "issue_notes": "Automated formatting review unavailable in mock mode; "
                    "manual verification recommended.",
                }
                for i, c in enumerate(raw_citations)
            ],
        }

        data = self.call_llm(project=project, user_prompt=user_prompt, mock_response=mock, max_tokens=8192)
        result = AgentResult(agent_name=self.name, summary=data.get("summary", ""))
        result.extra["citations"] = data.get("citations", [])
        if not raw_citations:
            result.findings.append(
                FindingPayload(
                    category="citation",
                    severity="high",
                    description="No citations were found anywhere in the thesis.",
                    suggestion="Confirm citations/footnotes were preserved in the uploaded draft.",
                )
            )
        return result
