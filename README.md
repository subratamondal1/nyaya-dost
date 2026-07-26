# Nyaya Dost

A voice-in, voice-out legal-aid agent for people getting threatened by predatory loan recovery agents — built for the Sarvam Epoch Buildathon.

No typing, no forms, no reading English legal text. Speak the situation in Hindi (or another Indian language), and a grounded, cited legal answer is spoken straight back.

## Demo

<video src="docs/assets/nyaya-dost-demo.mp4" controls width="430">
  Your browser does not support inline video. <a href="docs/assets/nyaya-dost-demo.mp4">Download the demo (MP4)</a>.
</video>

*Real end-to-end run: a spoken question ("A recovery agent called me at midnight and said I would be sent to jail if I do not pay interest at 1% per day on my loan...") goes through the full multi-agent pipeline and comes back as a cited, spoken answer.*

## How it works

A LangGraph multi-agent pipeline:

1. **Intent** — classifies the query (legal question, urgent safety, greeting, capability).
2. **Facts** — extracts case facts (lender, loan amount, interest rate, threat type, contact timing).
3. **Retrieval** — hybrid dense+sparse search (`zeroentropy/zembed-1` + BM25 via Qdrant RRF fusion) over a corpus of the Bharatiya Nyaya Sanhita, the Negotiable Instruments Act, and the RBI Digital Lending Directions, 2025.
4. **Advocate** — drafts an answer, citing only what the retrieved excerpts actually support.
5. **Critic** — rejects any claim without an exact supporting citation.
6. **Judge** — makes the final release decision; only accepts claims it can verify against the excerpts, revises what it can, and abstains rather than fabricates.

The final answer is translated and spoken back via Sarvam TTS, chunked to respect the API's per-request character limit and stitched back into one continuous audio clip.

## Stack

- **Backend**: FastAPI, LangGraph, Qdrant, Sarvam AI (STT, translation, chat, TTS)
- **Frontend**: Next.js 16 (App Router), TypeScript, voice-first PWA

## Repo layout

- `backend/` — FastAPI service, agent graph, retrieval adapter
- `frontend/` — Next.js voice-first PWA
- `legal-corpus/` — source statutes + chunking pipeline
- `docs/assets/` — demo media
