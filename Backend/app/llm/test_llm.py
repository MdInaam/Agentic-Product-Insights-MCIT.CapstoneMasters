from .client import generate_chat_completion, ChatMessage


def main() -> None:
    msgs: list[ChatMessage] = [
        {
            "role": "system",
            "content": (
                "You are a helpful assistant for a project called "
                "Product Sentiment Cloud. Answer briefly."
            ),
        },
        {"role": "user", "content": "Hi! In one sentence, what is niacinamide?"},
    ]

    reply = generate_chat_completion(msgs, max_tokens=512)

    print("MODEL REPLY:\n", reply)


if __name__ == "__main__":
    main()
