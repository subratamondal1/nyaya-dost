import orjson

from src.modules.legal_notice.features.analyze.agents.parsing import (
    StructuredOutputError,
    complete_structured,
)
from src.modules.legal_notice.features.analyze.state import (
    CaseFacts,
    LegalClaim,
    LegalDraft,
)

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
    try:
        return complete_structured(
            ADVOCATE_PROMPT,
            user_prompt,
            LegalDraft,
            max_tokens=2048,
        )
    except StructuredOutputError:
        return LegalDraft(
            draft_answer="The available evidence could not be assessed reliably.",
            claims=[
                LegalClaim(
                    claim="No supported legal conclusion is available.",
                    citation_ids=[],
                    evidence_strength="insufficient",
                )
            ],
            missing_information=["A valid structured legal assessment"],
            answer_scope="safe abstention",
        )
