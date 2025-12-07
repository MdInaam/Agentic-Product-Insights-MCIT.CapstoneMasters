# Backend/app/routers/chat.py

import uuid
import json
from datetime import datetime
from typing import List, Literal, Optional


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

# --- PHASE 3 IMPORTS ---
from app.agent.schema import get_db_schema_string
from app.agent.tools import (
    run_read_only_sql, 
    lookup_product, 
    create_product, 
    check_scrape_status, 
    trigger_scrape,
    check_analysis_status,
    trigger_analysis
)

router = APIRouter(prefix="/chat", tags=["chat"])

# ---------------------------------------------------------
# Dynamic System Prompt Builder
# ---------------------------------------------------------

def build_system_prompt() -> str:
    schema_text = get_db_schema_string()
    
    return f"""You are the Product Sentiment Cloud Agent.
You are an autonomous data analyst with direct access to a SQL database.

DATABASE SCHEMA:
{schema_text}

YOUR TOOLS:
1. run_read_only_sql(query): Execute a SELECT query.
2. lookup_product(name): Check if a product exists.
3. check_scrape_status(product_id): See if posts have been fetched.
4. trigger_scrape(product_id): Fetch posts from Reddit.
5. check_analysis_status(product_id): Check how many comments need analysis.
6. trigger_analysis(product_id): Run analysis. If done, returns stats summary.
7. create_product(name): Register a new product.

INSTRUCTIONS:
- If the user asks for data (e.g. "how many posts?"), WRITE A SQL QUERY using run_read_only_sql.
- If the user mentions a product, FIRST check if it exists using lookup_product.
- If the user wants to add/scrape a product, use the workflow tools.
- To call a tool, output ONLY a JSON object in this format:
  {{ "tool": "tool_name", "args": {{ "arg_name": "value" }} }}
- If no tool is needed, just reply to the user normally.
- Do not output markdown code blocks for the JSON. Just the raw JSON string.
"""

# ---------------------------------------------------------
# Session Management
# ---------------------------------------------------------

@router.post("/sessions", response_model=ChatSessionRead)
def create_session(request: CreateSessionRequest, db: Session = Depends(get_db)):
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
    sessions = (
        db.query(ChatSession)
        .order_by(desc(ChatSession.updated_at))
        .limit(limit)
        .all()
    )
    return sessions

@router.get("/sessions/{session_id}", response_model=ChatSessionRead)
def get_session_history(session_id: str, db: Session = Depends(get_db)):
    session = db.query(ChatSession).filter(ChatSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return session

# ---------------------------------------------------------
# Helper: Tool Execution
# ---------------------------------------------------------

def execute_tool_call(tool_name: str, args: dict, db: Session) -> str:
    print(f"   >>> AGENT CALLING TOOL: {tool_name} with {args}")
    
    try:
        if tool_name == "run_read_only_sql":
            return run_read_only_sql(db, args.get("query", ""))
        elif tool_name == "lookup_product":
            return lookup_product(db, args.get("name", ""))
        elif tool_name == "create_product":
            return create_product(db, args.get("name", ""), args.get("category", "General"))
        elif tool_name == "check_scrape_status":
            return check_scrape_status(db, int(args.get("product_id", 0)))
        elif tool_name == "trigger_scrape":
            return trigger_scrape(db, int(args.get("product_id", 0)))
        elif tool_name == "check_analysis_status":
            return check_analysis_status(db, int(args.get("product_id", 0)))
        elif tool_name == "trigger_analysis":
            return trigger_analysis(db, int(args.get("product_id", 0)))
        else:
            return json.dumps({"error": f"Unknown tool: {tool_name}"})
    except Exception as e:
        return json.dumps({"error": f"Tool execution error: {str(e)}"})

# ---------------------------------------------------------
# The Agent Loop
# ---------------------------------------------------------

@router.post("/", response_model=ChatResponse)
def chat_message(request: ChatRequest, db: Session = Depends(get_db)):
    # 1. Validate Session
    session = db.query(ChatSession).filter(ChatSession.id == request.session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session ID not found")

    # 2. Save User Message
    user_msg_id = str(uuid.uuid4())
    user_msg = DBChatMessage(
        id=user_msg_id,
        session_id=str(session.id),
        role="user",
        content=request.message
    )
    db.add(user_msg)
    session.updated_at = datetime.utcnow() # type: ignore
    db.commit()

    # 3. Initialize Context
    history_records = (
        db.query(DBChatMessage)
        .filter(DBChatMessage.session_id == session.id)
        .order_by(DBChatMessage.created_at.asc())
        .all()
    )
    
    current_context: List[LLMMessage] = [{"role": "system", "content": build_system_prompt()}]
    
    for msg in history_records:
        role_literal: Literal["user", "assistant"] = "user" if str(msg.role) == "user" else "assistant"
        current_context.append({"role": role_literal, "content": str(msg.content)})

    final_reply_text = ""
    MAX_TURNS = 10  # <--- INCREASED from 5 to 10 to handle long chains
    
    print(f"--- STARTING AGENT LOOP (User: {request.message}) ---")

    for turn in range(MAX_TURNS):
        # A. Generate LLM Response
        print(f"   [Turn {turn+1}] Thinking...")
        response_text = generate_chat_completion(current_context, max_tokens=1024, temperature=0.1)
        
        # B. Check for Tool Call
        cleaned_response = response_text.strip()
        is_tool_call = False
        tool_data = {}

        if cleaned_response.startswith("{") and '"tool":' in cleaned_response:
            try:
                tool_data = json.loads(cleaned_response)
                is_tool_call = True
            except json.JSONDecodeError:
                pass
        
        if is_tool_call:
            tool_name = tool_data.get("tool")
            tool_args = tool_data.get("args", {})
            
            # C. Execute Tool
            tool_result_json = execute_tool_call(tool_name, tool_args, db) # type: ignore
            
            # D. Update Context
            current_context.append({"role": "assistant", "content": cleaned_response})
            observation = f"Tool '{tool_name}' returned: {tool_result_json}"
            current_context.append({"role": "user", "content": observation})
            
            print(f"   ---> Tool Result: {tool_result_json[:100]}...")
            continue
        
        else:
            # E. Final Answer found
            final_reply_text = response_text
            break

    # 4. SAFETY CATCH: If loop finishes but final_reply_text is still empty
    # (This happens if the Agent ends on a Tool Call at max_turns)
    if not final_reply_text:
        print("   [Loop Finished] Generating final summary...")
        final_reply_text = generate_chat_completion(current_context, max_tokens=1024, temperature=0.7)

    # 5. Save Assistant Reply
    asst_msg_id = str(uuid.uuid4())
    asst_msg = DBChatMessage(
        id=asst_msg_id,
        session_id=str(session.id),
        role="assistant",
        content=final_reply_text
    )
    db.add(asst_msg)
    db.commit()

    return ChatResponse(
        reply=final_reply_text,
        session_id=str(session.id),
        message_id=asst_msg_id
    )