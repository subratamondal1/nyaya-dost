# API Contract — LegalFriend

> Single source of truth between backend and frontend. Backend updates this first, then `schemas.py`, then hands off. Frontend implements Zod from this file, not from guessing.

## Endpoint

```
POST /api/v1/analyze
```

## Request — multipart/form-data

| Field | Type | Required | Notes |
|---|---|---|---|
| `audio` | file, any audio MIME (`audio/wav`, `audio/mp4`, etc.) | Yes | Full recorded clip, one upload, not streamed |

| Header | Required | Notes |
|---|---|---|
| `X-Session-Id` | Yes | Client-generated, persisted in `localStorage`, same value every turn in a conversation |

**Not yet implemented**: optional document image upload (OCR path). Backend only accepts `audio` today — do not build image-upload UI against this contract until this section is updated.

## Success response — 200

```json
{
  "summary_card": "string — the reasoning model's full answer, English",
  "citations": [
    { "citation_string": "Section 308(5), BNS 2023", "content": "string — full chunk text", "score": 0.62 }
  ],
  "advice": {
    "language": "hi-IN",
    "transcript": "string — reply translated to the user's language",
    "verbatim_transcript": "string — user's own spoken words, original language",
    "audio_payload_b64": "string — base64-encoded audio bytes, decode and play"
  }
}
```

`citations` can be an empty array. `audio_payload_b64` decodes to raw audio bytes — codec depends on Sarvam's TTS default (not yet locked, ask backend before assuming a container format).

## Error response — 502 (pipeline failure) or 500 (unhandled)

```json
{
  "error": {
    "stage": "string — which pipeline stage failed, e.g. 'transcribe_translate'",
    "message_en": "string — internal detail, do not show to user",
    "message_user": "कुछ गड़बड़ हो गई, दोबारा कोशिश करें। / Something went wrong, please try again."
  }
}
```

Always show `message_user` verbatim, never `message_en`, never a generic browser error screen.

## Example — curl

```bash
curl -X POST http://localhost:8000/api/v1/analyze \
  -H "X-Session-Id: abc-123" \
  -F "audio=@test_query.wav"
```

## CORS

Allowed by default: `http://localhost:3000`, `http://127.0.0.1:3000`.

For LAN-phone demo testing, backend sets `CORS_EXTRA_ORIGINS` in `backend/.env` as a JSON array, e.g. `CORS_EXTRA_ORIGINS=["http://192.168.1.5:3000"]`. Ask backend to add your current LAN IP before testing from a phone.

## Integration status

| Item | Backend | Frontend | Verified |
|---|---|---|---|
| Multipart upload | Ready | Pending | Pending |
| Success response | Ready | Pending | Pending |
| Localized errors | Ready | Pending | Pending |
| Audio playback | Ready | Pending | Pending |
| LAN phone demo | Ready | Pending | Pending |
