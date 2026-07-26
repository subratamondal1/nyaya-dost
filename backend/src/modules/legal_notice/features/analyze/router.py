from fastapi import APIRouter, Header, Request, UploadFile

from src.modules.legal_notice.features.analyze.logic import analyze
from src.modules.legal_notice.features.analyze.schemas import AnalyzeResponse

router = APIRouter()


@router.post("/api/v1/analyze", response_model=AnalyzeResponse)
async def analyze_endpoint(
    request: Request,
    audio: UploadFile,
    x_session_id: str = Header(...),
) -> AnalyzeResponse:
    audio_bytes = await audio.read()
    return await analyze(
        audio_bytes=audio_bytes,
        session_id=x_session_id,
        memory=request.app.state.memory,
        retrieval=request.app.state.retrieval,
    )
