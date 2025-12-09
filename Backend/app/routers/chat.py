# Backend/app/routers/chat.py

import uuid
import json
import calendar
import re
from datetime import datetime
from typing import Any, List, Literal, Optional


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
    ChatMessageRead,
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
    scrape_missing_post_comments,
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
- Products MUST exist in the 'products' table before you can scrape or analyze them.

YOUR TOOLS (use these for ALL data queries):
1. run_read_only_sql(query): Execute a SELECT query. Returns JSON rows.
2. lookup_product(name): Check if a product exists. Returns ID and exists=true/false.
3. create_product(name, category?): Register a NEW product. REQUIRED before scraping a new product.
4. check_scrape_status(product_id): Check if posts/comments exist in DB.
5. trigger_scrape(product_id, month?, year?, start?, end?, force?): Fetch posts/comments from Reddit.
6. scrape_missing_post_comments(product_id, limit?, post_ids?): Fetch comments for posts missing them.
7. check_analysis_status(product_id): Check how many comments need analysis.
8. trigger_analysis(product_id): Run analysis on a SMALL BATCH of comments.
9. get_product_summary(product_id): Get overall sentiment and complaint summary.

═══════════════════════════════════════════════════════════════
CRITICAL: PRODUCT WORKFLOW HIERARCHY (ALWAYS FOLLOW THIS ORDER)
═══════════════════════════════════════════════════════════════
When a user asks about ANY product, follow these steps IN ORDER:

STEP 1 - PRODUCT CHECK:
   Call lookup_product(name) FIRST to check if the product exists.
   - If exists=false: You MUST offer to CREATE the product first. Say:
     "I don't see [product name] in our database yet. Would you like me to add it first?"
   - If exists=true: Proceed to Step 2.
   - NEVER skip this step. NEVER offer to scrape a product that doesn't exist.

STEP 2 - SCRAPE STATUS CHECK:
   Call check_scrape_status(product_id) to see current data inventory.
   - If no posts/comments: Offer to scrape Reddit for this product.
   - If data exists but is stale: Offer to refresh with a new scrape.
   - If data is fresh: Proceed to Step 3.

STEP 3 - COMMENT BACKFILL:
   If posts_missing_comments > 0, call scrape_missing_post_comments before analysis.

STEP 4 - ANALYSIS STATUS CHECK:
   Call check_analysis_status(product_id) to see how many comments need analysis.
   - If pending > 0: Offer to run analysis batches.
   - If all analyzed: Proceed to Step 5.

STEP 5 - SUMMARY/INSIGHTS:
   Call get_product_summary(product_id) to show sentiment distribution and insights.

EXAMPLE OF CORRECT BEHAVIOR:
User: "Do we have analysis for XYZ Product?"
Step 1: Call lookup_product("XYZ Product")
Result: {{"exists": false}}
Response: "I don't see XYZ Product in our database yet. Would you like me to add it so we can start collecting reviews?"

User: "Yes"
Step 1b: Call create_product("XYZ Product")
Result: {{"id": 5, "name": "XYZ Product", "status": "created"}}
Response: "I've added XYZ Product to our database. Would you like me to scrape Reddit for reviews? I can fetch posts from a specific month/year."

EXAMPLE OF WRONG BEHAVIOR:
User: "Do we have analysis for XYZ Product?"
Response: "No analysis yet. Should I scrape Reddit?"
^ THIS IS WRONG. You didn't check if the product exists first!

═══════════════════════════════════════════════════════════════

SCRAPE PLAYBOOK (ALWAYS FOLLOW THIS ORDER):
1. Run check_scrape_status before calling trigger_scrape (unless you already called it in this conversation and nothing changed).
2. If data was scraped recently, explain the date range, post/comment inventory, and whether any posts still need comments scraped. Only trigger a new scrape if the user insists on a new timeframe (pass month/year or start/end) or the data is stale.
3. After a successful scrape, report how many posts/comments were added and whether any posts still lack comments.
4. If posts_missing_comments > 0, call scrape_missing_post_comments before suggesting a new scrape. Describe how many posts still need comment coverage and confirm once the backfill completes.
5. When scraping yields no new posts (and no comment gaps remain), offer to analyze existing comments or scrape a different timeframe.

