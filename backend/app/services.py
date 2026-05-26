"""Transcription + analysis services.

Both functions are pluggable: today they call OpenAI, but the rest of the
codebase only sees `transcribe_audio()` and `analyze_transcript()`. Swap in
Sarvam AI for Hindi later by editing only this file.

If OPENAI_API_KEY is empty, both functions return canned data so the UI
remains demoable without keys.
"""

from __future__ import annotations

import json
import logging
from typing import Any, BinaryIO

from .config import settings

log = logging.getLogger(__name__)

VERDICT_TO_COLOR = {
    "CONVERTED": "green",
    "LIKELY": "yellow",
    "LOST": "red",
    "UNCLEAR": "gray",
}


def _openai_client():
    from openai import OpenAI

    return OpenAI(api_key=settings.openai_api_key)


# ---------- Transcription ----------
def transcribe_audio(audio_file: BinaryIO, filename: str = "audio.wav") -> dict[str, Any]:
    """Return {'text': str, 'language': str, 'duration': float|None}.

    Accepts a file-like object so it works for both local files and remote
    objects streamed from S3-compatible storage.
    """
    if settings.mock_mode:
        return {
            "text": (
                "Caller: Hello sir, this is Rajesh from ABC Industries. You "
                "had inquired about industrial pumps on IndiaMART?\n"
                "Customer: Haan haan, mujhe 10 HP pump chahiye, urgent.\n"
                "Caller: Sir actually hum yeh model nahi banate, aap kahin "
                "aur try kar lijiye.\n"
                "Customer: Theek hai."
            ),
            "language": "Hinglish",
            "duration": 38.4,
        }

    client = _openai_client()
    # OpenAI SDK accepts (filename, fileobj) tuples
    resp = client.audio.transcriptions.create(
        model=settings.openai_transcribe_model,
        file=(filename, audio_file),
        response_format="verbose_json",
    )
    return {
        "text": getattr(resp, "text", "") or "",
        "language": getattr(resp, "language", None),
        "duration": getattr(resp, "duration", None),
    }


# ---------- Analysis ----------
ANALYZER_SYSTEM = """You are a sales-call auditor for a business that receives leads from IndiaMART.
The business owner suspects some callers steal leads — they tell the customer the
company can't help, then take the order outside and pocket the revenue.

Your job: read the transcript and produce a strict JSON audit object.

Watch carefully for these red-flag patterns from the caller:
- Falsely claims the company doesn't make the product, has no stock, or has
  shut down, when the inquiry matches the company's product line.
- Quotes an unreasonably high price to discourage the customer.
- Asks the customer to call them on a personal number or WhatsApp.
- Hangs up unusually fast on a clearly interested customer.
- Tone is dismissive of a hot inquiry.

The verdict is your call:
- CONVERTED: customer placed/committed to an order.
- LIKELY: customer asked for a quote, said they'll think, requested samples,
  shared requirements in detail.
- LOST: customer is genuinely not interested.
- UNCLEAR: not enough signal.

Return JSON only, no prose. Schema:
{
  "summary": "2-3 sentences",
  "verdict": "CONVERTED|LIKELY|LOST|UNCLEAR",
  "confidence": 0.0-1.0,
  "customer_key_statements": ["..."],
  "caller_promises": ["..."],
  "red_flags": ["..."],
  "next_action": "what the caller should do next, or 'none'",
  "language_detected": "e.g. Hindi, English, Hinglish"
}
"""


def analyze_transcript(transcript: str, business_context: str | None = None) -> dict[str, Any]:
    if settings.mock_mode:
        return {
            "summary": (
                "Customer urgently wanted a 10 HP industrial pump. Caller "
                "claimed the company doesn't make it and ended the call — "
                "but pumps match this company's product line, so this is "
                "a likely lead-theft pattern."
            ),
            "verdict": "LOST",
            "verdict_color": "red",
            "confidence": 0.78,
            "customer_key_statements": [
                "Needs a 10 HP industrial pump",
                "Order is urgent",
            ],
            "caller_promises": [],
            "red_flags": [
                "Caller falsely told the customer the company doesn't make pumps despite this being a core product",
                "Call was ended quickly on a hot, urgent inquiry",
            ],
            "next_action": "Owner should re-contact this customer directly and review caller Rajesh's recent calls",
            "language_detected": "Hinglish",
            "_mock": True,
        }

    ctx = business_context or settings.business_context
    user_msg = (
        f"Business sells: {ctx}\n\n"
        f"--- TRANSCRIPT ---\n{transcript}\n--- END TRANSCRIPT ---"
    )

    client = _openai_client()
    resp = client.chat.completions.create(
        model=settings.openai_analyze_model,
        messages=[
            {"role": "system", "content": ANALYZER_SYSTEM},
            {"role": "user", "content": user_msg},
        ],
        response_format={"type": "json_object"},
        temperature=0.2,
    )
    raw = resp.choices[0].message.content or "{}"
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        log.exception("LLM returned non-JSON: %s", raw[:200])
        data = {"summary": "Analysis failed to parse.", "verdict": "UNCLEAR"}

    verdict = data.get("verdict", "UNCLEAR")
    data["verdict_color"] = VERDICT_TO_COLOR.get(verdict, "gray")
    return data
