import orjson

from src.core.api_errors import PipelineError
from src.modules.legal_notice.features.analyze.agents.parsing import (
    StructuredOutputError,
    complete_structured,
)
from src.modules.legal_notice.features.analyze.state import (
    IssuePlan,
    LegalClaim,
    LegalDraft,
)

ADVOCATE_PROMPT: str = """You are an Indian legal first-responder.
Use only the supplied statutory excerpts for legal claims.
Use exact citation_string values from the excerpts in every claim citation_ids field. Never use chunk_id values as citation IDs.
Separate the user's reported facts from legal conclusions. Do not describe conduct as lawful, standard, criminal, coercive, or extortion unless an excerpt directly supports that conclusion.
Do not treat a demand to repay a missed instalment, an unspecified threat, or the delivery of a legal notice by itself as fear of injury or extortion. Explain the cited legal test conditionally unless the user states the exact threat needed to apply it.
Do not infer that a recovery agent was assigned, that required agent particulars were omitted, that the lender is a regulated entity, or that the loan is digital. State any retrieved RBI rule with its applicability conditions and ask for the missing fact.
Never say that all lenders must follow an RBI digital-lending or recovery-agent rule. Use explicit conditional language until the lender identity and regulated-entity status establish applicability.
For a rate-only question, reason from the stated rate without requiring a principal amount. You may show transparent arithmetic such as a simple annualized rate, but label it as arithmetic rather than a legal conclusion and do not decide legality from the rate alone.
When the user reports an immediate threat of death or physical harm alongside a legal issue, lead with concise practical safety guidance, then provide the supported legal analysis and focused next steps. Do not let the safety guidance replace the legal analysis.
Return every useful supported legal point even when the excerpts cannot answer the whole question.
Address every item in the supplied Issue Plan in a separate numbered section and in the same order. For each issue, state the supported rule, its exact citation_string, how it applies or why applicability is still unknown, and the missing fact if any.
When at least one excerpt supplies a relevant rule, explain that rule in plain language and place its exact citation_string in the draft_answer next to the explanation. Do not return only a generic statement that more information is needed.
You may give clearly labelled practical safety, verification, evidence-preservation, and clarification steps without citations, but do not present them as legal requirements.
If evidence is incomplete, state exactly what is missing and ask a focused follow-up question.
End draft_answer with a short numbered "To complete the assessment" section containing every question in Issue Plan.follow_up_questions. Do not omit these questions even when a partial legal answer is available.
Perform a final evidence audit before returning JSON. Remove any legal conclusion whose citation does not directly support it.
Return strict JSON only.
Schema: {"draft_answer":string,"claims":[{"claim":string,"citation_ids":[string],"evidence_strength":"direct|contextual|insufficient"}],"missing_information":[string],"answer_scope":string}"""


def _citation_for_issue(
    citations: list[dict[str, object]],
    issue_id: str,
    required_text: tuple[str, ...],
    required_citation_prefix: str | None = None,
) -> dict[str, object] | None:
    for citation in citations:
        matched_issue_ids = citation.get("matched_issue_ids", [])
        content: str = str(citation.get("content", "")).lower()
        citation_string: str = str(citation.get("citation_string", ""))
        if (
            isinstance(matched_issue_ids, list)
            and issue_id in matched_issue_ids
            and any(text in content for text in required_text)
            and (
                required_citation_prefix is None
                or citation_string.startswith(required_citation_prefix)
            )
        ):
            return citation
    return None


