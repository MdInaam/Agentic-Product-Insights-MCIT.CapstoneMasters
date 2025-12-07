# pyright: reportAttributeAccessIssue=false
import uuid
import json
from datetime import datetime
from typing import List, Literal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.db import get_db
from app.models.chat import ChatSession, ChatMessage as DBChatMessage
from app.schemas.chat import (
    ChatRequest, 
    ChatResponse, 
    ChatSessionRead, 
    CreateSessionRequest
)
from app.llm.client import generate_chat_completion, ChatMessage as LLMMessage

router = APIRouter(prefix="/chat", tags=["chat"])

SYSTEM_PROMPT = (
    "You are Product Sentiment Cloud, an intelligent assistant. "
    "You help users analyze product reviews from Reddit. "
    "Be concise, helpful, and professional."
)

# ---------------------------------------------------------
# Session Management (Sidebar & History)
# ---------------------------------------------------------

@router.post("/sessions", response_model=ChatSessionRead)
def create_session(request: CreateSessionRequest, db: Session = Depends(get_db)):
    """Create a new empty chat session."""
    session_id = str(uuid.uuid4())
    new_session = ChatSession(
        id=session_id,
        title=request.title,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow()
    )
    db.add(new_session)
    db.commit()
    db.refresh(new_session)
    return new_session

@router.get("/sessions", response_model=List[ChatSessionRead])
def list_sessions(limit: int = 20, db: Session = Depends(get_db)):
    """List recent chat sessions for the sidebar."""
    sessions = (
        db.query(ChatSession)
        .order_by(desc(ChatSession.updated_at))
        .limit(limit)
        .all()
    )
    return sessions

@router.get("/sessions/{session_id}", response_model=ChatSessionRead)
def get_session_history(session_id: str, db: Session = Depends(get_db)):
    """Get full message history for a specific session."""
    session = db.query(ChatSession).filter(ChatSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return session

# ---------------------------------------------------------
# The Main Chat Loop
# ---------------------------------------------------------

@router.post("/", response_model=ChatResponse)
def chat_message(request: ChatRequest, db: Session = Depends(get_db)):
    """
    1. Save User Message
    2. Retrieve History
    3. Call LLM
    4. Save Assistant Message
    """
    
    # 1. Validate Session
    session = db.query(ChatSession).filter(ChatSession.id == request.session_id).first()
    if not session:
        # Optional: Auto-create session if it doesn't exist?
        # For now, let's be strict. Frontend must create session first.
        raise HTTPException(status_code=404, detail="Session ID not found")

    # 2. Save User Message to DB
    user_msg_id = str(uuid.uuid4())
    user_msg = DBChatMessage(
        id=user_msg_id,
        session_id=str(session.id), # Explicit str() fix
        role="user",
        content=request.message
    )
    db.add(user_msg)
    
    # Update session timestamp
    session.updated_at = datetime.utcnow()
    db.commit()

    # 3. Build Context for LLM
    # Fetch last N messages to fit in context window
    history_records = (
        db.query(DBChatMessage)
        .filter(DBChatMessage.session_id == session.id)
        .order_by(DBChatMessage.created_at.asc())
        .all()
    )

    # Convert DB models to LLM format
    messages_for_llm: List[LLMMessage] = [{"role": "system", "content": SYSTEM_PROMPT}]
    
    for msg in history_records:
        # Pylance fix: Explicitly cast to string so it knows it's not a Column object
        r = str(msg.role)
        c = str(msg.content)
        
        # Safety check for valid roles
        role_literal: Literal["user", "assistant"] = "user" if r == "user" else "assistant"
        messages_for_llm.append({"role": role_literal, "content": c})

    # 4. Generate Reply
    # Increase tokens slightly for better chat responses
    reply_text = generate_chat_completion(messages_for_llm, max_tokens=1024, temperature=0.7)

    # 5. Save Assistant Message to DB
    asst_msg_id = str(uuid.uuid4())
    asst_msg = DBChatMessage(
        id=asst_msg_id,
        session_id=str(session.id), # Explicit str() fix
        role="assistant",
        content=reply_text
    )
    db.add(asst_msg)
    db.commit()

    return ChatResponse(
        reply=reply_text,
        session_id=str(session.id),
        message_id=asst_msg_id
    )