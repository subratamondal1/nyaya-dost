import base64
from typing import cast

from src.core.memory import Memory
from src.core.sarvam import client as sarvam
from src.modules.legal_notice.features.analyze.graph import run_agent_graph
from src.modules.legal_notice.features.analyze.schemas import (
    AdviceResponse,
    AnalyzeResponse,
    Citation,
)
from src.modules.legal_notice.implementations.retrieval_adapter import RetrievalAdapter

MAYURA_CHAR_LIMIT: int = 950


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


def finalize_response(
    verbatim_text: str,
    english_query: str,
    session_id: str,
    memory: Memory,
    retrieval: RetrievalAdapter,
    target_lang_code: str,
) -> AnalyzeResponse:
    outcome = run_agent_graph(english_query, session_id, memory, retrieval)
    translated_reply: str = (
        outcome.answer
        if target_lang_code == "en-IN"
        else translate_for_speech(outcome.answer, target_lang_code)
    )
    audio_bytes: bytes = sarvam.speak(translated_reply, target_lang_code)
    return AnalyzeResponse(
        summary_card=outcome.answer,
        citations=[
            Citation(
                citation_string=str(citation["citation_string"]),
                content=str(citation["content"]),
                score=float(cast(str | int | float, citation["score"])),
            )
            for citation in outcome.citations
        ],
        advice=AdviceResponse(
            language=target_lang_code,
            transcript=translated_reply,
            verbatim_transcript=verbatim_text,
            audio_payload_b64=base64.b64encode(audio_bytes).decode(),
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
    detected_language_code: str = str(verbatim.get("language_code") or target_lang_code)
    return finalize_response(
        verbatim_text=str(verbatim["transcript"]),
        english_query=str(translated["translated_english_query"]),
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
