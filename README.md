# Call Audit

Audit every IndiaMART call so no lead can be silently stolen.

A business gets leads from IndiaMART and ~10 callers phone each lead. Some
callers tell the customer "we can't help" and then take the order outside the
company, pocketing the revenue. This tool ingests call recordings (manual
upload now, auto-capture in Phase 2), transcribes them, summarizes what
happened with AI, and tags each call as 🟢 **Converted**, 🟡 **Likely**,
🔴 **Lost**, or ⚪ **Unclear** — with red-flag detection for classic
lead-theft patterns.

## What works today

- Owner login (single shared password, signed HttpOnly cookie)
- Upload any call recording → transcribe → AI analysis → verdict + red flags
- Dashboard with KPIs, calls list, detail page, owner verdict override
- Mock mode when no OpenAI key (fully demoable for free)
- Pluggable cloud storage (local / Cloudflare R2 / Supabase / AWS S3)
- Pluggable database (SQLite / Postgres)
- Production-ready: Dockerfile, render.yaml, CORS + cookie config baked in

## Run locally

You need Python 3.10+ and Node 18+.

### Backend

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env       # leave OWNER_PASSWORD blank to skip login during dev
uvicorn app.main:app --reload --port 8000
```

API docs: http://localhost:8000/docs

### Frontend

```bash
cd frontend
npm install
cp .env.example .env.local
npm run dev
```

Open http://localhost:3000.

## Deploy for free in ~15 minutes

### Free stack

| Piece          | Service                  | Free tier                          |
|----------------|--------------------------|------------------------------------|
| Frontend       | Vercel                   | unlimited (hobby)                  |
| Backend        | Render                   | 750 hrs/mo (sleeps after 15min)    |
| Database       | Supabase Postgres        | 500 MB                             |
| Audio storage  | Cloudflare R2            | 10 GB + free egress                |
| AI             | OpenAI API               | pay-as-you-go (~₹1 per call)       |

### Step 1 — Supabase Postgres (3 min)

1. Sign up at https://supabase.com → New project → choose region close to India.
2. Wait for the project to provision.
3. Project Settings → Database → **Connection string** → URI tab. Copy it.
4. Replace the prefix `postgresql://` with `postgresql+psycopg://` (this lets
   the Python driver `psycopg` v3 handle it).

You'll paste this into Render later as `DATABASE_URL`.

### Step 2 — Cloudflare R2 (5 min)

1. Sign up at https://dash.cloudflare.com → R2.
2. Create a bucket called `call-audit-audio` (any name, no spaces).
3. Manage R2 API Tokens → Create API token → grant **Object Read & Write**
   on this bucket. Copy the **Access Key ID**, **Secret Access Key**, and the
   **S3 endpoint** for your account (looks like
   `https://<account>.r2.cloudflarestorage.com`).

You'll paste these into Render in the next step.

### Step 3 — Render backend (5 min)

1. Push this repo to GitHub (already done).
2. https://render.com → New + → **Blueprint** → connect your GitHub repo.
   Render reads `render.yaml` and proposes the service.
3. Click **Apply**. Render starts building. Then go to the service
   → **Environment** and fill in:

   | Variable             | Value                                              |
   |----------------------|----------------------------------------------------|
   | `OWNER_PASSWORD`     | a strong password — this is the dashboard login    |
   | `FRONTEND_ORIGIN`    | leave blank for now, set after Vercel step 4       |
   | `DATABASE_URL`       | from Supabase, prefix `postgresql+psycopg://`      |
   | `S3_BUCKET`          | `call-audit-audio`                                 |
   | `S3_ENDPOINT_URL`    | `https://<account>.r2.cloudflarestorage.com`       |
   | `S3_ACCESS_KEY_ID`   | from Cloudflare R2                                 |
   | `S3_SECRET_ACCESS_KEY`| from Cloudflare R2                                |
   | `OPENAI_API_KEY`     | optional — leave blank for mock mode               |
   | `BUSINESS_CONTEXT`   | what your company sells (one sentence)             |

