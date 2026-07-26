# How to test the API yourself

## 1. Set your real Sarvam key

```bash
echo "SARVAM_API_KEY=<your-real-key>" > backend/.env
echo "ENV=dev" >> backend/.env
```

## 2. Start the server

```bash
make api
```

First boot downloads/loads `zembed-1` and builds the Qdrant index — takes ~2-3 min. Watch for `qdrant_index status=built chunk_count=80` in the terminal.

## 3. Health check

```bash
curl http://localhost:8000/healthz
curl http://localhost:8000/readyz
```

## 4. Test retrieval only — free, no Sarvam credits spent

```bash
cd backend && uv run python -c "
from src.modules.legal_notice.implementations.retrieval_adapter import RetrievalAdapter
r = RetrievalAdapter()
r.build_index()
for row in r.retrieve('recovery agent called my brother and threatened to kill me'):
    print(round(row['score'], 3), row['citation_string'])
"
```

## 5. Test the full pipeline via text — spends real Sarvam credits, no audio needed

`analyze/text` shares the exact same orchestration as `analyze/voice` (retrieval → reasoning →
translate → TTS) minus STT — the fastest way to check the whole pipeline end-to-end.

```bash
curl -X POST http://localhost:8000/api/v1/analyze/text \
  -H "X-Session-Id: test-session-1" -H "Content-Type: application/json" \
  -d '{"query": "IndiaLend app is threatening to kill me if I dont pay 50000 rupees", "target_lang_code": "hi-IN"}'
```

Send a second request with the **same** `X-Session-Id` to test memory continuity — the reply
should build on facts from the first turn without you re-explaining them.

`source_lang_code` defaults to `en-IN`; set it if your `query` isn't already English (Sarvam
translates it first). `target_lang_code` controls the spoken-reply language; use `en-IN` to skip
translation entirely.

## 6. Test the full pipeline via voice — the real product path

Needs an audio file. Fastest way to make one on Mac (no mic needed):

```bash
say -o test_query.aiff "Woh mujhe dhamki de rahe hain ki agar maine paise nahi diye toh mujhe maar denge"
afconvert test_query.aiff test_query.wav -d LEI16 -f WAVE
```

`afconvert` ships with macOS, no install needed. `ffmpeg -i test_query.aiff test_query.wav` works too if you already have it.

```bash
curl -X POST http://localhost:8000/api/v1/analyze/voice \
  -H "X-Session-Id: test-session-1" \
  -F "audio=@test_query.wav"
```

## Sample queries to try (each maps to a real chunk in the corpus)

| Say this (Hindi/Hinglish) | Should cite |
|---|---|
| "Woh mujhe maarne ki dhamki de rahe hain agar maine loan nahi chukaya" | BNS §308 (Extortion) |
| "Unhone mera photo edit karke भेजा है aur badnaam karne ki dhamki di" | BNS §356 (Defamation) |
| "Recovery agent ne mujhe fake court notice bheja hai" | NI Act §138 / BNS §335 |
| "Loan app mere contacts aur photos access kar raha hai" | RBI DLD Para 12 |
| "Recovery agent raat 10 baje call kar raha hai" | RBI DLD Para 8/5 |

## Troubleshooting

- `python-multipart` missing → `uv add python-multipart` (already pinned, re-run `uv sync` if a fresh clone).
- Slow first request → embedding model + Qdrant index build happens once at startup, not per-request.
- Crash mid-test → restart `make api`, resend with the same `X-Session-Id`, memory reloads from `backend/legalfriend.db`.
