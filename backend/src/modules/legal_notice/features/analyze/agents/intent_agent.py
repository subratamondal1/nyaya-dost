import orjson
from pydantic import ValidationError

from src.core.sarvam import client as sarvam
from src.modules.legal_notice.features.analyze.agents.parsing import parse_json_response
from src.modules.legal_notice.features.analyze.state import IntentDecision

INTENT_PROMPT: str = """Classify the user message for an Indian legal first-responder.
Return strict JSON only.
Valid intents: greeting, capability, legal_question, urgent_safety, clarification, unsupported.
Use greeting for hello or small talk. Use capability for asking what the product can do.
Use urgent_safety for immediate threats of violence, self-harm, or danger.
Use clarification when a legal question lacks the minimum facts needed to identify the issue.
Only legal_question may set needs_retrieval to true.
Schema: {"intent":"...","needs_retrieval":bool,"needs_clarification":bool,"urgency":"normal|urgent","reason":"..."}"""

GREETING_MESSAGES: frozenset[str] = frozenset(
    {"hi", "hello", "hey", "namaste", "namaskar", "good morning", "good evening"}
)
CAPABILITY_PHRASES: tuple[str, ...] = (
    "what can you help",
    "what can you do",
    "how can you help",
    "what do you do",
    "how does this work",
    "tell me about this",
    "tell me about legalfriend",
    "what is legalfriend",
    "about this app",
)
LEGAL_QUERY_PHRASES: tuple[str, ...] = (
    "legal notice",
    "court notice",
    "section ",
    "cheque",
    "dishonour",
    "dishonored",
    "loan",
    "lender",
    "recovery agent",
    "criminal case",
    "rbi",
    "repayment",
    "debt",
    "emi",
)


def classify_intent(english_query: str, recent_history: str) -> IntentDecision:
    normalized_query: str = " ".join(english_query.lower().strip().split())
    if normalized_query in GREETING_MESSAGES:
        return IntentDecision(
            intent="greeting",
            needs_retrieval=False,
            needs_clarification=False,
            urgency="normal",
            reason="deterministic_greeting",
        )
    if any(phrase in normalized_query for phrase in CAPABILITY_PHRASES):
        return IntentDecision(
            intent="capability",
            needs_retrieval=False,
            needs_clarification=False,
            urgency="normal",
            reason="deterministic_capability",
        )
    if any(phrase in normalized_query for phrase in LEGAL_QUERY_PHRASES):
        return IntentDecision(
            intent="legal_question",
            needs_retrieval=True,
            needs_clarification=False,
            urgency="normal",
            reason="deterministic_legal_query",
        )
    user_prompt: str = f"Recent conversation:\n{recent_history or 'none'}\n\nUser message:\n{english_query}"
    raw: str = sarvam.chat_complete(
        INTENT_PROMPT,
        user_prompt,
        model="sarvam-30b",
        max_tokens=512,
    )
    try:
        return parse_json_response(raw, IntentDecision)
    except (orjson.JSONDecodeError, ValidationError):
        return IntentDecision(
            intent="clarification",
            needs_retrieval=False,
            needs_clarification=True,
            urgency="normal",
            reason="intent_output_unavailable",
        )
