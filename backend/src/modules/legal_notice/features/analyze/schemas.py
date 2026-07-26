from pydantic import BaseModel


class Citation(BaseModel):
    citation_string: str
    content: str
    score: float


class AdviceResponse(BaseModel):
    language: str
    transcript: str
    verbatim_transcript: str
    audio_payload_b64: str


class AnalyzeResponse(BaseModel):
    summary_card: str
    citations: list[Citation]
    advice: AdviceResponse
