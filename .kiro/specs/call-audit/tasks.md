# Call Audit — Implementation Tasks

## Phase 1 — MVP (this scaffold)

- [x] Spec docs (requirements, design, tasks)
- [x] Backend skeleton: FastAPI app, SQLAlchemy models, Pydantic schemas
- [x] Services: Whisper transcription wrapper + GPT-4o-mini analyzer
- [x] Endpoints: upload, list, detail, verdict-override, audio stream,
      leads CRUD, callers CRUD
- [x] Mock-mode fallback when no OpenAI key
- [x] Frontend skeleton: Next.js + Tailwind
- [x] Pages: dashboard, upload, call detail
- [x] StatusBadge component (🟢🟡🔴⚪)
- [x] Root README with run steps

## Phase 1 — to finish before showing to real users

- [ ] Owner login (single password env var is fine for MVP)
- [ ] Per-caller scorecard page (`/callers/[id]`)
- [ ] Leads list + create-lead form
- [ ] Filter calls by verdict / caller / date range
- [ ] Search transcripts (full-text via SQLite FTS5)
- [ ] Tie an uploaded recording to an existing lead at upload time
- [ ] Replace synchronous BackgroundTasks with a real queue once
      concurrent uploads exceed ~3
- [ ] Add Sarvam AI as a transcription backend behind the same interface
      for better Hindi accuracy
- [ ] Pass `business_context` (what the company sells) into the analyzer
      prompt so red-flag detection knows what counts as a lie

## Phase 2 — phone-watcher app

- [ ] Tiny Android (Kotlin) app that runs on company-issued phones
- [ ] Watches the OEM call-recordings folder (Xiaomi/Realme/Vivo/etc.)
- [ ] Auto-uploads new recordings tagged with caller identity + the
      counterparty phone number
- [ ] Battery-friendly (WorkManager + foreground service)
- [ ] Provisioning QR code in the dashboard to onboard a phone in 30s

## Phase 3 — Exotel for inbound

- [ ] Provision virtual number(s)
- [ ] Configure sticky-agent routing per lead
- [ ] Webhook receiver for call-end events
- [ ] Auto-fetch recording URL → download → push through same pipeline

## Phase 4 — IndiaMART ingestion

- [ ] IndiaMART CRM API poll or webhook
- [ ] Lead → caller assignment rules (round-robin, by product, by
      working hours)
- [ ] "Untouched lead" alarm if a lead is unassigned/uncalled past SLA

## Phase 5 — WhatsApp logging

- [ ] WhatsApp Business API integration
- [ ] Tie chats to leads via the virtual number
- [ ] Run the same analyzer over chat threads

## Phase 6 — Anomaly detection

- [ ] Per-caller red-flag rate vs. team baseline
- [ ] Conversion-rate outliers (suspiciously low on hot leads)
- [ ] Owner alert email/push when a caller crosses thresholds
