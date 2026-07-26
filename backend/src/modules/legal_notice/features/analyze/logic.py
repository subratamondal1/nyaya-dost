import base64
from functools import lru_cache
from typing import cast

from src.core.memory import Memory
from src.core.sarvam import client as sarvam
from src.modules.legal_notice.features.analyze.citation_sources import (
    source_url_for_act,
)
from src.modules.legal_notice.features.analyze.graph import run_agent_graph
from src.modules.legal_notice.features.analyze.schemas import (
    AdviceResponse,
    AnalyzeResponse,
    Citation,
)
from src.modules.legal_notice.implementations.retrieval_adapter import RetrievalAdapter

MAYURA_CHAR_LIMIT: int = 950
SIMPLE_RESPONSE_INTENTS: frozenset[str] = frozenset({"greeting", "capability"})
NO_SPEECH_RESPONSE_HI: str = (
    "नमस्ते। मैं लीगल फ्रेंड हूँ। मैं आपकी कैसे मदद कर सकती हूँ? मैं ऋण नोटिस, "
    "वसूली एजेंट की धमकियों, आपके अगले कदमों और प्रासंगिक कानूनी अंशों को आसान "
    "भाषा में समझने में मदद करती हूँ। कृपया अपना सवाल बोलें।"
)


def translate_for_speech(text: str, target_lang_code: str) -> str:
    sentences: list[str] = text.replace("\n", " ").split(". ")
    chunks: list[str] = []
    buffer: str = ""
    for sentence in sentences:
        piece: str = sentence if sentence.endswith((".", "!", "?")) else sentence + "."
        if buffer and len(buffer) + len(piece) > MAYURA_CHAR_LIMIT:
            chunks.append(buffer.strip())
            buffer = ""
        buffer += " " + piece
    if buffer.strip():
        chunks.append(buffer.strip())
    translated_chunks: list[str] = [
        sarvam.translate_text(chunk, target_lang_code) for chunk in chunks
    ]
    return " ".join(translated_chunks)


@lru_cache(maxsize=32)
def cached_simple_reply(answer: str, target_lang_code: str) -> tuple[str, str]:
    translated_reply: str = (
        answer
        if target_lang_code == "en-IN"
        else translate_for_speech(answer, target_lang_code)
    )
    audio_payload_b64: str = base64.b64encode(
        sarvam.speak(translated_reply, target_lang_code)
    ).decode()
    return translated_reply, audio_payload_b64


@lru_cache(maxsize=1)
def cached_no_speech_reply() -> str:
    return base64.b64encode(sarvam.speak(NO_SPEECH_RESPONSE_HI, "hi-IN")).decode()


def no_speech_response(verbatim_text: str) -> AnalyzeResponse:
    return AnalyzeResponse(
        summary_card=NO_SPEECH_RESPONSE_HI,
        citations=[],
        advice=AdviceResponse(
            language="hi-IN",
            transcript=NO_SPEECH_RESPONSE_HI,
            verbatim_transcript=verbatim_text,
            audio_payload_b64=cached_no_speech_reply(),
        ),
    )


def resolve_voice_language(language_code: object, fallback_language_code: str) -> str:
    detected_language_code: str = str(language_code or "").strip()
    if detected_language_code in {"en", "en-IN"}:
        return "en-IN"
    return detected_language_code or fallback_language_code


def finalize_response(
    verbatim_text: str,
    english_query: str,
    session_id: str,
    memory: Memory,
    retrieval: RetrievalAdapter,
    target_lang_code: str,
) -> AnalyzeResponse:
    outcome = run_agent_graph(english_query, session_id, memory, retrieval)
    if outcome.terminal_reason in SIMPLE_RESPONSE_INTENTS:
        translated_reply, audio_payload_b64 = cached_simple_reply(
            outcome.answer,
            target_lang_code,
        )
    else:
        translated_reply = (
            outcome.answer
            if target_lang_code == "en-IN"
            else translate_for_speech(outcome.answer, target_lang_code)
        )
        audio_payload_b64 = base64.b64encode(
            sarvam.speak(translated_reply, target_lang_code)
        ).decode()
    return AnalyzeResponse(
        summary_card=translated_reply,
        citations=[
            Citation(
                chunk_id=str(citation["chunk_id"]),
                citation_string=str(citation["citation_string"]),
                source_title=str(citation["act"]),
                source_url=source_url_for_act(str(citation["act"])),
                content=str(citation["content"]),
                score=float(cast(str | int | float, citation["score"])),
            )
            for citation in outcome.citations
        ],
        advice=AdviceResponse(
            language=target_lang_code,
            transcript=translated_reply,
            verbatim_transcript=verbatim_text,
            audio_payload_b64=audio_payload_b64,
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
    verbatim_text: str = str(verbatim.get("transcript") or "").strip()
    if not verbatim_text:
        return no_speech_response(verbatim_text)
    detected_language_code: str = resolve_voice_language(
        verbatim.get("language_code"),
        target_lang_code,
    )
    english_query: str = (
        verbatim_text
        if detected_language_code == "en-IN"
        else str(sarvam.transcribe_translate(audio_bytes)["translated_english_query"])
    )
    return finalize_response(
        verbatim_text=verbatim_text,
        english_query=english_query,
        session_id=session_id,
        memory=memory,
        retrieval=retrieval,
        target_lang_code=detected_language_code,
    )


async def analyze_text(
    query: str,
    session_id: str,
    memory: Memory,
    retrieval: RetrievalAdapter,
    target_lang_code: str = "hi-IN",
    source_lang_code: str = "en-IN",
) -> AnalyzeResponse:
    english_query: str = (
        query
        if source_lang_code == "en-IN"
        else sarvam.translate_text(query, "en-IN", source_lang_code=source_lang_code)
    )
    return finalize_response(
        verbatim_text=query,
        english_query=english_query,
        session_id=session_id,
        memory=memory,
        retrieval=retrieval,
        target_lang_code=target_lang_code,
    )
