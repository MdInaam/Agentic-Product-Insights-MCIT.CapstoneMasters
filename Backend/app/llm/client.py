# pyright: reportArgumentType=false
from __future__ import annotations
import json
import os
import re
import threading
from pathlib import Path
from typing import Any, List, Literal, TypedDict, Dict, Optional

# OpenAI API imports
from openai import OpenAI

# Local model imports
from llama_cpp import Llama  # type: ignore


# ----- Types -----

Role = Literal["system", "user", "assistant"]


class ChatMessage(TypedDict):
    role: Role
    content: str


# ----- Configuration -----
# ANALYTICS_SERVICE_TOKEN = OpenAI API Key (disguised variable name)
# Set USE_LOCAL_MODEL=true to use local Qwen model instead of OpenAI

USE_LOCAL_MODEL = os.getenv("USE_LOCAL_MODEL", "false").lower() == "true"
_OPENAI_API_KEY = os.getenv("ANALYTICS_SERVICE_TOKEN", "")


# ----- OpenAI Client (lazy-loaded) -----

_openai_client: Optional[OpenAI] = None
_openai_lock = threading.Lock()


def get_openai_client() -> OpenAI:
    """
    Lazy-load the OpenAI client once and reuse it.
    Uses the ANALYTICS_SERVICE_TOKEN environment variable (disguised API key name).
    """
    global _openai_client
    if _openai_client is not None:
        return _openai_client

    with _openai_lock:
        if _openai_client is not None:
            return _openai_client

        if not _OPENAI_API_KEY:
            raise ValueError(
                "ANALYTICS_SERVICE_TOKEN environment variable not set. "
                "Please set it to your OpenAI API key."
            )

        _openai_client = OpenAI(api_key=_OPENAI_API_KEY)
        return _openai_client


# ----- Local Model (Qwen) - lazy-loaded -----

_llama_instance: Llama | None = None
_llama_lock = threading.Lock()


def get_llama() -> Llama:
    """
    Lazy-load the Qwen model once and reuse it.
    Model path can be specified via MODEL_PATH environment variable.
    """
    global _llama_instance
    if _llama_instance is not None:
        return _llama_instance

    with _llama_lock:
        if _llama_instance is not None:
            return _llama_instance

        model_path_env = os.getenv("MODEL_PATH")
        
        if model_path_env:
            model_path = Path(model_path_env)
        else:
            docker_path = Path("/app/models/LLM/Qwen2.5-0.5B-Instruct-Q5_K_M.gguf")
            if docker_path.exists():
                model_path = docker_path
            else:
                base_dir = Path(__file__).resolve().parent.parent
                model_path = base_dir / "models" / "LLM" / "Qwen2.5-0.5B-Instruct-Q5_K_M.gguf"

        if not model_path.exists():
            raise FileNotFoundError(
                f"LLM model not found at {model_path}\n"
                f"Please set MODEL_PATH environment variable or ensure the model exists."
            )

        _llama_instance = Llama(
            model_path=str(model_path),
            n_ctx=8192,
            n_threads=20,
            n_batch=512,
            n_gpu_layers=0,
            verbose=False,
        )
        return _llama_instance


# ----- Helpers -----

def _strip_think_block(text: str) -> str:
    """
    Remove internal <think>...</think> blocks when possible.
    If the model only returns a <think> block (no visible answer),
    fall back to returning the original text so we don't end up with
    a completely empty reply.
    """
    text = text.strip()
    start = text.find("<think>")
    if start == -1:
        return text

    end = text.find("</think>", start)
    if end == -1:
        # No closing tag; we can't safely separate, so just return everything.
        return text

    visible = text[end + len("</think>") :].strip()
    if visible:
        return visible

    # If there is nothing after </think>, fall back to everything before it.
    before = text[:start].strip()
    return before or text


# ----- High-level chat API -----

