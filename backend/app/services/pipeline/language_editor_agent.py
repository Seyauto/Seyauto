from __future__ import annotations

from app.services.pipeline.base_agent import AgentResult, BaseAgent, EditPayload

_LANGUAGE_NAMES = {"ar": "Arabic", "fr": "French", "en": "English"}


class AcademicLanguageEditorAgent(BaseAgent):
    name = "Academic Language Editor"

    def __init__(self, llm=None) -> None:
        super().__init__(llm)

    def persona_for(self, project) -> str:
        language = _LANGUAGE_NAMES.get(project.primary_language.value, "the thesis language")
        return (
            f"an academic editor and {language} language specialist who rewrites thesis "
            "prose in formal academic register: improving style, coherence, transitions, "
            "grammar and terminology consistency, while strictly preserving the author's "
            "argument and meaning"
        )

    def system_prompt(self, project) -> str:
        self.persona = self.persona_for(project)
        return super().system_prompt(project)

    def run(self, *, project, chapter, related_findings: list[str], context_passages: list[str]) -> AgentResult:
        findings_block = "\n".join(f"- {f}" for f in related_findings) or "- (none)"
        context_block = "\n---\n".join(context_passages) or "(no additional context)"

        user_prompt = (
            f"Rewrite the following section in formal academic "
            f"{_LANGUAGE_NAMES.get(project.primary_language.value, '')} prose.\n\n"
            f"Section heading: {chapter.heading}\n\n"
            f"Diagnostic notes relevant to this section:\n{findings_block}\n\n"
            f"Related passages elsewhere in the thesis (for terminology consistency):\n{context_block}\n\n"
            f"Original text:\n{chapter.original_text}\n\n"
            "Improve style, coherence, transitions, grammar, spelling, punctuation and "
            "terminology. Expand under-developed arguments ONLY where the existing text "
            "already supplies the supporting evidence -- do not invent facts, sources, or "
            "data. Return JSON: {\"revised_text\": str, \"changes\": [{\"before\": str, "
            "\"after\": str, \"rationale\": str}]}"
        )

        mock_revised = chapter.original_text.strip()
        mock = {
            "revised_text": mock_revised,
            "changes": [
                {
                    "before": "(mock mode)",
                    "after": "(mock mode: no ANTHROPIC_API_KEY configured, text passed through unchanged)",
                    "rationale": "Set ANTHROPIC_API_KEY / disable ATIP_MOCK_LLM to enable real edits.",
                }
            ]
            if not chapter.original_text.strip()
            else [],
        }

        data = self.call_llm(project=project, user_prompt=user_prompt, mock_response=mock, max_tokens=8192)
        revised_text = data.get("revised_text") or chapter.original_text
        result = AgentResult(agent_name=self.name, summary=f"Revised '{chapter.heading}'.")
        result.revised_chapter_text[chapter.id] = revised_text
        for change in data.get("changes", []):
            result.edits.append(
                EditPayload(
                    chapter_id=chapter.id,
                    change_type="language",
                    before_excerpt=change.get("before", ""),
                    after_excerpt=change.get("after", ""),
                    rationale=change.get("rationale", ""),
                )
            )
        return result