FOLLOW-UP ANALYSIS FLOW:
- After scraping (or when the user asks "what next"), check whether all posts have comments; if they do, call check_analysis_status to see if more analysis batches are needed.
- If posts still lack comments, run scrape_missing_post_comments before offering analysis or insights.
- If all comments are analyzed, offer a get_product_summary instead of re-running analysis.

CUSTOM SCRAPE WINDOWS:
- If the user asks for "October 2025" (or any specific month/year), call trigger_scrape with those values.
- Include a descriptive time_window label (e.g., "October 2025") plus month and year integers in the args.
- Historical scrapes require force=true so the 24h freshness check does not skip them.
- For broader periods (e.g., "all of 2024"), pass explicit ISO timestamps via start/end spanning that entire range.
- Example JSON: {{"tool": "trigger_scrape", "args": {{"product_id": 0, "month": 10, "year": 2025, "time_window": "October 2025", "force": true}}}}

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
  * IMPORTANT: If the user asks for a summary BUT hasn't mentioned a specific product yet in the conversation,
    FIRST ask them which product they want analyzed. Do NOT call get_product_summary with product_id=0.
    Example: User says "Show me visualizations" → You respond: "Which product would you like to analyze? 
    I can help with Ordinary Niacinamide, CeraVe, etc." THEN wait for them to choose.

9. PRODUCT IDS:
   - NEVER guess a product_id.
   - If you want to operate on the product the user is currently asking about and you don't know its id,
     set "product_id": 0 in the tool args and the system will fill it from context.
   - If you want a different product, you MUST call lookup_product(name) first and then use the returned id.

═══════════════════════════════════════════════════════════════
FORMATTING PRODUCT SUMMARIES (Critical for Readability)
═══════════════════════════════════════════════════════════════
WHEN YOU CALL get_product_summary(product_id) AND GET THE RESULTS:

✓ DO:
  - Write a SHORT introductory line (1–2 sentences max)
  - Split the response into clear markdown sections with headings
  - Use bullet points for all lists (sentiment, complaints, examples)
  - Keep each section concise and scannable
  - Include counts and percentages where relevant

✗ DO NOT:
  - Paste raw JSON or tool output
  - Write one giant dense paragraph
  - Use inline markdown bold within paragraphs
  - Include verbose explanations

FORMAT TEMPLATE (follow this exactly):

[1 short intro line summarizing the product]

## Sentiment Distribution
• Positive: X% (N/total)
• Neutral: X% (N/total)
• Negative: X% (N/total)

## Top Complaint Categories
• [Category 1]: N mentions
• [Category 2]: N mentions
• [Category 3]: N mentions
(list top 3–5 only, highest counts first)

## Example Reviews
• **Positive**: "[Short quote or paraphrase]"
• **Neutral**: "[Short quote or paraphrase]"
• **Negative**: "[Short quote or paraphrase]"

EXAMPLE (GOOD):
Here's what people are saying about Ordinary Niacinamide:

## Sentiment Distribution
• Positive: 45% (14/31)
• Neutral: 35% (11/31)
• Negative: 20% (6/31)

## Top Complaint Categories
• Breakouts: 5 mentions
• Irritation: 3 mentions
• Smell: 2 mentions

## Example Reviews
• **Positive**: "Works wonderfully and very moisturising"
• **Neutral**: "It's okay, does the job"
• **Negative**: "Broke me out with acne"

CRITICAL REMINDER:
- Never write one giant paragraph for summaries.
- Always split into sections and bullet points when reporting product insights.
- The frontend will show your text alongside charts, so keep it SHORT and CLEAN.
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
    session_read = ChatSessionRead.from_orm(session)

    enhanced_messages: list[ChatMessageRead] = []
    for msg in session.messages:
        msg_read = ChatMessageRead.from_orm(msg)
        if msg.meta_json:
            try:
                meta_payload = json.loads(msg.meta_json)
            except json.JSONDecodeError:
                meta_payload = {}
            msg_read.product_summary = meta_payload.get("product_summary")
        enhanced_messages.append(msg_read)

    session_read.messages = enhanced_messages
    return session_read