4. Save. The service redeploys. When it shows "Live", note the URL — looks
   like `https://call-audit-api.onrender.com`. Hit
   `https://...onrender.com/api/health` in your browser → should return JSON.

### Step 4 — Vercel frontend (3 min)

1. https://vercel.com → New Project → import the same GitHub repo.
2. Set **Root Directory** to `frontend`.
3. **Environment Variables** → add `NEXT_PUBLIC_API_BASE` =
   `https://call-audit-api.onrender.com` (your Render URL).
4. Deploy. Note the URL — looks like `https://call-audit.vercel.app`.

### Step 5 — wire them together (1 min)

Back in Render → service → Environment → set `FRONTEND_ORIGIN` =
`https://call-audit.vercel.app` (your Vercel URL). Save. The service
redeploys with proper CORS.

### Step 6 — log in

Open your Vercel URL. You'll be redirected to `/login`. Enter the
`OWNER_PASSWORD` you set on Render. You're in.

Upload a recording from the Upload page. The pipeline runs in the background
on Render and the dashboard polls the status every few seconds.

## Notes & gotchas

- **Render free sleeps after 15 min idle.** First request after idle takes
  ~30 seconds while the container wakes. Acceptable for an audit tool.
  Upgrade to Render Starter ($7/mo) to keep it always-on.
- **R2 free egress** means audio playback is free even if you watch many
  hours of calls. This is a big deal vs S3.
- **Supabase free tier pauses** the DB after 7 days of zero activity.
  Just hit the dashboard once a week.
- **HTTPS is required for cross-origin cookies.** Vercel + Render both
  serve HTTPS by default, so this just works.
- **Switching to Sarvam AI for Hindi** is one function: edit
  `backend/app/services.py` → `transcribe_audio()`. No other code changes.

## What's in the repo

```
.
├── .kiro/specs/call-audit/   spec docs — requirements, design, tasks
├── render.yaml               one-click Render Blueprint config
├── backend/                  FastAPI app
│   ├── app/
│   │   ├── main.py           routes + pipeline orchestration
│   │   ├── auth.py           cookie session + login
│   │   ├── storage.py        Local | S3-compatible storage
│   │   ├── services.py       Whisper + GPT-4o-mini (single swap point)
│   │   ├── models.py         SQLAlchemy: User, Lead, Call
│   │   ├── schemas.py        Pydantic request/response models
│   │   ├── config.py         env-driven settings
│   │   └── database.py       SQLAlchemy engine
│   ├── Dockerfile
│   ├── requirements.txt
│   └── .env.example
└── frontend/                 Next.js 14 dashboard
    ├── app/
    │   ├── layout.tsx              top nav + auth gate
    │   ├── page.tsx                dashboard + KPIs + calls table
    │   ├── upload/page.tsx         multipart upload form
    │   ├── login/page.tsx          owner login
    │   └── calls/[id]/page.tsx     call detail with red flags + override
    ├── components/
    │   ├── StatusBadge.tsx         green/yellow/red/gray pill
    │   └── AuthGate.tsx            client-side auth check
    └── lib/api.ts                  typed backend client (with cookie auth)
```

## Roadmap

The spec at `.kiro/specs/call-audit/tasks.md` has the full breakdown. Headline:

1. **Phase 1 — this MVP.** Upload + analyze + dashboard + auth. ✅ Deployable.
2. **Phase 2 — Android phone-watcher app.** Auto-uploads native call
   recordings from company-issued phones.
3. **Phase 3 — Exotel virtual numbers.** The real anti-theft keystone —
   customers never see callers' personal numbers, so they can't be lured
   off-platform.
4. **Phase 4 — IndiaMART webhook.** Auto-pull leads, auto-assign, alert on
   untouched leads.
5. **Phase 5 — WhatsApp logging.** Most leakage happens on WhatsApp.
6. **Phase 6 — Anomaly detection.** Per-caller flag-rate baselines, owner
   alerts on suspicious patterns.

## License

Private project.
