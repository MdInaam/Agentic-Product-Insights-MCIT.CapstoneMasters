# pyright: reportArgumentType=false
from __future__ import annotations

import threading
from pathlib import Path
from typing import Any, List, Literal, TypedDict

from llama_cpp import Llama  # type: ignore


# ----- Types -----

Role = Literal["system", "user", "assistant"]


class ChatMessage(TypedDict):
    role: Role
    content: str


# ----- Global model instance (lazy-loaded) -----

_llama_instance: Llama | None = None
_llama_lock = threading.Lock()


def get_llama() -> Llama:
    """
    Lazy-load the Qwen3 4B model once and reuse it.
    """
    global _llama_instance
    if _llama_instance is not None:
        return _llama_instance

    with _llama_lock:
        if _llama_instance is not None:
            return _llama_instance

        # Backend/app/llm/client.py -> go up 1 level to Backend/app, then to models/LLM
        base_dir = Path(__file__).resolve().parent.parent
        model_path = base_dir / "models" / "LLM" / "Qwen_Qwen3-4B-Q8_0.gguf"

        if not model_path.exists():
            raise FileNotFoundError(f"LLM model not found at {model_path}")

        _llama_instance = Llama(
            model_path=str(model_path),
            n_ctx=4096,    # context window
            n_threads=6,   # tune for your CPU
            n_gpu_layers=0,  # CPU only for now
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
    Send chat messages to Qwen3 and get a text reply.
    No tools / JSON yet, just plain chat.
    """
    llm = get_llama()

    # Explicitly non-streaming, we expect a dict-like result.
    result: Any = llm.create_chat_completion(
        messages=messages,
        max_tokens=max_tokens,
        temperature=temperature,
        stream=False,
    )

    # llama-cpp-python returns an OpenAI-ish dict:
    # {"choices": [{"message": {"role": "assistant", "content": "..."}}, ...], ...}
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