import orjson

from src.modules.legal_notice.features.analyze.agents.parsing import (
    StructuredOutputError,
    complete_structured,
)
from src.modules.legal_notice.features.analyze.state import CritiqueDecision, LegalDraft

CRITIC_PROMPT: str = """Audit a legal draft against the supplied statutory excerpts.
Reject the draft if any material claim has no citation, a citation does not support its claim, a missing qualification changes the answer, or the evidence is insufficient.
Return strict JSON only.
Schema: {"sufficient":bool,"defects":[string],"repair_instructions":[string]}"""


def critique_draft(
    draft: LegalDraft,
    citations: list[dict[str, object]],
) -> CritiqueDecision:
    user_prompt: str = (
        f"Draft: {draft.model_dump_json()}\n\n"
        f"Statutory excerpts: {orjson.dumps(citations).decode()}"
    )
    try:
        return complete_structured(
            CRITIC_PROMPT,
            user_prompt,
            CritiqueDecision,
            max_tokens=1536,
        )
    except StructuredOutputError:
        return CritiqueDecision(
            sufficient=False,
            defects=["Structured evidence critique unavailable"],
            repair_instructions=["Do not release unverified legal claims"],
        )
