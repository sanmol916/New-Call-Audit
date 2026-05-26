# Backend — Call Audit API

FastAPI service. Upload audio → transcribe → analyze → store.

## Run locally

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env       # optional: paste OPENAI_API_KEY for real analysis
uvicorn app.main:app --reload --port 8000
```

Open http://localhost:8000/docs for the auto-generated API explorer.

## Mock mode

If `OPENAI_API_KEY` is empty, the pipeline returns canned analysis so you can
demo the dashboard without spending on API calls. The frontend shows a banner
when this is active.

## Switching transcription backends

`app/services.py` is the single point where Whisper is called. To switch to
[Sarvam AI](https://www.sarvam.ai/) for better Hindi accuracy, replace the
body of `transcribe_audio()` — nothing else changes.