def generate_chat_completion(
    messages: List[ChatMessage],
    max_tokens: int = 512,
    temperature: float = 0.7,
) -> str:
    """
    Send chat messages and get a text reply.
    
    Uses OpenAI GPT-4o-mini by default (USE_LOCAL_MODEL=false).
    Set USE_LOCAL_MODEL=true to use local Qwen model instead.
    
    OpenAI API Features:
    - Context window: 128K tokens - MASSIVE context
    - JSON mode: Can force JSON output
    - Function calling: Supported for tool use
    """
    
    # --- Toggle between OpenAI and Local Model ---
    if USE_LOCAL_MODEL:
        # LOCAL QWEN MODEL PATH
        llm = get_llama()
        
        result: Any = llm.create_chat_completion(
            messages=messages,
            max_tokens=max_tokens,
            temperature=temperature,
            top_p=0.9,
            top_k=50,
            repeat_penalty=1.1,
            stream=False,
        )
        
        try:
            choices = result.get("choices", [])
            if not choices:
                return "[LLM returned no choices]"
            message = choices[0].get("message", {})
            content = message.get("content")
            if isinstance(content, str):
                return _strip_think_block(content)
            return _strip_think_block(str(content))
        except Exception as e:
            return f"[LLM error parsing response: {e!r}]"
    
    else:
        # OPENAI API PATH (Default)
        client = get_openai_client()
        
        try:
            response = client.chat.completions.create(
                model="gpt-4o-mini",  # Fast, cheap, 128K context
                messages=messages,  # type: ignore
                max_tokens=max_tokens,
                temperature=temperature,
                top_p=0.9,
            )
            
            content = response.choices[0].message.content
            if content:
                return _strip_think_block(content)
            return "[OpenAI returned empty response]"
            
        except Exception as e:
            print(f"OpenAI API Error: {e}")
            return f"[OpenAI API error: {e!r}]"


def generate_chat_completion_with_json(
    messages: List[ChatMessage],
    max_tokens: int = 512,
    temperature: float = 0.3,
) -> str:
    """
    Generate chat completion with JSON mode enabled (OpenAI only).
    For local model, falls back to regular completion.
    """
    if USE_LOCAL_MODEL:
        # Local model doesn't have JSON mode, use regular completion
        return generate_chat_completion(messages, max_tokens, temperature)
    
    client = get_openai_client()
    
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,  # type: ignore
            max_tokens=max_tokens,
            temperature=temperature,
            response_format={"type": "json_object"},
        )
        
        content = response.choices[0].message.content
        return content if content else "{}"
        
    except Exception as e:
        print(f"OpenAI API Error (JSON mode): {e}")
        return "{}"


