from collections.abc import Callable

from tenacity import retry, stop_after_attempt, wait_fixed

from src.core.logger import get_logger
from src.core.sarvam import sdk_tier

logger = get_logger(__name__)


def _with_retry[T](fn: Callable[[], T]) -> T:
    return retry(stop=stop_after_attempt(2), wait=wait_fixed(1), reraise=True)(fn)()


def identify_language(text: str) -> dict:
    try:
        result = _with_retry(lambda: sdk_tier.identify_language(text))
        logger.info(
            "sarvam_tier", capability="identify_language", tier="sdk", status="ok"
        )
        return result
    except Exception as exc:
        logger.warning(
            "sarvam_tier",
            capability="identify_language",
            tier="sdk",
            status="failed",
            error=str(exc),
        )
        raise


def transcribe_verbatim(audio_bytes: bytes, filename: str = "audio.wav") -> dict:
    try:
        result = _with_retry(
            lambda: sdk_tier.transcribe_verbatim(audio_bytes, filename)
        )
        logger.info(
            "sarvam_tier", capability="transcribe_verbatim", tier="sdk", status="ok"
        )
        return result
    except Exception as exc:
        logger.warning(
            "sarvam_tier",
            capability="transcribe_verbatim",
            tier="sdk",
            status="failed",
            error=str(exc),
        )
        raise


def transcribe_translate(audio_bytes: bytes, filename: str = "audio.wav") -> dict:
    try:
        result = _with_retry(
            lambda: sdk_tier.transcribe_translate(audio_bytes, filename)
        )
        logger.info(
            "sarvam_tier", capability="transcribe_translate", tier="sdk", status="ok"
        )
        return result
    except Exception as exc:
        logger.warning(
            "sarvam_tier",
            capability="transcribe_translate",
            tier="sdk",
            status="failed",
            error=str(exc),
        )
        raise


def translate_text(text: str, target_lang_code: str) -> str:
    try:
        result = _with_retry(lambda: sdk_tier.translate_text(text, target_lang_code))
        logger.info("sarvam_tier", capability="translate_text", tier="sdk", status="ok")
        return result
    except Exception as exc:
        logger.warning(
            "sarvam_tier",
            capability="translate_text",
            tier="sdk",
            status="failed",
            error=str(exc),
        )
        raise


def speak(text: str, target_lang_code: str) -> bytes:
    try:
        result = _with_retry(lambda: sdk_tier.speak(text, target_lang_code))
        logger.info("sarvam_tier", capability="speak", tier="sdk", status="ok")
        return result
    except Exception as exc:
        logger.warning(
            "sarvam_tier",
            capability="speak",
            tier="sdk",
            status="failed",
            error=str(exc),
        )
        raise


def chat_complete(system_prompt: str, user_prompt: str) -> str:
    try:
        result = _with_retry(lambda: sdk_tier.chat_complete(system_prompt, user_prompt))
        logger.info("sarvam_tier", capability="chat_complete", tier="sdk", status="ok")
        return result
    except Exception as exc:
        logger.warning(
            "sarvam_tier",
            capability="chat_complete",
            tier="sdk",
            status="failed",
            error=str(exc),
        )
        raise
