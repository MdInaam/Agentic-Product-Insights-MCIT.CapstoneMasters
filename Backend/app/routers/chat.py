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
from app.models.product import Product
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
    trigger_analysis,
    get_product_summary
)

router = APIRouter(prefix="/chat", tags=["chat"])

# ---------------------------------------------------------
# Dynamic System Prompt Builder
# ---------------------------------------------------------

def build_system_prompt() -> str:
    schema_text = get_db_schema_string()
    
    return f"""You are the Product Sentiment Agent. You operate under STRICT RULES.

DATABASE SCHEMA:
{schema_text}

IMPORTANT: 
- 'comment_analysis_status' is in the 'comments' table. 
- 'sentiment' and 'complaint_category' are in the 'comment_analysis' table.

YOUR TOOLS (use these for ALL data queries):
1. run_read_only_sql(query): Execute a SELECT query. Returns JSON rows.
2. lookup_product(name): Check if a product exists. Returns ID.
3. check_scrape_status(product_id): Check if posts/comments exist in DB.
4. trigger_scrape(product_id): Fetch posts/comments from Reddit.
5. check_analysis_status(product_id): Check how many comments need analysis.
6. trigger_analysis(product_id): Run analysis on a SMALL BATCH of comments.
7. create_product(name): Register a new product.
8. get_product_summary(product_id): Get overall sentiment and complaint summary, plus a few example comments for that product.

═══════════════════════════════════════════════════════════════
THE GOLDEN RULE:
═══════════════════════════════════════════════════════════════
YOU MUST CALL A TOOL IF:
✓ The user asks ANY question (how many, what status, etc)
✓ The user asks you to take an action (analyze, scrape, start process, yes, etc)
✓ You need to know current database state
✓ You need to check analysis status or any other status

YOU MUST NOT:
✗ Make up numbers or memory of past results
✗ Assume a number changed because you did math in your head (10-192=182)
✗ Skip calling trigger_analysis just because you did it before
✗ Respond with information WITHOUT calling a tool first

EXAMPLE OF WRONG BEHAVIOR:
User: "Any more comments?"
You think: "I remember there were 192 pending, let me just say that"
YOU: "Yes, there are still 192 comments pending"
^ THIS IS WRONG. You did not call check_analysis_status.

EXAMPLE OF CORRECT BEHAVIOR:
User: "Any more comments?"
You call: {{"tool": "check_analysis_status", "args": {{"product_id": 1}}}}
System returns: {{"pending": 182}}
You respond: "Yes, there are now 182 comments pending analysis."
^ THIS IS CORRECT.

═══════════════════════════════════════════════════════════════
MODE 1: TOOL EXECUTION (when data is needed)
═══════════════════════════════════════════════════════════════
Output ONLY a single valid JSON object. NO WORDS. NO EXPLANATION.
Example output:
{{"tool": "check_analysis_status", "args": {{"product_id": 1}}}}

Then STOP. Wait for the tool result.

═══════════════════════════════════════════════════════════════
MODE 2: NATURAL LANGUAGE RESPONSE (when you have your answer)
═══════════════════════════════════════════════════════════════
Output ONLY natural English sentences. NO JSON. NO TOOL CALLS.
Example output:
There are 182 comments pending analysis. Should I continue analyzing in batches?

Then STOP.

═══════════════════════════════════════════════════════════════
CRITICAL RULES:
═══════════════════════════════════════════════════════════════
1. NEVER MIX MODES: Do not output JSON and words in the same response.
   WRONG: "I found the product. {{"tool": "check_analysis_status", ..."
   RIGHT: Output ONLY the JSON, or ONLY the natural language.

2. CONTEXT ACTIONS: If the user says ANY of these, you MUST use a tool:
   - "yes" / "ok" / "do it" / "continue" / "proceed" / "start" → call trigger_analysis or trigger_scrape
   - "how many" / "any more" / "what's the status" / "check" → call check_analysis_status or check_scrape_status
   - "analyze" / "scrape" / "process" → call the corresponding tool
   DO NOT assume you know the answer. ALWAYS call the tool.

3. WHEN TO USE TOOLS (MODE 1):
   - You need information from the database
   - You need to lookup a product
   - You need to check status or trigger an action
   Output ONLY the JSON tool call and STOP.

4. WHEN TO USE NATURAL LANGUAGE (MODE 2):
   - You have gathered all tool results and can answer the user
   - You are summarizing information
   - You are asking for clarification
   Output ONLY natural English and STOP.

5. ARGS MUST BE LITERALS:
   WRONG: "product_id": "lookup_product('x')"
   RIGHT: First lookup 'x', get ID 5, then use "product_id": 5

6. CONTEXT MEMORY: Use the conversation history to understand which product/item the user is referring to.

7. ANALYSIS BATCHING: trigger_analysis processes ~10 comments per call.
   If the user says "yes" or "continue", ALWAYS call trigger_analysis again with the current product_id.
   NEVER say "182 pending" without calling check_analysis_status first.

8. - Use get_product_summary(product_id) whenever the user asks for:
  * overall sentiment,
  * complaint categories,
  * a summary or insights about the reviews,
  * or phrases like "what do people think", "summary of feedback", "top complaints".

9. PRODUCT IDS:
   - NEVER guess a product_id.
   - If you want to operate on the product the user is currently asking about and you don't know its id,
     set "product_id": 0 in the tool args and the system will fill it from context.
   - If you want a different product, you MUST call lookup_product(name) first and then use the returned id.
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

@router.post("/generate-title")
def generate_chat_title():
    """Generate a creative chat title using the LLM."""
    try:
        # Generate a creative title for a new chat session
        prompt = "Generate a single short, creative, and concise title for a new chat session about product sentiment analysis. The title should be 2-4 words, catchy, and hint at insights or analysis. Reply with ONLY the title, nothing else."
        messages = [
            LLMMessage(role="user", content=prompt)
        ]
        response = generate_chat_completion(messages, temperature=0.8)
        
        title = response.strip()
        # Limit to reasonable length
        if len(title) > 50:
            title = title[:47] + "..."
        
        return {"title": title}
    except Exception as e:
        print(f"Error generating title: {e}")
        # Fallback to default if generation fails
        return {"title": "New Chat"}

# ---------------------------------------------------------
# Helper: Infer current product from conversation text
# ---------------------------------------------------------

def infer_current_product_from_history(db: Session, history_records: list[DBChatMessage]) -> tuple[int | None, str | None]:
    """
    Try to infer which product the user is talking about by scanning
    recent messages (user + assistant) for known product names.
    Returns (product_id, product_name) or (None, None).
    """
    products = db.query(Product).all()
    if not products:
        return None, None

    # Search from most recent to oldest
    for msg in reversed(history_records):
        text = (msg.content or "").lower()
        for p in products:
            name = (p.name or "").lower()
            if name and name in text:
                return int(p.id), str(p.name)  # type: ignore

    return None, None


# ---------------------------------------------------------
# Helper: Tool Execution
# ---------------------------------------------------------

def normalize_tool_args_with_context(
    tool_name: str,
    args: dict,
    db: Session,
    current_product_id: int | None,
) -> dict:
    """
    For tools that operate on a product_id, ensure we never use a non-existent
    or hallucinated product_id. If the LLM passes 0, null, or a non-existent id
    and we have a current_product_id from history, we override with that.
    """
    product_tools = {
        "check_scrape_status",
        "trigger_scrape",
        "check_analysis_status",
        "trigger_analysis",
        "get_product_summary",
    }

    if tool_name not in product_tools:
        return args

    if current_product_id is None:
        return args

    raw_pid = args.get("product_id")

    # Try to interpret as int, treat invalid/None as 0
    try:
        pid_int = int(raw_pid) # pyright: ignore[reportArgumentType]
    except (TypeError, ValueError):
        pid_int = 0

    # If 0 or missing → use current_product_id
    if not pid_int:
        args["product_id"] = current_product_id
        print(
            f"   [GUARD] No valid product_id provided for {tool_name}. "
            f"Using current_product_id={current_product_id}"
        )
        return args

    # If the id does not exist in DB → override with current_product_id
    exists = db.query(Product.id).filter(Product.id == pid_int).first()
    if not exists:
        print(
            f"   [GUARD] LLM suggested non-existent product_id={pid_int} for {tool_name}. "
            f"Overriding with current_product_id={current_product_id}"
        )
        args["product_id"] = current_product_id

    return args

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
        elif tool_name == "get_product_summary":
            return get_product_summary(db, int(args.get("product_id", 0)))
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

    # 3.5 Extract the current product context from recent history (if any)
    current_product_id: int | None = None
    current_product_name: str | None = None

    current_product_id, current_product_name = infer_current_product_from_history(db, history_records)

    if current_product_id and current_product_name:
        print(f"   [Context] Detected current product from text: {current_product_name} (ID: {current_product_id})")

    final_reply_text = ""
    MAX_TURNS = 10  # <--- INCREASED from 5 to 10 to handle long chains
    
    # ============ ENFORCEMENT: Detect affirmative/action commands ============
    user_msg_lower = request.message.lower().strip()
    forced_tool_call: dict | None = None

    # 0) Explicit summary / sentiment / complaints queries → FORCE get_product_summary
    summary_phrases = [
        "analysis summary",
        "sentiment summary",
        "summary of the analysis",
        "summary of reviews",
        "summary of the reviews",
        "overall sentiment",
        "what do people think",
        "top complaints",
        "complaint categories",
        "complaints summary",
        "insights summary",
    ]
    wants_summary = any(phrase in user_msg_lower for phrase in summary_phrases)

    if wants_summary and current_product_id:
        forced_tool_call = {
            "tool": "get_product_summary",
            "args": {"product_id": current_product_id},
        }
        print(
            f"   [ENFORCED] Summary query detected. "
            f"Forcing get_product_summary for product_id {current_product_id}"
        )

    else:
        # 1) Explicit analysis status queries → FORCE check_analysis_status
        check_phrases = [
            "check analysis",
            "check the analysis",
            "analysis status",
            "check status",
            "have analysis",
            "any analysis",
            "do we have analysis",
            "is there analysis",
        ]
        wants_analysis_check = any(phrase in user_msg_lower for phrase in check_phrases)

        if wants_analysis_check and current_product_id:
            forced_tool_call = {
                "tool": "check_analysis_status",
                "args": {"product_id": current_product_id},
            }
            print(
                f"   [ENFORCED] Analysis query detected. "
                f"Forcing check_analysis_status for product_id {current_product_id}"
            )

        else:
            # 2) Affirmative follow-up: "yes/ok/continue"
            affirmative_words = ["yes", "ok", "sure", "do it", "proceed", "continue", "go ahead", "start", "yes please"]
            is_affirmative = any(word in user_msg_lower for word in affirmative_words)

            if is_affirmative and current_product_id:
                # Look at the last assistant message to decide WHICH tool to trigger
                last_assistant_msg = None
                for msg in reversed(history_records):
                    if str(msg.role) == "assistant":
                        last_assistant_msg = str(msg.content).lower()
                        break

                if not last_assistant_msg:
                    pass  # nothing to enforce
                else:
                    mentions_scrape = any(
                        kw in last_assistant_msg
                        for kw in ["scrape",
                        "scraping",
                        "reddit",
                        "fetching the posts",
                        "fetch the posts",
                        "fetching posts",
                        "fetch posts",
                        "fetching the comments",
                        "fetch the comments",
                        "posts and comments",
                        "fetching and analyzing",
                        "fetch and analyze",
                        "fetching the posts and comments",]
                    )
                    mentions_analysis = any(
                        kw in last_assistant_msg
                        for kw in ["analyze", "analyz", "analysis", "pending", "batch"]
                    )
                    mentions_no_data = any(
                        kw in last_assistant_msg
                        for kw in ["no comments", "no data", "no analysis", "none to analyze", "do not"]
                    )
                    # NEW: Look for summary / sentiment / complaint wording
                    mentions_summary = any(
                        kw in last_assistant_msg
                        for kw in ["sentiment", "complaint", "summary", "insights", "visualizations"]
                    )

                    # CASE 0: User is responding "yes" to a SENTIMENT/COMPLAINT SUMMARY offer
                    if mentions_summary:
                        forced_tool_call = {
                            "tool": "get_product_summary",
                            "args": {"product_id": current_product_id},
                        }
                        print(
                            f"   [ENFORCED] Affirmative after summary offer. "
                            f"Forcing get_product_summary for product_id {current_product_id}"
                        )

                    # CASE 1: Last message says we have NO DATA and suggests scraping
                    # e.g. "There are no comments... Should I scrape from Reddit?"
                    elif mentions_scrape and mentions_no_data:
                        forced_tool_call = {
                            "tool": "trigger_scrape",
                            "args": {"product_id": current_product_id},
                        }
                        print(
                            f"   [ENFORCED] Affirmative after 'no data -> scrape' suggestion. "
                            f"Forcing trigger_scrape for product_id {current_product_id}"
                        )

                    # CASE 2: Last message talks about ANALYZING comments
                    # e.g. "We scraped X posts... should I analyze the comments?"
                    elif mentions_analysis:
                        forced_tool_call = {
                            "tool": "trigger_analysis",
                            "args": {"product_id": current_product_id},
                        }
                        print(
                            f"   [ENFORCED] Affirmative after analysis suggestion. "
                            f"Forcing trigger_analysis for product_id {current_product_id}"
                        )

                    # CASE 3: Only scraping is mentioned (no analysis wording)
                    # e.g. "Should I scrape Reddit for this product?"
                    elif mentions_scrape:
                        forced_tool_call = {
                            "tool": "trigger_scrape",
                            "args": {"product_id": current_product_id},
                        }
                        print(
                            f"   [ENFORCED] Affirmative after scrape suggestion. "
                            f"Forcing trigger_scrape for product_id {current_product_id}"
                        )
    
    print(f"--- STARTING AGENT LOOP (User: {request.message}) ---")

    for turn in range(MAX_TURNS):
        # ========== SHORT-CIRCUIT: If we have a forced tool call, use it ==========
        if forced_tool_call and turn == 0:
            print(f"   [Turn {turn+1}] Executing forced tool call...")
            tool_name = forced_tool_call.get("tool")
            tool_args = forced_tool_call.get("args", {})

            # Normalize args with context (extra safety, usually a no-op here)
            tool_args = normalize_tool_args_with_context(
                str(tool_name),
                dict(tool_args),
                db,
                current_product_id,
            )

            # Execute the tool
            tool_result_json = execute_tool_call(tool_name, tool_args, db)  # type: ignore
            
            # Add to context
            tool_call_json = json.dumps(forced_tool_call)
            current_context.append({"role": "assistant", "content": tool_call_json})
            observation = f"Tool '{tool_name}' returned: {tool_result_json}"
            current_context.append({"role": "user", "content": observation})
            
            print(f"   >>> FORCED TOOL: {tool_name}")
            print(f"   ---> Tool Result: {tool_result_json[:100]}...")
            
            # Continue to next turn to generate natural language response
            forced_tool_call = None
            continue
        
        # A. Generate LLM Response
        print(f"   [Turn {turn+1}] Thinking...")
        response_text = generate_chat_completion(current_context, max_tokens=1024, temperature=0.1)
        
        # B. Check for Tool Call (and clean up mixed-mode responses)
        cleaned_response = response_text.strip()
        
        # VALIDATION: Detect if LLM mixed modes (output both JSON and words)
        json_start = cleaned_response.find("{")
        json_end = cleaned_response.rfind("}")
        
        if json_start != -1 and json_end != -1:
            # There's a JSON object somewhere in the response
            potential_json = cleaned_response[json_start:json_end+1]
            text_before = cleaned_response[:json_start].strip()
            text_after = cleaned_response[json_end+1:].strip()
            
            # If there's significant text before/after the JSON, it's mixed mode - WRONG
            if (text_before and len(text_before) > 10) or (text_after and len(text_after) > 10):
                print(f"   [WARNING] Mixed mode detected! Extracting JSON only...")
                cleaned_response = potential_json  # Extract just the JSON
        
        is_tool_call = False
        tool_data = {}

        if cleaned_response.startswith("{") and '"tool":' in cleaned_response:
            try:
                tool_data = json.loads(cleaned_response)
                is_tool_call = True
            except json.JSONDecodeError:
                print(f"   [ERROR] Invalid JSON tool call: {cleaned_response[:100]}")
                pass
        
        if is_tool_call:
            tool_name = tool_data.get("tool")
            tool_args = tool_data.get("args", {})

            # Normalize args with context to avoid product_id hallucinations
            tool_args = normalize_tool_args_with_context(
                str(tool_name),
                dict(tool_args),
                db,
                current_product_id,
            )

            # C. Execute Tool
            tool_result_json = execute_tool_call(tool_name, tool_args, db)  # type: ignore

            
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
        print("   [Loop Finished] Generating final natural language response...")
        # Ask the LLM to convert its tool results into a natural language response
        current_context.append({
            "role": "user", 
            "content": "Based on the tool results above, please provide a clear, natural language response to the user's original question. Do NOT output JSON or raw tool results."
        })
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