import React, { useEffect, useMemo, useState } from "react";
import "./App.css";

type Role = "user" | "assistant";

interface Message {
  id: string;
  role: Role;
  content: string;
  createdAt: string;
}

interface Chat {
  id: string;
  title: string;
  createdAt: string;
  messages: Message[];
}

const STORAGE_KEY = "psc_chats_v1";

const createInitialMessage = (): Message => ({
  id: crypto.randomUUID(),
  role: "assistant",
  content:
    "Hey, I’m your Product Sentiment Cloud assistant. Ask me anything about your scraped product reviews or products.",
  createdAt: new Date().toISOString(),
});

const createNewChat = (): Chat => {
  const now = new Date().toISOString();
  return {
    id: crypto.randomUUID(),
    title: "New conversation",
    createdAt: now,
    messages: [createInitialMessage()],
  };
};

const App: React.FC = () => {
  const [chats, setChats] = useState<Chat[]>([]);
  const [activeChatId, setActiveChatId] = useState<string | null>(null);
  const [input, setInput] = useState("");
  const [isSidebarOpen, setIsSidebarOpen] = useState(false);
  const [isSending, setIsSending] = useState(false);

  // load from localStorage once
  useEffect(() => {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (raw) {
        const parsed: Chat[] = JSON.parse(raw);
        if (parsed.length > 0) {
          setChats(parsed);
          setActiveChatId(parsed[0].id);
          return;
        }
      }
    } catch {
      // ignore and fall back to new chat
    }

    const initial = createNewChat();
    setChats([initial]);
    setActiveChatId(initial.id);
  }, []);

  // persist chats
  useEffect(() => {
    if (chats.length === 0) return;
    localStorage.setItem(STORAGE_KEY, JSON.stringify(chats));
  }, [chats]);

  const activeChat = useMemo(() => {
    if (!activeChatId) return chats[0];
    return chats.find((c) => c.id === activeChatId) ?? chats[0];
  }, [chats, activeChatId]);

  const handleToggleSidebar = () => setIsSidebarOpen((prev) => !prev);

  const handleSelectChat = (chatId: string) => {
    setActiveChatId(chatId);
    setIsSidebarOpen(false);
  };

  const handleNewChat = () => {
    const chat = createNewChat();
    setChats((prev) => [chat, ...prev]);
    setActiveChatId(chat.id);
    setIsSidebarOpen(false);
  };

  const updateChatTitleIfNeeded = (chat: Chat, userText: string): string => {
    if (chat.title !== "New conversation") return chat.title;
    const trimmed = userText.trim();
    if (!trimmed) return chat.title;
    return trimmed.length > 40 ? trimmed.slice(0, 37) + "..." : trimmed;
  };

  const handleSend = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeChat || !input.trim() || isSending) return;

    const text = input.trim();
    setInput("");
    setIsSending(true);

    const userMessage: Message = {
      id: crypto.randomUUID(),
      role: "user",
      content: text,
      createdAt: new Date().toISOString(),
    };

    // push user message immediately
    setChats((prev) =>
      prev.map((chat) =>
        chat.id === activeChat.id
          ? {
              ...chat,
              title: updateChatTitleIfNeeded(chat, text),
              messages: [...chat.messages, userMessage],
            }
          : chat
      )
    );

    try {
      const res = await fetch("http://127.0.0.1:8000/chat/", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: text }),
      });

      if (!res.ok) {
        throw new Error(`Backend error: ${res.status}`);
      }

      const data: { reply: string } = await res.json();

      const assistantMessage: Message = {
        id: crypto.randomUUID(),
        role: "assistant",
        content: data.reply,
        createdAt: new Date().toISOString(),
      };

      setChats((prev) =>
        prev.map((chat) =>
          chat.id === activeChat.id
            ? {
                ...chat,
                messages: [...chat.messages, assistantMessage],
              }
            : chat
        )
      );
    } catch (err) {
      console.error("Chat error:", err);
      const assistantMessage: Message = {
        id: crypto.randomUUID(),
        role: "assistant",
        content:
          "Sorry, something went wrong talking to the backend. Please try again.",
        createdAt: new Date().toISOString(),
      };
      setChats((prev) =>
        prev.map((chat) =>
          chat.id === activeChat.id
            ? {
                ...chat,
                messages: [...chat.messages, assistantMessage],
              }
            : chat
        )
      );
    } finally {
      setIsSending(false);
    }
  };

  return (
    <div className="psc-root">
      {isSidebarOpen && (
        <div
          className="psc-sidebar-backdrop"
          onClick={handleToggleSidebar}
        ></div>
      )}

      {/* Sidebar */}
      <aside
        className={`psc-sidebar ${isSidebarOpen ? "psc-sidebar--open" : ""}`}
      >
        <div className="psc-sidebar-header">
          <span className="psc-logo-mark">𝜋</span>
          <span className="psc-sidebar-title">Conversations</span>
        </div>
        <button className="psc-new-chat-btn" onClick={handleNewChat}>
          + New chat
        </button>
        <div className="psc-chat-list">
          {chats.map((chat) => (
            <button
              key={chat.id}
              className={`psc-chat-list-item ${
                chat.id === activeChat?.id ? "psc-chat-list-item--active" : ""
              }`}
              onClick={() => handleSelectChat(chat.id)}
            >
              <div className="psc-chat-list-title">{chat.title}</div>
              <div className="psc-chat-list-sub">
                {new Date(chat.createdAt).toLocaleString()}
              </div>
            </button>
          ))}
        </div>
      </aside>

      {/* Main shell */}
      <div className="psc-shell">
        {/* Header */}
        <header className="psc-header">
          <div className="psc-header-left">
            <button
              className="psc-icon-btn"
              onClick={handleToggleSidebar}
              aria-label="Toggle chat history"
            >
              <span className="psc-icon-line" />
              <span className="psc-icon-line" />
              <span className="psc-icon-line" />
            </button>
            <div className="psc-brand">
              <div className="psc-brand-mark">
                <span className="psc-brand-glow" />
                <span className="psc-brand-letter">P</span>
              </div>
              <div className="psc-brand-text">
                <span className="psc-brand-title">
                  Product Sentiment Cloud
                </span>
                <span className="psc-brand-subtitle">
                  Deep product insight from Reddit reviews
                </span>
              </div>
            </div>
          </div>
          <div className="psc-header-right">
            <button className="psc-pill-btn">DeepThink</button>
            <button className="psc-pill-btn psc-pill-btn--ghost">Search</button>
          </div>
        </header>

        {/* Chat panel */}
        <main className="psc-main">
          <div className="psc-chat-card">
            <div className="psc-chat-scroll">
              {activeChat?.messages.map((msg) => (
                <div
                  key={msg.id}
                  className={`psc-message psc-message--${msg.role}`}
                >
                  <div className="psc-message-bubble">{msg.content}</div>
                </div>
              ))}
              {!activeChat && (
                <div className="psc-empty-state">
                  Start a new conversation to begin.
                </div>
              )}
            </div>

            {/* Input */}
            <form className="psc-input-row" onSubmit={handleSend}>
              <input
                className="psc-input"
                placeholder="Ask about your products or Reddit reviews…"
                value={input}
                onChange={(e) => setInput(e.target.value)}
              />
              <button
                type="submit"
                className="psc-send-btn"
                disabled={!input.trim() || isSending}
              >
                {isSending ? (
                  <span className="psc-spinner" />
                ) : (
                  <span className="psc-send-arrow">↑</span>
                )}
              </button>
            </form>
          </div>
        </main>
      </div>
    </div>
  );
};

export default App;
