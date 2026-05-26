import logging
import os
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional

import aiofiles
from fastapi import (
    BackgroundTasks,
    Depends,
    FastAPI,
    File,
    Form,
    HTTPException,
    UploadFile,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from . import models, schemas, services
from .config import settings
from .database import Base, SessionLocal, engine, get_db

logging.basicConfig(level=logging.INFO)
log = logging.getLogger(__name__)

# Auto-create tables (for MVP; switch to Alembic later)
Base.metadata.create_all(bind=engine)
Path(settings.storage_dir).mkdir(parents=True, exist_ok=True)

app = FastAPI(title="New Call Audit", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin, "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

ALLOWED_EXTS = {".mp3", ".wav", ".m4a", ".opus", ".ogg", ".aac", ".webm", ".mp4"}


@app.get("/api/health")
def health():
    return {"status": "ok", "mock_mode": settings.mock_mode}


# ---------------- Calls ----------------
@app.post("/api/calls/upload", response_model=schemas.CallDetail)
async def upload_call(
    background: BackgroundTasks,
    audio: UploadFile = File(...),
    caller_id: Optional[int] = Form(None),
    lead_id: Optional[int] = Form(None),
    customer_phone: Optional[str] = Form(None),
    db: Session = Depends(get_db),
):
    ext = Path(audio.filename or "").suffix.lower()
    if ext not in ALLOWED_EXTS:
        raise HTTPException(400, f"Unsupported audio format: {ext}")

    file_id = uuid.uuid4().hex
    out_path = Path(settings.storage_dir) / f"{file_id}{ext}"
    async with aiofiles.open(out_path, "wb") as f:
        while chunk := await audio.read(1 << 20):
            await f.write(chunk)

    call = models.Call(
        audio_path=str(out_path),
        caller_id=caller_id,
        lead_id=lead_id,
        customer_phone=customer_phone,
        recorded_at=datetime.utcnow(),
        processing_status="pending",
    )
    db.add(call)
    db.commit()
    db.refresh(call)

    background.add_task(_process_call, call.id)
    return call


def _process_call(call_id: int):
    """Run in BackgroundTasks. Owns its own DB session."""
    db = SessionLocal()
    try:
        call = db.get(models.Call, call_id)
        if not call:
            return
        try:
            call.processing_status = "transcribing"
            db.commit()

            tr = services.transcribe_audio(call.audio_path)
            call.transcript = tr.get("text") or ""
            call.language_detected = tr.get("language")
            if tr.get("duration") is not None:
                call.duration_seconds = float(tr["duration"])

            call.processing_status = "analyzing"
            db.commit()

            an = services.analyze_transcript(call.transcript)
            call.summary = an.get("summary")
            call.verdict = an.get("verdict")
            call.verdict_color = an.get("verdict_color")
            call.confidence = an.get("confidence")
            call.customer_key_statements = an.get("customer_key_statements") or []
            call.caller_promises = an.get("caller_promises") or []
            call.red_flags = an.get("red_flags") or []
            call.next_action = an.get("next_action")
            if an.get("language_detected") and not call.language_detected:
                call.language_detected = an["language_detected"]

            call.processing_status = "done"
            db.commit()
        except Exception as e:
            log.exception("Pipeline failed for call %s", call_id)
            call.processing_status = "failed"
            call.error = str(e)[:1000]
            db.commit()
    finally:
        db.close()


@app.get("/api/calls", response_model=list[schemas.CallSummary])
def list_calls(
    verdict: Optional[str] = None,
    caller_id: Optional[int] = None,
    db: Session = Depends(get_db),
):
    q = db.query(models.Call).order_by(models.Call.created_at.desc())
    if verdict:
        q = q.filter(models.Call.verdict == verdict)
    if caller_id:
        q = q.filter(models.Call.caller_id == caller_id)
    return q.limit(500).all()


@app.get("/api/calls/{call_id}", response_model=schemas.CallDetail)
def get_call(call_id: int, db: Session = Depends(get_db)):
    call = db.get(models.Call, call_id)
    if not call:
        raise HTTPException(404, "Call not found")
    return call


@app.patch("/api/calls/{call_id}/verdict", response_model=schemas.CallDetail)
def override_verdict(
    call_id: int, body: schemas.VerdictOverride, db: Session = Depends(get_db)
):
    call = db.get(models.Call, call_id)
    if not call:
        raise HTTPException(404, "Call not found")
    if body.verdict not in {"CONVERTED", "LIKELY", "LOST", "UNCLEAR"}:
        raise HTTPException(400, "Bad verdict")
    call.owner_override_verdict = body.verdict
    call.verdict = body.verdict
    call.verdict_color = services.VERDICT_TO_COLOR[body.verdict]
    db.commit()
    db.refresh(call)
    return call


@app.get("/api/calls/{call_id}/audio")
def stream_audio(call_id: int, db: Session = Depends(get_db)):
    call = db.get(models.Call, call_id)
    if not call or not os.path.exists(call.audio_path):
        raise HTTPException(404, "Audio not found")
    return FileResponse(call.audio_path)


# ---------------- Leads ----------------
@app.get("/api/leads", response_model=list[schemas.LeadOut])
def list_leads(db: Session = Depends(get_db)):
    return db.query(models.Lead).order_by(models.Lead.created_at.desc()).all()


@app.post("/api/leads", response_model=schemas.LeadOut)
def create_lead(body: schemas.LeadIn, db: Session = Depends(get_db)):
    lead = models.Lead(**body.model_dump())
    db.add(lead)
    db.commit()
    db.refresh(lead)
    return lead


# ---------------- Callers ----------------
@app.get("/api/callers", response_model=list[schemas.UserOut])
def list_callers(db: Session = Depends(get_db)):
    return db.query(models.User).order_by(models.User.name).all()


@app.post("/api/callers", response_model=schemas.UserOut)
def create_caller(body: schemas.UserIn, db: Session = Depends(get_db)):
    user = models.User(**body.model_dump())
    db.add(user)
    db.commit()
    db.refresh(user)
    return user
