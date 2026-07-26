import base64

from src.core.logger import get_logger
from src.core.memory import Memory
from src.core.sarvam import client as sarvam
from src.modules.legal_notice.features.analyze.schemas import (
    AdviceResponse,
    AnalyzeResponse,
    Citation,
)
from src.modules.legal_notice.implementations.retrieval_adapter import RetrievalAdapter

logger = get_logger(__name__)

SYSTEM_PROMPT = (
    "You are a calm legal first-responder for predatory loan-notice victims in India. "
    "Ground every claim in the provided statutory excerpts. Cite the exact section and "
    "sub-clause, never a bare section number. If the excerpts don't cover the question, "
    "say so plainly instead of guessing."
)


async def analyze(
    audio_bytes: bytes,
    session_id: str,
    memory: Memory,
    retrieval: RetrievalAdapter,
    target_lang_code: str = "hi-IN",
) -> AnalyzeResponse:
    memory.ensure_session(session_id)

    verbatim = sarvam.transcribe_verbatim(audio_bytes)
    translated = sarvam.transcribe_translate(audio_bytes)
    english_query = translated["translated_english_query"]

    memory.add_turn(
        session_id, "user", english_query, verbatim_hinglish=verbatim["transcript"]
    )

    citations = retrieval.retrieve(english_query)
    facts = memory.get_facts(session_id)
    recent = memory.recent_turns(session_id, limit=6)

    context_block = "\n\n".join(
        f"{c['citation_string']}: {c['content']}" for c in citations
    )
    history_block = "\n".join(f"{t['role']}: {t['content']}" for t in recent)
    facts_block = ", ".join(f"{k}={v}" for k, v in facts.items())

    user_prompt = (
        f"Known facts about this case: {facts_block or 'none yet'}\n\n"
        f"Recent conversation:\n{history_block}\n\n"
        f"Statutory excerpts:\n{context_block}\n\n"
        f"Current question: {english_query}"
    )

    reasoning = sarvam.chat_complete(SYSTEM_PROMPT, user_prompt)
    memory.add_turn(session_id, "assistant", reasoning)

    translated_reply = sarvam.translate_text(reasoning, target_lang_code)
    audio_bytes_out = sarvam.speak(translated_reply, target_lang_code)

    return AnalyzeResponse(
        summary_card=reasoning,
        citations=[
            Citation(
                citation_string=c["citation_string"],
                content=c["content"],
                score=c["score"],
            )
            for c in citations
        ],
        advice=AdviceResponse(
            language=target_lang_code,
            transcript=translated_reply,
            verbatim_transcript=verbatim["transcript"],
            audio_payload_b64=base64.b64encode(audio_bytes_out).decode(),
        ),
    )