@router.patch("/sessions/{session_id}/title", response_model=ChatSessionRead)
def update_session_title(session_id: str, title: str, db: Session = Depends(get_db)):
    """Update the title of a chat session."""
    session = db.query(ChatSession).filter(ChatSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    session.title = title  # type: ignore
    session.updated_at = datetime.utcnow()  # type: ignore
    db.commit()
    db.refresh(session)
    return session

@router.post("/generate-title")
def generate_chat_title():
    """Generate a creative chat title using the LLM."""
    try:
        # Generate a creative title for a new chat session
        # Use a SHORT prompt to avoid context overflow
        prompt = "Create a 2-4 word title for a product sentiment analysis chat. Be creative. Reply ONLY the title."
        messages = [
            LLMMessage(role="user", content=prompt)
        ]
        response = generate_chat_completion(messages, temperature=0.8, max_tokens=20)
        
        title = response.strip()
        print(f"[TITLE GENERATION] Raw LLM response: '{title}'")
        
        # Limit to reasonable length and clean up
        if len(title) > 50:
            title = title[:47] + "..."
        # Remove any quotes or special chars that might wrap the title
        title = title.strip('"\'')
        
        final_title = title if title else "New Chat"
        print(f"[TITLE GENERATION] Final title: '{final_title}'")
        return {"title": final_title}
    except Exception as e:
        print(f"[TITLE GENERATION ERROR] {str(e)}")
        return {"title": "New Chat"}

# ---------------------------------------------------------
# Helper: Infer current product from conversation text
# ---------------------------------------------------------

def infer_current_product_from_history(db: Session, history_records: list[DBChatMessage]) -> tuple[int | None, str | None]:
    """
    Try to infer which product the user is talking about by scanning
    recent messages (user + assistant) for known product names.
    Uses fuzzy matching to handle typos and partial matches.
    Returns (product_id, product_name) or (None, None).
    """
    from difflib import SequenceMatcher
    
    products = db.query(Product).all()
    if not products:
        return None, None

    # Search from most recent to oldest
    for msg in reversed(history_records):
        text = (msg.content or "").lower()
        
        for p in products:
            name = (p.name or "").lower()
            if not name:
                continue
            
            # Exact match (most reliable)
            if name in text:
                return int(p.id), str(p.name)  # type: ignore
            
            # Fuzzy match: if any word in the product name appears in the text
            # Split product name into words and check each word
            product_words = name.split()
            for word in product_words:
                if len(word) > 3:  # Only check words > 3 chars (avoid matching "the", "and", etc)
                    # Check if word appears as substring
                    if word in text:
                        return int(p.id), str(p.name)  # type: ignore
                    
                    # Fuzzy similarity: if similarity > 80%, match
                    for text_word in text.split():
                        similarity = SequenceMatcher(None, word, text_word).ratio()
                        if similarity > 0.80:  # 80% match threshold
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
    
    ALSO: If the LLM provides a DIFFERENT valid product_id than the current context,
    we should use the current_product_id since that's what the user is discussing.
    """
    product_tools = {
        "check_scrape_status",
        "trigger_scrape",
        "scrape_missing_post_comments",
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
    
    # NEW: If the LLM provided a DIFFERENT product_id than the current context,
    # override with current_product_id (the LLM is likely confused)
    if pid_int != current_product_id:
        print(
            f"   [GUARD] LLM suggested product_id={pid_int} but current context is {current_product_id}. "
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
            start_arg = args.get("start")
            end_arg = args.get("end")
            start_dt = None
            end_dt = None

            if isinstance(start_arg, str) and start_arg:
                try:
                    start_dt = datetime.fromisoformat(start_arg)
                except ValueError:
                    start_dt = None

            if isinstance(end_arg, str) and end_arg:
                try:
                    end_dt = datetime.fromisoformat(end_arg)
                except ValueError:
                    end_dt = None

            month_arg = args.get("month")
            year_arg = args.get("year")

            month_val: int | None = None
            if month_arg is not None:
                try:
                    month_val = int(month_arg)
                except (TypeError, ValueError):
                    month_val = None

            year_val: int | None = None
            if year_arg is not None:
                try:
                    year_val = int(year_arg)
                except (TypeError, ValueError):
                    year_val = None

            force_arg = args.get("force", False)
            if isinstance(force_arg, str):
                force_flag = force_arg.lower() in {"1", "true", "yes"}
            else:
                force_flag = bool(force_arg)

            return trigger_scrape(
                db,
                int(args.get("product_id", 0)),
                start=start_dt,
                end=end_dt,
                time_window=args.get("time_window"),
                month=month_val,
                year=year_val,
                force=force_flag,
            )
        elif tool_name == "scrape_missing_post_comments":
            limit_arg = args.get("limit")
            try:
                limit_val = int(limit_arg) if limit_arg is not None else None
            except (TypeError, ValueError):
                limit_val = None

            post_ids_arg = args.get("post_ids")
            post_ids_list: list[int] | None = None
            if isinstance(post_ids_arg, list):
                try:
                    post_ids_list = [int(pid) for pid in post_ids_arg]
                except (TypeError, ValueError):
                    post_ids_list = None

            return scrape_missing_post_comments(
                db,
                int(args.get("product_id", 0)),
                limit=limit_val,
                post_ids=post_ids_list,
            )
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
    
    # NEW: stash the last summary JSON so we can send charts back
    last_summary_json: Optional[str] = None
    
    # ============ ENFORCEMENT: Detect affirmative/action commands ============
    user_msg_lower = request.message.lower().strip()
    forced_tool_call: dict | None = None

    # Detect explicit month/year scraping requests (e.g., "scrape October 2025")
    month_keyword_map: dict[str, int] = {}
    for idx, name in enumerate(calendar.month_name):
        if idx == 0:
            continue
        month_keyword_map[name.lower()] = idx
    for idx, abbr in enumerate(calendar.month_abbr):
        if idx == 0:
            continue
        month_keyword_map[abbr.lower()] = idx
    month_keyword_map["sept"] = 9  # common variant

    detected_month_num: int | None = None
    detected_month_label: str | None = None
    for keyword, idx in month_keyword_map.items():
        if re.search(rf"\b{re.escape(keyword)}\b", user_msg_lower):
            detected_month_num = idx
            detected_month_label = calendar.month_name[idx]
            break

    detected_year: int | None = None
    year_match = re.search(r"(20\d{2})", user_msg_lower)
    if year_match:
        detected_year = int(year_match.group(1))

    scrape_keywords = [
        "scrape",
        "scraping",
        "rescrape",
        "fetch",
        "pull",
        "collect",
        "gather",
        "pull data",
        "fetch data",
        "scrape data",
        "get data",
    ]
    wants_custom_month_scrape = (
        detected_month_num is not None
        and any(keyword in user_msg_lower for keyword in scrape_keywords)
    )

    if (
        wants_custom_month_scrape
        and current_product_id is not None
        and detected_month_num is not None
        and detected_month_label is not None
    ):
        if detected_year is None:
            now_dt = datetime.utcnow()
            detected_year = now_dt.year
            if detected_month_num > now_dt.month:
                detected_year -= 1

        forced_tool_call = {
            "tool": "trigger_scrape",
            "args": {
                "product_id": current_product_id,
                "month": detected_month_num,
                "year": detected_year,
                "time_window": f"{detected_month_label} {detected_year}",
                "force": True,
            },
        }

        print(
            "   [ENFORCED] Custom month scrape detected. "
            f"Forcing trigger_scrape for {detected_month_label} {detected_year}"
        )

    comment_scrape_keywords = [
        "scrape the comments",
        "scrape comments",
        "fetch the comments",
        "pull comments",
        "gather comments",
        "comments that are missing",
        "missing comments",
    ]
    wants_comment_scrape = any(phrase in user_msg_lower for phrase in comment_scrape_keywords)
    comment_limit = None
    limit_match = re.search(r"(\d+)\s+(?:post|posts)", user_msg_lower)
    if limit_match:
        try:
            comment_limit = int(limit_match.group(1))
        except ValueError:
            comment_limit = None

    if wants_comment_scrape and current_product_id and forced_tool_call is None:
        forced_tool_call = {
            "tool": "scrape_missing_post_comments",
            "args": {"product_id": current_product_id, "limit": comment_limit},
        }
        print(
            "   [ENFORCED] Comment backfill request detected. "
            f"Scraping comments for up to {comment_limit or 'all pending'} posts."
        )

    wants_general_scrape = (
        "scrape" in user_msg_lower
        and not wants_custom_month_scrape
        and not wants_comment_scrape
        and forced_tool_call is None
    )

    if wants_general_scrape and current_product_id:
        forced_tool_call = {
            "tool": "check_scrape_status",
            "args": {"product_id": current_product_id},
        }
        print(
            "   [ENFORCED] General scrape request detected. "
            "Checking scrape status before any new scrape."
        )

    if not forced_tool_call:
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
            "insights on",
            "get insights",
            "insight on",
            "show insights",
            "what insights",
            "visualization",
            "visualizations",
            "visualisation",
            "visualisations",
            "visualize",
            "visualise",
            "show me charts",
            "show charts",
            "chart for",
            "charts for",
            "graph for",
            "graphs for",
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
                        # NEW: Look for summary / sentiment / complaint / visualization wording
                        mentions_summary = any(
                            kw in last_assistant_msg
                            for kw in ["sentiment", "complaint", "summary", "insights", "visualizations", "visualization", "charts", "chart", "graphs", "graph"]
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
            
            # NEW: capture product summary if this was get_product_summary
            if tool_name == "get_product_summary":
                last_summary_json = tool_result_json
            
            # NEW: Auto-follow-up with get_product_summary when trigger_analysis completes
            if tool_name == "trigger_analysis" and "error" not in tool_result_json.lower():
                try:
                    analysis_result = json.loads(tool_result_json)
                    if analysis_result.get("remaining_pending", 1) == 0:
                        # All analysis done! Auto-fetch summary for charts
                        product_id = tool_args.get("product_id") or current_product_id
                        if product_id:
                            print(f"   [AUTO] Analysis complete! Fetching product summary for charts...")
                            summary_result = get_product_summary(db, int(product_id))
                            last_summary_json = summary_result
                except Exception as e:
                    print(f"   [AUTO] Could not auto-fetch summary: {e}")
            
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
        response_text = generate_chat_completion(current_context, max_tokens=1024, temperature=0.6)
        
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

            # GUARD: If get_product_summary is called without product context, DON'T execute it
            # Instead, ask for clarification
            if tool_name == "get_product_summary" and current_product_id is None:
                print(f"   [GUARD] get_product_summary called without product context. Asking for clarification.")
                # Get list of available products
                available_products = db.query(Product).limit(5).all()
                product_names = [str(p.name) for p in available_products]
                products_str = ", ".join(product_names) if product_names else "None available"
                
                # Force the LLM to ask which product
                clarification_msg = f"I'd like to show you sentiment analysis, but I need to know which product you're interested in. Available products: {products_str}. Which one would you like me to analyze?"
                final_reply_text = clarification_msg
                break  # Exit the loop and return this response

            # C. Execute Tool
            tool_result_json = execute_tool_call(tool_name, tool_args, db)  # type: ignore

            # NEW: capture product summary
            if tool_name == "get_product_summary":
                last_summary_json = tool_result_json
            
            # Default observation
            observation = f"Tool '{tool_name}' returned: {tool_result_json}"
            
            # NEW: Auto-follow-up with get_product_summary when trigger_analysis completes
            if tool_name == "trigger_analysis" and "error" not in tool_result_json.lower():
                try:
                    analysis_result = json.loads(tool_result_json)
                    if analysis_result.get("remaining_pending", 1) == 0:
                        # All analysis done! Auto-fetch summary for charts
                        product_id = tool_args.get("product_id") or current_product_id
                        if product_id:
                            print(f"   [AUTO] Analysis complete! Fetching product summary for charts...")
                            summary_result = get_product_summary(db, int(product_id))
                            last_summary_json = summary_result
                except Exception as e:
                    print(f"   [AUTO] Could not auto-fetch summary: {e}")
            
            # D. Update Context
            current_context.append({"role": "assistant", "content": cleaned_response})
            
            # SPECIAL HANDLING: If get_product_summary, convert JSON to pre-formatted text
            if tool_name == "get_product_summary" and "error" not in tool_result_json.lower():
                try:
                    summary_data = json.loads(tool_result_json)
                    # Convert JSON to pre-formatted markdown text
                    formatted = f"""Here's what people are saying about {summary_data.get('product_name', 'the product')}:

## Sentiment Distribution
• Positive: {summary_data['sentiment_distribution'].get('positive', 0)} reviews
• Neutral: {summary_data['sentiment_distribution'].get('neutral', 0)} reviews
• Negative: {summary_data['sentiment_distribution'].get('negative', 0)} reviews

## Top Complaint Categories
"""
                    # Sort complaint counts by value
                    complaints = {k: v for k, v in summary_data['complaint_counts'].items() if k != 'other' and v > 0}
                    sorted_complaints = sorted(complaints.items(), key=lambda x: x[1], reverse=True)
                    
                    if sorted_complaints:
                        for category, count in sorted_complaints[:5]:
                            formatted += f"• {category.capitalize()}: {count} mentions\n"
                    else:
                        formatted += "• No specific complaints recorded\n"
                    
                    # Add example reviews
                    formatted += "\n## Example Reviews\n"
                    examples = summary_data.get('recent_examples', {})
                    
                    if examples.get('positive'):
                        pos = examples['positive'][0]
                        formatted += f"• **Positive**: \"{pos.get('body', '')[:80]}...\"\n"
                    
                    if examples.get('neutral'):
                        neu = examples['neutral'][0]
                        formatted += f"• **Neutral**: \"{neu.get('body', '')[:80]}...\"\n"
                    
                    if examples.get('negative'):
                        neg = examples['negative'][0]
                        formatted += f"• **Negative**: \"{neg.get('body', '')[:80]}...\"\n"
                    
                    # RETURN THE FORMATTED TEXT DIRECTLY - DON'T LET LLM RE-EXPRESS IT
                    # This preserves the newlines and formatting
                    final_reply_text = formatted
                    break  # Exit the agent loop immediately with the formatted text
                except Exception as e:
                    print(f"[SUMMARY FORMATTING ERROR] {str(e)}")
                    observation = f"Tool '{tool_name}' returned: {tool_result_json}"
            
            # FALLBACK: If get_product_summary failed, provide helpful error message
            if tool_name == "get_product_summary" and "error" in tool_result_json.lower():
                products = db.query(Product).limit(5).all()
                product_names = [str(p.name) for p in products]
                products_str = ", ".join(product_names) if product_names else "None available"
                observation = f"Tool returned an error: {tool_result_json}\n\nPlease specify which product to analyze. Available: {products_str}"
                print(f"   [ERROR FALLBACK] Tool failed, asking for clarification")
            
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

    # NEW: try to parse product summary JSON if present
    summary_payload = None
    if last_summary_json:
        try:
            summary_payload = json.loads(last_summary_json)
        except Exception:
            summary_payload = None

    meta_payload: dict[str, Any] | None = None
    if summary_payload is not None:
        meta_payload = {"product_summary": summary_payload}

    # 5. Save Assistant Reply
    asst_msg_id = str(uuid.uuid4())
    asst_msg = DBChatMessage(
        id=asst_msg_id,
        session_id=str(session.id),
        role="assistant",
        content=final_reply_text,
        meta_json=json.dumps(meta_payload) if meta_payload else None,
    )
    db.add(asst_msg)
    db.commit()

    return ChatResponse(
        reply=final_reply_text,
        session_id=str(session.id),
        message_id=asst_msg_id,
        product_summary=summary_payload,  # NEW
    )