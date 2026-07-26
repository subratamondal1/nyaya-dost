from fastapi import APIRouter, Header, Request, UploadFile

from src.modules.legal_notice.features.analyze.logic import analyze_text, analyze_voice
from src.modules.legal_notice.features.analyze.schemas import (
    AnalyzeResponse,
    AnalyzeTextRequest,
)

router = APIRouter()


@router.post("/api/v1/analyze/voice", response_model=AnalyzeResponse)
async def analyze_voice_endpoint(
    request: Request,
    audio: UploadFile,
    x_session_id: str = Header(...),
) -> AnalyzeResponse:
    audio_bytes = await audio.read()
    return await analyze_voice(
        audio_bytes=audio_bytes,
        session_id=x_session_id,
        memory=request.app.state.memory,
        retrieval=request.app.state.retrieval,
    )


@router.post("/api/v1/analyze/text", response_model=AnalyzeResponse)
async def analyze_text_endpoint(
    request: Request,
    body: AnalyzeTextRequest,
    x_session_id: str = Header(...),
) -> AnalyzeResponse:
    return await analyze_text(
        query=body.query,
        session_id=x_session_id,
        memory=request.app.state.memory,
        retrieval=request.app.state.retrieval,
        target_lang_code=body.target_lang_code,
        source_lang_code=body.source_lang_code,
    )
