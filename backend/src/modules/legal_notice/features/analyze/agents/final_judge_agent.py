import orjson

from src.modules.legal_notice.features.analyze.agents.parsing import (
    StructuredOutputError,
    complete_structured,
)
from src.modules.legal_notice.features.analyze.state import (
    CritiqueDecision,
    JudgeDecision,
    LegalDraft,
)

JUDGE_PROMPT: str = """Make the final release decision for a citation-grounded Indian legal answer.
Accept only if the critique says evidence is sufficient and every cited ID exists in the supplied excerpts.
Choose revise only when one bounded revision could repair the answer. Otherwise choose abstain.
Return strict JSON only.
Schema: {"verdict":"accept|revise|abstain","final_answer":string|null,"revision_instructions":[string],"abstention_reason":string|null,"citation_ids":[string]}"""


def judge_draft(
    draft: LegalDraft,
    critique: CritiqueDecision,
    citations: list[dict[str, object]],
) -> JudgeDecision:
    user_prompt: str = (
        f"Draft: {draft.model_dump_json()}\n\nCritique: {critique.model_dump_json()}\n\n"
        f"Statutory excerpts: {orjson.dumps(citations).decode()}"
    )
    try:
        return complete_structured(
            JUDGE_PROMPT,
            user_prompt,
            JudgeDecision,
            max_tokens=2048,
        )
    except StructuredOutputError:
        return JudgeDecision(
            verdict="abstain",
            abstention_reason="Structured final review unavailable",
        )
