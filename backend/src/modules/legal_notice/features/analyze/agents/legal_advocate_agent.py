import orjson

from src.core.api_errors import PipelineError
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
Use only the supplied statutory excerpts for legal claims.
Use exact citation_string values from the excerpts in every claim citation_ids field. Never use chunk_id values as citation IDs.
Separate the user's reported facts from legal conclusions. Do not describe conduct as lawful, standard, criminal, coercive, or extortion unless an excerpt directly supports that conclusion.
Do not treat a demand to repay a missed instalment, an unspecified threat, or the delivery of a legal notice by itself as fear of injury or extortion. Explain the cited legal test conditionally unless the user states the exact threat needed to apply it.
Do not infer that a recovery agent was assigned, that required agent particulars were omitted, that the lender is a regulated entity, or that the loan is digital. State any retrieved RBI rule with its applicability conditions and ask for the missing fact.
For a rate-only question, reason from the stated rate without requiring a principal amount. You may show transparent arithmetic such as a simple annualized rate, but label it as arithmetic rather than a legal conclusion and do not decide legality from the rate alone.
When the user reports an immediate threat of death or physical harm alongside a legal issue, lead with concise practical safety guidance, then provide the supported legal analysis and focused next steps. Do not let the safety guidance replace the legal analysis.
Return every useful supported legal point even when the excerpts cannot answer the whole question.
When at least one excerpt supplies a relevant rule, explain that rule in plain language and place its exact citation_string in the draft_answer next to the explanation. Do not return only a generic statement that more information is needed.
You may give clearly labelled practical safety, verification, evidence-preservation, and clarification steps without citations, but do not present them as legal requirements.
If evidence is incomplete, state exactly what is missing and ask a focused follow-up question.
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
            max_tokens=3072,
        )
    except (StructuredOutputError, PipelineError):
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
