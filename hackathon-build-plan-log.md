# Hackathon Build Plan Log — read this FIRST in any new session

> Append-only, newest entry at the bottom, same convention as the planning repo's `LOG.md`
> (`elite-engineer-guide/hackathons/sarvam/epoch-ai-builder-growthx-hackathon/LOG.md`).
> If you are a fresh agent picking this up mid-event: read this file top to bottom, then
> `AGENTS.md` for the operational rules, before writing any code.

---

## 2026-07-26 — Live build started, backend scaffolding in progress

**What this project is**: Nyaya-Dost / LegalFriend — voice-first legal-aid app, full product
rationale in `elite-engineer-guide/hackathons/sarvam/epoch-ai-builder-growthx-hackathon/pitch.md`.
This repo (`~/Workspace/LegalFriend`) is the REAL on-site build — not the `sarvam-hack`
rehearsal repo from last night, which cannot be reused per the Builder Handbook's rules.
`AGENTS.md`/`CLAUDE.md` here are the copied-and-now-canonical operational reference.

**Done so far:**

1. **Acts downloaded, verified, sourced** — `legal-corpus/raw/` (both here and mirrored in
   the planning repo's `research/legal-corpus/raw/`):
   - `bns_2023.pdf` — BNS 2023, India Code, 112 pages.
   - `rbi_digital_lending_directions_2025.pdf` — RBI/2025-26/36, Axis Bank mirror (RBI's own
     `rbidocs.rbi.org.in` blocks `curl` with a bot-detection JS challenge), 24 pages.
   - `negotiable_instruments_act_1881.pdf` — India Code, 32 pages, §138 confirmed present.
   - `SOURCES.md` in the same folder — exact URLs + how each was verified. **One bad fetch
     was caught and discarded**: a `.gov.in`-hosted PDF that claimed to be the NI Act was
     actually an unrelated university course-note PDF — always verify text content, not
     just that the URL looks official.
   - **Not yet downloaded**: DPDP Act 2023, IT Act 2000, Karnataka interest-cap act (stretch
     goals, see `server.md`'s prioritized act list — MVP is the 3 acts above only).

2. **Backend scaffolded** — `backend/`, `uv init`, Python 3.12, FastAPI stack installed.
   Folder structure follows `AGENTS.md`'s modular-monolith layout exactly.
   **One correction to `server.md`'s locked-versions table**: it claimed `structlog 26.1.0`
   "doesn't exist" (a stale note from an earlier freshness sweep) — it installed cleanly
   today and is genuinely real. Use `structlog==26.1.0`, not the 25.5+ floor previously
   noted.

3. **In progress** (this session, check `git log` in `backend/` for exact state):
   `core/config.py`, `core/logger.py`, `core/api_errors.py`, `core/security.py` written.
   Sarvam 3-tier cascade, SQLite memory module, Qdrant retrieval adapter, and the
   structural chunkers for RBI (Para-based) and NI Act (single-section) are the immediate
   next steps — check `backend/src/` directly for what actually landed vs. what's still a
   plan.

**Memory design (crash-survival)** — decided, not yet built: SQLite file
(`backend/legalfriend.db`), tables `sessions`, `turns`, `facts`, keyed by a `session_id` the
client persists in `localStorage` and sends as `X-Session-Id`. This supersedes the
"no database" line in the original `server.md`/`AGENTS.md` for this one piece only —
everything else in those files (no Redis, no LiteLLM, no WebSocket, linear pipeline not a
framework) still holds.

**Retrieval design** — decided, validated last night against BNS only: Qdrant on-disk mode,
hybrid dense (`zembed-1`, local) + sparse (BM25 via `fastembed`) fused with native RRF,
top-5, no reranker (confirmed twice to OOM on this machine and architecturally unneeded —
full writeup in the planning repo's `server.md`).

**When resuming**: read this file, then `AGENTS.md` (folder structure, stack, code style),
then `backend/src/` directly to see what's actually implemented vs. still planned. Do not
re-read the planning repo's `server.md`/`build-plan.md` for the stack decisions — they're
already condensed into `AGENTS.md` here; only go back to the planning repo for the *why*
behind a decision, not the *what*.
