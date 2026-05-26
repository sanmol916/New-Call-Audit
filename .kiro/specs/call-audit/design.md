# Call Audit — Design

## High-level

```
┌──────────┐  upload   ┌────────────────────────────┐
│  Owner   │ ───────►  │  Backend (FastAPI)         │
│ Dashboard│           │  1. Save audio to storage  │
│ (Next.js)│  list/    │  2. Transcribe (Whisper)   │
│          │ ◄─────── │  3. Analyze (GPT-4o-mini)  │
└──────────┘  detail   │  4. Persist to DB          │
                       └─────────────┬──────────────┘
                                     │
                                ┌────▼────┐
                                │ SQLite  │   (Postgres-ready via SQLAlchemy)
                                └─────────┘
```

## Tech choices

| Layer        | Choice               | Why |
|--------------|----------------------|-----|
| Backend      | FastAPI (Python)     | Best LLM/ML ecosystem; async-first |
| DB           | SQLite for MVP, Postgres-ready | Zero setup; SQLAlchemy lets us swap |
| ORM          | SQLAlchemy 2.x       | Standard, async-capable |
| Transcription | OpenAI Whisper API  | Cheap, decent Hindi; pluggable for Sarvam |
| LLM analysis | OpenAI gpt-4o-mini   | Cheap, fast, strong JSON output |
| Audio storage | Local FS for MVP    | S3-compatible swap later |
| Frontend     | Next.js 14 + Tailwind | Fast to build, SSR, single deploy |
| Background work | FastAPI BackgroundTasks | No Redis needed for MVP |

## Data model

```
User (caller / owner / admin)
  id, name, phone, role

Lead
  id, customer_name, customer_phone, product_inquiry,
  source (indiamart | manual), assigned_caller_id (FK User),
  status (new | contacted | converted | lost | followup),
  created_at, updated_at

Call
  id, lead_id (FK, nullable), caller_id (FK, nullable),
  audio_path, duration_seconds, recorded_at,
  language_detected,
  transcript (text),
  summary (text),
  customer_key_statements (json),
  caller_promises (json),
  red_flags (json),
  verdict (CONVERTED | LIKELY | LOST | UNCLEAR),
  verdict_color (green | yellow | red | gray),
  confidence (float),
  next_action (text),
  owner_override_verdict (nullable),
  processing_status (pending | transcribing | analyzing | done | failed),
  error (text, nullable),
  created_at, updated_at
```

## API surface (MVP)

| Method | Path                       | Purpose |
|--------|----------------------------|---------|
| POST   | `/api/calls/upload`        | multipart audio + optional metadata; kicks off pipeline |
| GET    | `/api/calls`               | list calls; filterable by caller/verdict/date |
| GET    | `/api/calls/{id}`          | full detail incl. transcript |
| PATCH  | `/api/calls/{id}/verdict`  | owner override |
| GET    | `/api/calls/{id}/audio`    | stream the original audio |
| GET    | `/api/leads`               | list leads |
| POST   | `/api/leads`               | create a lead manually |
| GET    | `/api/callers`             | list callers + scorecards |
| POST   | `/api/callers`             | add a caller |

## Pipeline (per uploaded call)

1. **Receive** — multipart upload, validate format, save to `./storage/audio/{uuid}.{ext}`.
2. **Persist call row** — `processing_status = pending`.
3. **Background task** kicks off:
   - `processing_status = transcribing` → call Whisper → save `transcript`.
   - `processing_status = analyzing` → call GPT-4o-mini with structured prompt
     → parse JSON → save all fields.
   - `processing_status = done`.
4. Frontend polls `/api/calls/{id}` until `done`.

## Analyzer prompt (sketch)

The LLM is told:
- It is auditing an IndiaMART sales call.
- Some callers are suspected of stealing leads.
- Output strict JSON with: `summary`, `verdict`, `verdict_color`, `confidence`,
  `customer_key_statements[]`, `caller_promises[]`, `red_flags[]`,
  `next_action`, `language_detected`.
- Red-flag examples are given verbatim (the patterns from requirements.md).
- An optional `business_context` can be passed (what the company sells) so
  the LLM can spot "we don't make this product" lies.

## Mock mode

If `OPENAI_API_KEY` is unset, the services return canned data so the dashboard
is demonstrable without keys. The UI shows a banner: "Mock mode — set
OPENAI_API_KEY to enable real analysis."

## Security / compliance notes

- Audio files are private — `/api/calls/{id}/audio` requires auth (Phase 2).
- Compliance disclaimer for recording is the responsibility of the recording
  source (the company-issued phone in this MVP, the dialer/telephony layer
  in later phases).
- DPDP: customers' personal phone numbers are PII; storage encryption-at-rest
  is added in Phase 2.

## Phase roadmap

1. **Phase 1 (this MVP):** Upload + analyze + dashboard.
2. **Phase 2:** Tiny Android app on company-issued phones — watches the
   native recordings folder, auto-uploads new files tagged with the caller's
   identity. Adds auth + S3.
3. **Phase 3:** Exotel integration for inbound (virtual numbers, sticky agent).
4. **Phase 4:** IndiaMART lead webhook + auto assignment.
5. **Phase 5:** WhatsApp Business API logging.
6. **Phase 6:** Anomaly detection — owner gets alerts on suspicious patterns.
