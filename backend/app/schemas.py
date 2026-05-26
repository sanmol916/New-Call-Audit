from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


# ---------- User ----------
class UserIn(BaseModel):
    name: str
    phone: Optional[str] = None
    role: str = "caller"


class UserOut(UserIn):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime


# ---------- Lead ----------
class LeadIn(BaseModel):
    customer_name: Optional[str] = None
    customer_phone: Optional[str] = None
    product_inquiry: Optional[str] = None
    source: str = "manual"
    assigned_caller_id: Optional[int] = None


class LeadOut(LeadIn):
    model_config = ConfigDict(from_attributes=True)
    id: int
    status: str
    created_at: datetime
    updated_at: datetime


# ---------- Call ----------
class CallSummary(BaseModel):
    """Light row for the dashboard list."""

    model_config = ConfigDict(from_attributes=True)
    id: int
    customer_phone: Optional[str]
    caller_id: Optional[int]
    lead_id: Optional[int]
    summary: Optional[str]
    verdict: Optional[str]
    verdict_color: Optional[str]
    confidence: Optional[float]
    duration_seconds: Optional[float]
    processing_status: str
    created_at: datetime


class CallDetail(CallSummary):
    transcript: Optional[str]
    customer_key_statements: Optional[list]
    caller_promises: Optional[list]
    red_flags: Optional[list]
    next_action: Optional[str]
    language_detected: Optional[str]
    owner_override_verdict: Optional[str]
    error: Optional[str]


class VerdictOverride(BaseModel):
    verdict: str  # CONVERTED|LIKELY|LOST|UNCLEAR
