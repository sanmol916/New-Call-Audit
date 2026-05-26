# Call Audit

Audit every IndiaMART call so no lead can be silently stolen.

A business gets leads from IndiaMART and ~10 callers phone each lead. Some
callers tell the customer "we can't help" and then take the order outside the
company, pocketing the revenue. This tool records every call (or accepts
uploads), transcribes them, summarizes what happened with AI, and tags each
call as 🟢 **Converted**, 🟡 **Likely**, 🔴 **Lost**, or ⚪ **Unclear** — with
red-flag detection for classic lead-theft patterns.

## What's in this MVP (Phase 1)

| Capability | Where |
|---|---|
| FastAPI backend with upload → transcribe → analyze pipeline | `backend/` |
| Next.js owner dashboard (KPIs, calls list, detail, override) | `frontend/` |
| Whisper transcription + GPT-4o-mini analysis (Hindi/English/Hinglish) | `backend/app/services.py` |
| Mock mode when no API key — UI fully demoable without spending | auto |
| Spec docs (requirements, design, full phase roadmap) | `.kiro/specs/call-audit/` |

**Recording strategy:** Option C — company-issued phones with native call
recording. Phase 2 ships a tiny Android watcher app that auto-uploads new
recordings; for now the dashboard accepts manual uploads.

## Run it locally

You need Python 3.10+ and Node 18+.

### Backend

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # optional: paste OPENAI_API_KEY
uvicorn app.main:app --reload --port 8000
```

API docs at http://localhost:8000/docs.

### Frontend

```bash
cd frontend
npm install
cp .env.example .env.local    # default points at http://localhost:8000
npm run dev
```

Dashboard at http://localhost:3000. Upload any call recording from the
**Upload** button and watch the pipeline status update live.

## Mock mode (no OpenAI key)

Leave `OPENAI_API_KEY` empty in `backend/.env` and the pipeline returns
canned analysis showing a sample lead-theft pattern. The dashboard shows
an amber "Mock mode" banner. Useful for demos and UI iteration.

## Project layout

```
.
├── .kiro/specs/call-audit/   spec docs — requirements, design, tasks
├── backend/                  FastAPI app
│   ├── app/
│   │   ├── main.py           routes + pipeline orchestration
│   │   ├── models.py         SQLAlchemy: User, Lead, Call
│   │   ├── schemas.py        Pydantic request/response models
│   │   ├── services.py       Whisper + GPT-4o-mini (single swap point)
│   │   ├── config.py         env-driven settings
│   │   └── database.py       SQLAlchemy engine
│   ├── requirements.txt
│   └── .env.example
└── frontend/                 Next.js 14 dashboard
    ├── app/
    │   ├── page.tsx                  dashboard + KPIs + calls table
    │   ├── upload/page.tsx           multipart upload form
    │   └── calls/[id]/page.tsx       call detail (live polling)
    ├── components/StatusBadge.tsx    green/yellow/red/gray pill
    └── lib/api.ts                    typed backend client
```

## How the AI decides verdicts

The analyzer is given:

1. The transcript.
2. The business context (what your company sells — set in `.env`).
3. A list of red-flag patterns to watch for: caller falsely claims the
   product is unavailable, quotes inflated prices, asks customer to call
   their personal number, hangs up fast on a hot lead, etc.

It returns strict JSON with: summary, verdict, confidence, customer's key
statements, caller's promises, red flags, recommended next action, and
detected language. The owner can override the verdict from the call detail
page.

## Roadmap (the rest of the system)

The spec at `.kiro/specs/call-audit/tasks.md` has the full breakdown.
Headline phases:

1. **Phase 1 — this scaffold.** Upload + analyze + dashboard.
2. **Phase 2 — phone watcher app.** Android service on company phones that
   auto-uploads native call recordings. Adds auth and S3 storage.
3. **Phase 3 — Exotel integration.** Virtual numbers + sticky agent
   routing. This is the *real* anti-theft keystone — customers never see
   caller's personal number, so they can't be lured off-platform.
4. **Phase 4 — IndiaMART ingestion.** Auto-pull leads, auto-assign, alert
   on untouched leads.
5. **Phase 5 — WhatsApp logging.** Most leakage happens on WhatsApp;
   integrate Business API and run the same analyzer over chats.
6. **Phase 6 — Anomaly detection.** Per-caller flag-rate baselines, alerts
   when a caller's behavior deviates from the team.

## Switching to better Hindi transcription

`backend/app/services.py` is the only place transcription is called.
Replace the body of `transcribe_audio()` with a call to
[Sarvam AI](https://www.sarvam.ai/) for stronger Hindi/Hinglish accuracy —
no other code needs to change.

## License

Private project.
