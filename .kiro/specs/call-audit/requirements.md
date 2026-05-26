# Call Audit — Requirements

## Problem

A business receives leads from IndiaMART and has ~10 callers who phone each lead.
Some callers steal leads: they take the customer's order outside the company and
keep the revenue. The owner has no way to verify what was actually said on each
call.

## Goal

Audit every call so no lead can be silently stolen. Every customer interaction
must be recorded, transcribed, summarized by AI, and surfaced to the owner with
a clear status indicator.

## MVP scope (this phase)

Upload-and-analyze pipeline + owner dashboard. Phone auto-capture and
telephony come in later phases.

### User stories

1. **As an owner**, I can upload a call recording (mp3/wav/m4a/opus) so the
   system can analyze it on my behalf.
2. **As an owner**, I can attach a recording to a known caller and customer so
   it shows up against that lead.
3. **As an owner**, I see a list of all analyzed calls with a 🟢 / 🟡 / 🔴
   status at a glance.
4. **As an owner**, I can open a call and read:
   - A 2-3 sentence summary
   - The full transcript
   - Key things the customer said (price, quantity, timeline, objections)
   - Promises the caller made (delivery date, discount, callback)
   - Red flags the AI detected (e.g. caller falsely says product unavailable)
   - The AI's verdict and confidence
5. **As an owner**, I can override the AI's verdict if I disagree.
6. **As an owner**, I can see per-caller scorecards: total calls, conversion
   %, % flagged, avg call duration.

### Status legend

| Color | Meaning | When AI assigns it |
|-------|---------|--------------------|
| 🟢 Green | Converted | Customer placed an order or committed to one |
| 🟡 Yellow | Likely | Customer showed interest, asked for quote, said "I'll think" |
| 🔴 Red | Lost | Customer clearly not interested |
| ⚪ Gray | Unclear | Not enough signal in the call to decide |

## Non-functional

- **Languages:** Hindi, English, Hinglish (Hindi-English mix). Architecture
  must allow swapping the transcription engine to Sarvam AI (better for Indian
  languages) without code changes elsewhere.
- **Audio formats:** mp3, wav, m4a, opus, ogg. Up to 100 MB per file.
- **Compliance:** Indian DPDP Act + TRAI. The phone-watcher app (phase 2)
  must play a "this call is being recorded" disclaimer at call start.
- **Cost:** Should run on a single small VM + SQLite for MVP. Postgres-ready
  for scale.

## Out of scope (future phases)

- Phase 2: Android phone-watcher app — auto-uploads native call recordings.
- Phase 3: Cloud telephony integration (Exotel) for inbound calls + virtual
  numbers (the real anti-theft keystone).
- Phase 4: IndiaMART webhook ingestion + auto lead-to-caller assignment.
- Phase 5: WhatsApp Business API logging (a lot of leakage happens on WhatsApp).
- Phase 6: Anomaly / defaulter detection rules — auto-flag callers whose
  flagged-call rate is unusually high.

## Defaulter-detection signals (the AI watches for these)

- Caller falsely says: "we don't make this product", "company has shut down",
  "no stock", "price is too high, don't bother".
- Caller asks customer to call them on a personal number or WhatsApp.
- Caller is dismissive of a clearly interested customer.
- Caller hangs up unusually fast on a hot inquiry.
- Caller's tone contradicts the customer's clear interest.

These show up as `red_flags` on the call detail page and are also surfaced
on the caller's scorecard.
