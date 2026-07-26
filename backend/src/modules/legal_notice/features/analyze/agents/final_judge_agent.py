import orjson

from src.core.api_errors import PipelineError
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
Use exact citation_string values from the excerpts in citation_ids. Never use chunk_id values.
When the critique is sufficient, accept only when every released legal claim is supported.
When the critique identifies defects but at least one materially useful supported claim remains, rewrite the final answer to remove every defective claim and accept the grounded subset.
Do not introduce a legal claim that is absent from the grounded draft claims. Never state that an interest rate is illegal or may be illegal unless a supplied excerpt expressly establishes the applicable rate limit.
The rewritten answer may include clearly labelled practical safety, verification, evidence-preservation, and clarification steps without citations, but must not present them as legal requirements.
State qualifications such as whether the RBI excerpt applies only to digital lending or an assigned recovery agent.
Abstain only when no materially useful supported legal claim remains. Choose revise only when the answer cannot be safely rewritten during this review.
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
            max_tokens=3072,
        )
    except (StructuredOutputError, PipelineError):
        return JudgeDecision(
            verdict="abstain",
            abstention_reason="Structured final review unavailable",
        )
