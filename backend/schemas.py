from pydantic import BaseModel, Field
from datetime import datetime, date
from typing import List, Optional


# ─── HCP ──────────────────────────────────────────────────────────────────────

class HCPBase(BaseModel):
    name: str
    specialty: str
    clinic_name: str
    email: str          # plain str avoids requiring email-validator at import time
    phone: Optional[str] = None

class HCPCreate(HCPBase):
    pass

class HCPOut(HCPBase):
    id: int
    created_at: datetime

    model_config = {"from_attributes": True}


# ─── Product ──────────────────────────────────────────────────────────────────

class ProductBase(BaseModel):
    name: str
    therapeutic_area: str
    description: str
    prescribing_info: str

class ProductOut(ProductBase):
    id: int

    model_config = {"from_attributes": True}


# ─── FollowUp ─────────────────────────────────────────────────────────────────

class FollowUpBase(BaseModel):
    task_description: str
    due_date: date
    status: str = "pending"

class FollowUpCreate(FollowUpBase):
    hcp_id: int
    interaction_id: Optional[int] = None

class FollowUpOut(FollowUpBase):
    id: int
    hcp_id: int
    interaction_id: Optional[int] = None
    created_at: datetime

    model_config = {"from_attributes": True}


# ─── Interaction ──────────────────────────────────────────────────────────────

class InteractionBase(BaseModel):
    hcp_id: int
    interaction_date: datetime = Field(default_factory=datetime.utcnow)
    interaction_type: str        # "In-person" | "Video Call" | "Phone Call" | "Email"
    summary: str
    products_discussed: Optional[str] = None   # comma-separated product names
    follow_up_required: bool = False
    follow_up_date: Optional[date] = None
    follow_up_notes: Optional[str] = None
    status: str = "logged"       # "draft" | "logged"

class InteractionCreate(InteractionBase):
    pass

class InteractionOut(InteractionBase):
    id: int
    created_at: datetime
    follow_ups: List[FollowUpOut] = []

    model_config = {"from_attributes": True}


# ─── Chat / Agent ─────────────────────────────────────────────────────────────

class ChatMessage(BaseModel):
    sender: str          # "user" | "agent"
    text: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)

class ChatRequest(BaseModel):
    message: str
    hcp_id: Optional[int] = None
    history: List[ChatMessage] = []

class ChatResponse(BaseModel):
    reply: str
    extracted_data: Optional[dict] = None
    tool_called: Optional[str] = None
    updated_form: Optional[bool] = False
