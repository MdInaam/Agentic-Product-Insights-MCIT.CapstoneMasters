# pyright: reportAttributeAccessIssue=false

from fastapi import APIRouter
from app.llm.client import generate_chat_completion, ChatMessage
from app.schemas.chat import ChatRequest, ChatResponse

router = APIRouter(
    prefix="/chat",
    tags=["chat"],
)


SYSTEM_PROMPT = (
    "You are Product Sentiment Cloud, an assistant that helps analyze "
    "Reddit product reviews and answer general questions. "
    "For now, just answer the user's question clearly and concisely. "
    "Do not mention tools or internal reasoning."
)


@router.post("/", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    messages: list[ChatMessage] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": request.message},
    ]

    reply_text = generate_chat_completion(
        messages,
        max_tokens=512,
        temperature=0.7,
    )

    return ChatResponse(reply=reply_text)
