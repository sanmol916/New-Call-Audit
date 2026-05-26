import logging
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional

from fastapi import (
    BackgroundTasks,
    Depends,
    FastAPI,
    File,
    Form,
    HTTPException,
    Response,
    UploadFile,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from . import auth, models, schemas, services
from .config import settings
from .database import Base, SessionLocal, engine, get_db
from .storage import storage

logging.basicConfig(level=logging.INFO)
log = logging.getLogger(__name__)

# Auto-create tables (for MVP; switch to Alembic later)
Base.metadata.create_all(bind=engine)

app = FastAPI(title="New Call Audit", version="0.2.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin, "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

ALLOWED_EXTS = {".mp3", ".wav", ".m4a", ".opus", ".ogg", ".aac", ".webm", ".mp4"}


# ---------------- Health ----------------
@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "mock_mode": settings.mock_mode,
        "auth_enabled": settings.auth_enabled,
        "storage_backend": settings.storage_backend,
    }


# ---------------- Auth ----------------
class LoginIn(BaseModel):
    password: str


@app.post("/api/login")
def login(body: LoginIn, response: Response):
    if not auth.check_password(body.password):
        raise HTTPException(401, "Invalid password")
    auth.issue_session(response)
    return {"ok": True}


@app.post("/api/logout")
def logout(response: Response):
    auth.clear_session(response)
    return {"ok": True}


@app.get("/api/me")
def me(_: dict = Depends(auth.require_auth)):
    return {"authed": True}


# ---------------- Calls ----------------
@app.post("/api/calls/upload", response_model=schemas.CallDetail)
async def upload_call(
    background: BackgroundTasks,
    audio: UploadFile = File(...),
    caller_id: Optional[int] = Form(None),
    lead_id: Optional[int] = Form(None),
    customer_phone: Optional[str] = Form(None),
    db: Session = Depends(get_db),
    _: dict = Depends(auth.require_auth),
):
    ext = Path(audio.filename or "").suffix.lower()
    if ext not in ALLOWED_EXTS:
        raise HTTPException(400, f"Unsupported audio format: {ext}")

    file_id = uuid.uuid4().hex
    key = f"{file_id}{ext}"

    # Stream upload into storage. UploadFile.file is a SpooledTemporaryFile.
    audio.file.seek(0)
    storage.save(key, audio.file)

    call = models.Call(
        audio_key=key,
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

            with storage.open(call.audio_key) as f:
                tr = services.transcribe_audio(f, filename=call.audio_key)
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
    _: dict = Depends(auth.require_auth),
):
    q = db.query(models.Call).order_by(models.Call.created_at.desc())
    if verdict:
        q = q.filter(models.Call.verdict == verdict)
    if caller_id:
        q = q.filter(models.Call.caller_id == caller_id)
    return q.limit(500).all()


@app.get("/api/calls/{call_id}", response_model=schemas.CallDetail)
def get_call(
    call_id: int,
    db: Session = Depends(get_db),
    _: dict = Depends(auth.require_auth),
):
    call = db.get(models.Call, call_id)
    if not call:
        raise HTTPException(404, "Call not found")
    return call


@app.patch("/api/calls/{call_id}/verdict", response_model=schemas.CallDetail)
def override_verdict(
    call_id: int,
    body: schemas.VerdictOverride,
    db: Session = Depends(get_db),
    _: dict = Depends(auth.require_auth),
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
def stream_audio(
    call_id: int,
    db: Session = Depends(get_db),
    _: dict = Depends(auth.require_auth),
):
    call = db.get(models.Call, call_id)
    if not call or not storage.exists(call.audio_key):
        raise HTTPException(404, "Audio not found")
    f = storage.open(call.audio_key)
    return StreamingResponse(f, media_type="audio/mpeg")


# ---------------- Leads ----------------
@app.get("/api/leads", response_model=list[schemas.LeadOut])
def list_leads(
    db: Session = Depends(get_db),
    _: dict = Depends(auth.require_auth),
):
    return db.query(models.Lead).order_by(models.Lead.created_at.desc()).all()


@app.post("/api/leads", response_model=schemas.LeadOut)
def create_lead(
    body: schemas.LeadIn,
    db: Session = Depends(get_db),
    _: dict = Depends(auth.require_auth),
):
    lead = models.Lead(**body.model_dump())
    db.add(lead)
    db.commit()
    db.refresh(lead)
    return lead


# ---------------- Callers ----------------
@app.get("/api/callers", response_model=list[schemas.UserOut])
def list_callers(
    db: Session = Depends(get_db),
    _: dict = Depends(auth.require_auth),
):
    return db.query(models.User).order_by(models.User.name).all()


@app.post("/api/callers", response_model=schemas.UserOut)
def create_caller(
    body: schemas.UserIn,
    db: Session = Depends(get_db),
    _: dict = Depends(auth.require_auth),
):
    user = models.User(**body.model_dump())
    db.add(user)
    db.commit()
    db.refresh(user)
    return user
