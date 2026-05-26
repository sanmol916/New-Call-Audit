from datetime import datetime
from typing import Optional

from sqlalchemy import JSON, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


class User(Base):
    """A caller, owner, or admin."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    phone: Mapped[Optional[str]] = mapped_column(String(20))
    role: Mapped[str] = mapped_column(String(20), default="caller")  # caller|owner|admin
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class Lead(Base):
    __tablename__ = "leads"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    customer_name: Mapped[Optional[str]] = mapped_column(String(120))
    customer_phone: Mapped[Optional[str]] = mapped_column(String(20))
    product_inquiry: Mapped[Optional[str]] = mapped_column(Text)
    source: Mapped[str] = mapped_column(String(20), default="manual")  # indiamart|manual
    assigned_caller_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"))
    status: Mapped[str] = mapped_column(String(20), default="new")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )


class Call(Base):
    __tablename__ = "calls"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    lead_id: Mapped[Optional[int]] = mapped_column(ForeignKey("leads.id"))
    caller_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"))
    customer_phone: Mapped[Optional[str]] = mapped_column(String(20))

    audio_key: Mapped[str] = mapped_column(String(400))  # storage key (path or S3 key)
    duration_seconds: Mapped[Optional[float]] = mapped_column(Float)
    recorded_at: Mapped[Optional[datetime]] = mapped_column(DateTime)

    language_detected: Mapped[Optional[str]] = mapped_column(String(40))
    transcript: Mapped[Optional[str]] = mapped_column(Text)
    summary: Mapped[Optional[str]] = mapped_column(Text)

    customer_key_statements: Mapped[Optional[list]] = mapped_column(JSON)
    caller_promises: Mapped[Optional[list]] = mapped_column(JSON)
    red_flags: Mapped[Optional[list]] = mapped_column(JSON)
    next_action: Mapped[Optional[str]] = mapped_column(Text)

    verdict: Mapped[Optional[str]] = mapped_column(String(20))  # CONVERTED|LIKELY|LOST|UNCLEAR
    verdict_color: Mapped[Optional[str]] = mapped_column(String(10))  # green|yellow|red|gray
    confidence: Mapped[Optional[float]] = mapped_column(Float)
    owner_override_verdict: Mapped[Optional[str]] = mapped_column(String(20))

    processing_status: Mapped[str] = mapped_column(String(20), default="pending")
    error: Mapped[Optional[str]] = mapped_column(Text)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    caller = relationship("User", foreign_keys=[caller_id])
    lead = relationship("Lead", foreign_keys=[lead_id])