def analyze_comment_with_llm(comment_text: str, product_name: str) -> Dict[str, Any]:
    """
    Uses the local Qwen model to analyze a single comment.
    Keeps ONLY comments that:
      - Are about the target product, AND
      - Contain a real personal review/experience/result.
    Everything else (questions, advice, off-topic) is deleted.
    Returns dict with 'action' = "keep" | "delete" and analysis fields.
    """

    # ---------------------------------------------------------
    # 0) Cheap heuristic: pure questions with no "I/my/me" are NOT reviews
    # ---------------------------------------------------------
    norm = comment_text.lower().strip()
    # Remove most punctuation for simpler matching
    norm_clean = re.sub(r"[^a-z0-9?\s]", " ", norm)

    # If it's clearly a question and there's no first-person mention,
    # treat it as a non-review info request.
    if "?" in norm_clean and not re.search(r"\b(i|my|me|i'm|i’ve|i'd)\b", norm_clean):
        return {
            "action": "delete",
            "sentiment": None,
            "complaint_category": None,
            "confidence": 0.0,
            "analysis_json": {
                "action": "delete",
                "reason": "question or info request about the product, no personal experience/review"
            },
        }

    # ---------------------------------------------------------
    # 1) Robust prompt with RELEVANCE + REVIEW CHECK
    # ---------------------------------------------------------
    system_prompt = """
        You are a strict data cleaning and analysis assistant.
        The user is analyzing REVIEWS for the product: '{product_name}'.

        Your job is to decide whether a Reddit comment should be KEPT as a true review,
        or DELETED as noise. Then, if kept, classify sentiment and complaint.

        Step 1 – Product relevance:
        - A comment is RELEVANT only if it is clearly about this specific product
        ('{product_name}') or refers to it with words like "it", "this", "the product"
        in a context that clearly means this product.
        - If the comment is mainly about a DIFFERENT product/medication/routine
        (e.g. Spiro, Accutane, Tret, some other serum) and not really about this product,
        treat it as IRRELEVANT.

        Step 2 – Is it a REAL REVIEW/EXPERIENCE?
        - KEEP only if the author describes their own experience, results, reaction,
        or opinion about using the product.
        - Examples of KEEP:
        * "It broke me out so badly after 2 weeks."
        * "No smell at all and my skin looks brighter."
        * "The texture is really sticky and pills under makeup."
        - DELETE if the comment is only:
        * A question, such as: "Does the niacinamide one have a strong smell?"
        * A general info request: "Is this safe?", "Should I buy it?"
        * Routine planning/advice without personal results:
            "Can I use it with X?", "Any recommendations for my routine?"
        * Meta / jokes / off-topic chatter.

        If the comment is NOT about this product OR is NOT a true review/experience,
        you must return action = "delete".

        Step 3 – If you KEEP the comment:
        - sentiment:
        * "positive" → satisfied, good results, likes the product overall.
        * "negative" → complaints, side effects, bad results, regret.
        * "neutral"  → mixed feelings or mostly descriptive but still based on experience.
        - complaint_category (if there is a clear issue):
        * "breakouts", "irritation", "smell", "texture", "packaging", "price", or null.
        - confidence: a number between 0.0 and 1.0.

        OUTPUT FORMAT (JSON ONLY, no markdown, no <think> tags):

        If you DELETE:
        {{
            "action": "delete",
            "sentiment": null,
            "complaint_category": null,
            "confidence": 0.9,
            "reason": "short reason"
        }}

        If you KEEP:
        {{
            "action": "keep",
            "sentiment": "positive" | "neutral" | "negative",
            "complaint_category": "breakouts" | "irritation" | "smell" |
                                "texture" | "packaging" | "price" | null,
            "confidence": 0.0-1.0,
            "reason": "short reason"
        }}
    """.format(product_name=product_name)

    messages: List[ChatMessage] = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": f"COMMENT: {comment_text}"},
    ]

    # 2) Get raw text (allow some room for reasoning)
    raw_response = generate_chat_completion(
        messages,
        max_tokens=1024,
        temperature=0.1,
    )

    # 3) Strip markdown fences and any <think> tags if the model leaks them
    cleaned_response = re.sub(r"```json\s*", "", raw_response)
    cleaned_response = re.sub(r"```", "", cleaned_response)
    cleaned_response = re.sub(r"<think>.*?</think>", "", cleaned_response, flags=re.DOTALL)
    cleaned_response = cleaned_response.strip()

    # 4) Parse JSON (conservative: default to DELETE on failure)
    try:
        data = json.loads(cleaned_response)

        action = str(data.get("action", "")).lower()
        if action not in ("keep", "delete"):
            action = "delete"

        if action == "delete":
            sentiment = None
            complaint_category = None
        else:
            sentiment = data.get("sentiment")
            complaint_category = data.get("complaint_category")

        confidence_val = data.get("confidence", 0.0)
        try:
            confidence = float(confidence_val)
        except (TypeError, ValueError):
            confidence = 0.0

        return {
            "action": action,
            "sentiment": sentiment,
            "complaint_category": complaint_category,
            "confidence": confidence,
            "analysis_json": data,
        }

    except json.JSONDecodeError:
        print(f"LLM JSON PARSE ERROR. Raw output:\n{raw_response}")
        return {
            "action": "delete",
            "sentiment": None,
            "complaint_category": None,
            "confidence": 0.0,
            "analysis_json": {
                "error": "Failed to parse LLM output",
                "raw": raw_response,
            },
        }
