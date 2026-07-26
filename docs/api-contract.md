# API Contract — LegalFriend

> Single source of truth between backend and frontend. Backend updates this first, then `schemas.py`, then hands off. Frontend implements Zod from this file, not from guessing.

## Endpoints

```
POST /api/v1/analyze/voice   — multipart audio, the real product path
POST /api/v1/analyze/text    — JSON text, same orchestration, no STT
```

Both share one pipeline (`run_pipeline` in `logic.py`) and return the identical response shape below. `analyze/text` exists to test/debug the retrieval→reasoning→translate→TTS chain without recording audio each time — frontend should build against `analyze/voice`.

## Request — `POST /api/v1/analyze/voice`, multipart/form-data

| Field | Type | Required | Notes |
|---|---|---|---|
| `audio` | file, any audio MIME (`audio/wav`, `audio/mp4`, etc.) | Yes | Full recorded clip, one upload, not streamed |

## Request — `POST /api/v1/analyze/text`, application/json

| Field | Type | Required | Notes |
|---|---|---|---|
| `query` | string | Yes | The question, in `source_lang_code`'s language |
| `source_lang_code` | string | No, default `en-IN` | Set if `query` isn't already English |
| `target_lang_code` | string | No, default `hi-IN` | Language of the spoken reply |

Both endpoints share this header:

| Header | Required | Notes |
|---|---|---|
| `X-Session-Id` | Yes | Client-generated, persisted in `localStorage`, same value every turn in a conversation |

**Not yet implemented**: optional document image upload (OCR path) on either endpoint.

## Success response — 200 (both endpoints)

```json
{
  "summary_card": "string — the reasoning model's full answer, English",
  "citations": [
    { "citation_string": "Section 308(5), BNS 2023", "content": "string — full chunk text", "score": 0.62 }
  ],
  "advice": {
    "language": "hi-IN",
    "transcript": "string — reply translated to the user's language",
    "verbatim_transcript": "string — user's own words, original language/script",
    "audio_payload_b64": "string — base64-encoded audio bytes, decode and play"
  }
}
```

`citations` can be an empty array. `audio_payload_b64` decodes to raw audio bytes — codec depends on Sarvam's TTS default (not yet locked, ask backend before assuming a container format).

## Error response — 502 (pipeline failure) or 500 (unhandled)

```json
{
  "error": {
    "stage": "string — which pipeline stage failed, e.g. 'translate_text'",
    "message_en": "string — internal detail, do not show to user",
    "message_user": "कुछ गड़बड़ हो गई, दोबारा कोशिश करें। / Something went wrong, please try again."
  }
}
```

Always show `message_user` verbatim, never `message_en`, never a generic browser error screen.

## Example — curl

```bash
curl -X POST http://localhost:8000/api/v1/analyze/voice \
  -H "X-Session-Id: abc-123" \
  -F "audio=@test_query.wav"

curl -X POST http://localhost:8000/api/v1/analyze/text \
  -H "X-Session-Id: abc-123" -H "Content-Type: application/json" \
  -d '{"query": "They are threatening to kill me if I dont pay", "target_lang_code": "hi-IN"}'
```

## CORS

Allowed by default: `http://localhost:3000`, `http://127.0.0.1:3000`.

For LAN-phone demo testing, backend sets `CORS_EXTRA_ORIGINS` in `backend/.env` as a JSON array, e.g. `CORS_EXTRA_ORIGINS=["http://192.168.1.5:3000"]`. Ask backend to add your current LAN IP before testing from a phone.

## Integration status

| Item | Backend | Frontend | Verified |
|---|---|---|---|
| `analyze/text` full pipeline | Ready | N/A | **Verified live** — real citation, translation, TTS, multi-turn memory |
| `analyze/voice` multipart upload | Ready | Pending | Pending — STT calls untested against real audio |
| Success response | Ready | Pending | Verified via `analyze/text` |
| Localized errors | Ready | Pending | Verified live — bad model name → correct `message_user` |
| Audio playback | Ready | Pending | Backend confirmed (real audio bytes returned); frontend playback untested |
| LAN phone demo | Ready | Pending | Pending |