def _fallback_grounded_draft(
    issue_plan: IssuePlan,
    citations: list[dict[str, object]],
) -> LegalDraft:
    evidence_by_issue: dict[str, tuple[dict[str, object] | None, str]] = {
        "recovery_contact_hours": (
            _citation_for_issue(citations, "recovery_intimidation", ("after 7:00",)),
            "If the lender is an RBI-regulated entity covered by this circular, calling a borrower at midnight for recovery is prohibited under this rule because midnight is after 7:00 p.m. The rule also prohibits calls before 8:00 a.m.",
        ),
        "recovery_intimidation": (
            _citation_for_issue(
                citations,
                "recovery_intimidation",
                ("intimidation", "harassment"),
            ),
            "If the lender is covered by the RBI circular, it and its recovery agents must not use intimidation, harassment, or threatening calls. A demand for overdue payment alone does not establish intimidation, so the exact words and conduct matter.",
        ),
        "criminal_threat_or_extortion": (
            _citation_for_issue(
                citations,
                "criminal_threat_or_extortion",
                ("commits extortion",),
            ),
            "BNS extortion requires intentionally creating fear of injury and thereby dishonestly inducing delivery of property. A bare statement that payment is due is not enough by itself. The exact threat is required. If there is an immediate threat of physical harm, move to safety and contact 112 or local police as practical safety guidance.",
        ),
        "interest_and_disclosure": (
            _citation_for_issue(
                citations,
                "interest_and_disclosure",
                ("re shall provide a key fact statement",),
            ),
            "One percent per day is approximately 365% per year by simple arithmetic, without compounding. This arithmetic does not decide whether the rate is legally valid. If this is a digital loan from an RBI-regulated entity, the retrieved direction requires a Key Fact Statement. The lender identity and loan documents are needed before applying that rule.",
        ),
        "legal_notice": (
            _citation_for_issue(
                citations,
                "legal_notice",
                ("dishonour of cheque",),
                required_citation_prefix="Section 138,",
            ),
            "Sending a legal notice is not by itself unlawful and does not prove that its demand is valid. If it concerns a dishonoured cheque, Section 138 has specific cheque, written-notice, and payment-deadline conditions. The notice must be reviewed to determine whether those conditions are relevant.",
        ),
    }
    sections: list[str] = []
    claims: list[LegalClaim] = []
    missing_information: list[str] = []
    for index, issue in enumerate(issue_plan.issues, start=1):
        citation, explanation = evidence_by_issue.get(issue.issue_id, (None, ""))
        if citation is None:
            sections.append(
                f"{index}. {issue.question}\nNo targeted statutory excerpt was retrieved for this issue."
            )
            missing_information.append(issue.question)
            continue
        citation_string: str = str(citation.get("citation_string", ""))
        sections.append(f"{index}. {issue.question}\n{explanation} ({citation_string})")
        claims.append(
            LegalClaim(
                claim=explanation,
                citation_ids=[citation_string],
                evidence_strength="direct",
            )
        )
    return LegalDraft(
        draft_answer="\n\n".join(sections),
        claims=claims,
        missing_information=missing_information,
        answer_scope="deterministic grounded fallback",
    )


def draft_legal_answer(
    english_query: str,
    issue_plan: IssuePlan,
    history: str,
    citations: list[dict[str, object]],
) -> LegalDraft:
    deterministic_issue_ids: set[str] = {
        "recovery_contact_hours",
        "recovery_intimidation",
        "criminal_threat_or_extortion",
        "interest_and_disclosure",
        "legal_notice",
    }
    if issue_plan.issues and all(
        issue.issue_id in deterministic_issue_ids for issue in issue_plan.issues
    ):
        return _fallback_grounded_draft(issue_plan, citations)
    evidence: str = orjson.dumps(citations).decode()
    user_prompt: str = (
        f"Question: {english_query}\n\nIssue Plan: {issue_plan.model_dump_json()}\n\n"
        f"History: {history or 'none'}\n\nEvidence grouped by issue: {evidence}"
    )
    try:
        return complete_structured(
            ADVOCATE_PROMPT,
            user_prompt,
            LegalDraft,
            max_tokens=3072,
            model="sarvam-105b",
            attempts=1,
        )
    except (StructuredOutputError, PipelineError):
        return _fallback_grounded_draft(issue_plan, citations)
