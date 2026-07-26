from src.core.sarvam import client as sarvam
from src.modules.legal_notice.features.analyze.agents.parsing import parse_json_response
from src.modules.legal_notice.features.analyze.state import CaseFacts

FACT_PROMPT: str = """Extract only case facts from this Indian legal question.
Return strict JSON only. Do not infer facts not stated.
Schema: {"lender_name":string|null,"loan_amount":string|null,"threat_type":string|null,"missing_information":[string]}"""


def extract_case_facts(english_query: str) -> CaseFacts:
    raw: str = sarvam.chat_complete(
        FACT_PROMPT,
        english_query,
        model="sarvam-30b",
        max_tokens=768,
    )
    return parse_json_response(raw, CaseFacts)
