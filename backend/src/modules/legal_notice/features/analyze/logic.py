import base64
import json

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

EXTRACTION_SYSTEM_PROMPT = (
    "Extract case facts from the user's message as strict JSON only, no prose, no markdown "
    'fences. Schema: {"lender_name": string|null, "loan_amount": string|null, '
    '"threat_type": string|null}. Use null for anything not mentioned.'
)

FACT_KEYS = ("lender_name", "loan_amount", "threat_type")

MAYURA_CHAR_LIMIT = 950


def translate_for_speech(text: str, target_lang_code: str) -> str:
    sentences = text.replace("\n", " ").split(". ")
    chunks: list[str] = []
    buffer = ""
    for sentence in sentences:
        piece = sentence if sentence.endswith((".", "!", "?")) else sentence + "."
        if buffer and len(buffer) + len(piece) > MAYURA_CHAR_LIMIT:
            chunks.append(buffer.strip())
            buffer = ""
        buffer += " " + piece
    if buffer.strip():
        chunks.append(buffer.strip())

    translated_chunks = [
        sarvam.translate_text(chunk, target_lang_code) for chunk in chunks
    ]
    return " ".join(translated_chunks)


def extract_facts(memory: Memory, session_id: str, english_query: str) -> None:
    raw = sarvam.chat_complete(
        EXTRACTION_SYSTEM_PROMPT, english_query, model="sarvam-30b", max_tokens=1536
    )
    cleaned = (
        raw.strip()
        .removeprefix("```json")
        .removeprefix("```")
        .removesuffix("```")
        .strip()
    )
    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError:
        logger.warning("fact_extraction_unparseable", raw=raw)
        return

    for key in FACT_KEYS:
        value = parsed.get(key)
        if value:
            memory.set_fact(session_id, key, str(value))


async def run_pipeline(
    verbatim_text: str,
    english_query: str,
    session_id: str,
    memory: Memory,
    retrieval: RetrievalAdapter,
    target_lang_code: str,
) -> AnalyzeResponse:
    memory.ensure_session(session_id)
    memory.add_turn(session_id, "user", english_query, verbatim_hinglish=verbatim_text)
    extract_facts(memory, session_id, english_query)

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

    translated_reply = (
        reasoning
        if target_lang_code == "en-IN"
        else translate_for_speech(reasoning, target_lang_code)
    )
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
            verbatim_transcript=verbatim_text,
            audio_payload_b64=base64.b64encode(audio_bytes_out).decode(),
        ),
    )


async def analyze_voice(
    audio_bytes: bytes,
    session_id: str,
    memory: Memory,
    retrieval: RetrievalAdapter,
    target_lang_code: str = "hi-IN",
) -> AnalyzeResponse:
    verbatim = sarvam.transcribe_verbatim(audio_bytes)
    translated = sarvam.transcribe_translate(audio_bytes)
    return await run_pipeline(
        verbatim_text=verbatim["transcript"],
        english_query=translated["translated_english_query"],
        session_id=session_id,
        memory=memory,
        retrieval=retrieval,
        target_lang_code=target_lang_code,
    )


async def analyze_text(
    query: str,
    session_id: str,
    memory: Memory,
    retrieval: RetrievalAdapter,
    target_lang_code: str = "hi-IN",
    source_lang_code: str = "en-IN",
) -> AnalyzeResponse:
    english_query = (
        query
        if source_lang_code == "en-IN"
        else sarvam.translate_text(query, "en-IN", source_lang_code=source_lang_code)
    )
    return await run_pipeline(
        verbatim_text=query,
        english_query=english_query,
        session_id=session_id,
        memory=memory,
        retrieval=retrieval,
        target_lang_code=target_lang_code,
    )
