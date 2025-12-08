from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel

# --- DTOs for reading data (Output) ---

class ChatMessageRead(BaseModel):
    id: str
    role: str
    content: str
    created_at: datetime
    meta_json: Optional[str] = None
    product_summary: Optional[Dict[str, Any]] = None

    class Config:
        from_attributes = True

class ChatSessionRead(BaseModel):
    id: str
    title: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    messages: List[ChatMessageRead] = []

    class Config:
        from_attributes = True

# --- DTOs for writing data (Input) ---

class CreateSessionRequest(BaseModel):
    title: Optional[str] = "New Chat"

class ChatRequest(BaseModel):
    session_id: str
    message: str

class ChatResponse(BaseModel):
    reply: str
    session_id: str
    message_id: str
    # NEW: optional product summary payload for charts
    product_summary: Optional[Dict[str, Any]] = None