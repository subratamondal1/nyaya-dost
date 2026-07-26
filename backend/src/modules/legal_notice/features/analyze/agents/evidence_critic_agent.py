import orjson

from src.core.sarvam import client as sarvam
from src.modules.legal_notice.features.analyze.agents.parsing import parse_json_response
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
    raw: str = sarvam.chat_complete(
        CRITIC_PROMPT,
        user_prompt,
        model="sarvam-30b",
        max_tokens=1536,
    )
    return parse_json_response(raw, CritiqueDecision)
