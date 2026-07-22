from __future__ import annotations

import json
from dataclasses import dataclass, field

from app.services.llm_client import LLMClient, get_llm_client, parse_json_response


@dataclass
class FindingPayload:
    category: str
    severity: str
    description: str
    suggestion: str | None = None
    chapter_id: int | None = None


@dataclass
class EditPayload:
    chapter_id: int
    change_type: str
    before_excerpt: str
    after_excerpt: str
    rationale: str


@dataclass
class AgentResult:
    agent_name: str
    summary: str = ""
    findings: list[FindingPayload] = field(default_factory=list)
    edits: list[EditPayload] = field(default_factory=list)
    revised_chapter_text: dict[int, str] = field(default_factory=dict)
    extra: dict = field(default_factory=dict)


class BaseAgent:
    """Shared plumbing for every persona-driven agent in the pipeline."""

    name: str = "Base Agent"
    persona: str = "an academic expert"

    def __init__(self, llm: LLMClient | None = None) -> None:
        self.llm = llm or get_llm_client()

    def system_prompt(self, project) -> str:
        return (
            f"You are acting as {self.persona} within a multidisciplinary academic "
            f"thesis-editing team. The thesis is written primarily in "
            f"{project.primary_language.value} and follows the {project.citation_style.value} "
            "citation style. Preserve the author's intellectual contribution and core "
            "ideas at all times. Never invent citations, case law, legislation, or "
            "sources that are not already present in the supplied text -- clearly mark "
            "any addition as a *suggestion* rather than a verified fact. Respond ONLY "
            "with a single JSON object matching the requested schema, no prose outside it."
        )

    def call_llm(self, *, project, user_prompt: str, mock_response: dict, max_tokens: int = 4096) -> dict:
        result = self.llm.complete(
            system=self.system_prompt(project),
            user=user_prompt,
            mock_response=json.dumps(mock_response, ensure_ascii=False),
            max_tokens=max_tokens,
        )
        try:
            return parse_json_response(result.text)
        except (ValueError, json.JSONDecodeError):
            return {"summary": result.text, "findings": []}
