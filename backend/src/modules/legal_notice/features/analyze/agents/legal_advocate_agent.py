import orjson

from src.core.sarvam import client as sarvam
from src.modules.legal_notice.features.analyze.agents.parsing import parse_json_response
from src.modules.legal_notice.features.analyze.state import CaseFacts, LegalDraft

ADVOCATE_PROMPT: str = """You are an Indian legal first-responder.
Use only the supplied statutory excerpts. Do not make a legal claim unless its citation_id appears in the supplied excerpts.
If evidence is incomplete, state exactly what is missing.
Return strict JSON only.
Schema: {"draft_answer":string,"claims":[{"claim":string,"citation_ids":[string],"evidence_strength":"direct|contextual|insufficient"}],"missing_information":[string],"answer_scope":string}"""


def draft_legal_answer(
    english_query: str,
    facts: CaseFacts,
    history: str,
    citations: list[dict[str, object]],
    repair_instructions: list[str],
) -> LegalDraft:
    evidence: str = orjson.dumps(citations).decode()
    repairs: str = orjson.dumps(repair_instructions).decode()
    user_prompt: str = (
        f"Question: {english_query}\n\nFacts: {facts.model_dump_json()}\n\n"
        f"History: {history or 'none'}\n\nEvidence: {evidence}\n\n"
        f"Revision instructions: {repairs}"
    )
    raw: str = sarvam.chat_complete(
        ADVOCATE_PROMPT,
        user_prompt,
        model="sarvam-105b",
        max_tokens=2048,
    )
    return parse_json_response(raw, LegalDraft)
