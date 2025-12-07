import React, { useEffect, useState } from "react";
import "./App.css";

// --- Types matching your Backend Schema ---
type Role = "user" | "assistant";

interface Message {
  id: string;
  role: Role;
  content: string;
  created_at: string;
}

interface ChatSessionSummary {
  id: string;
  title: string;
  updated_at: string;
}

// --- API Helper ---
const API_URL = "http://127.0.0.1:8000";

const App: React.FC = () => {
  // State
  const [sessions, setSessions] = useState<ChatSessionSummary[]>([]);
  const [activeSessionId, setActiveSessionId] = useState<string | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  
  const [input, setInput] = useState("");
  const [isSidebarOpen, setIsSidebarOpen] = useState(false);
  const [isSending, setIsSending] = useState(false);
  const [isLoadingHistory, setIsLoadingHistory] = useState(false);

  // 1. Load Session List on Mount
  useEffect(() => {
    fetchSessions();
  }, []);

  // 2. Load Messages when Active Session Changes
  useEffect(() => {
    if (!activeSessionId) {
      setMessages([]);
      return;
    }
    fetchMessages(activeSessionId);
  }, [activeSessionId]);

  // --- API Functions ---

  const fetchSessions = async () => {
    try {
      const res = await fetch(`${API_URL}/chat/sessions`);
      if (res.ok) {
        const data = await res.json();
        setSessions(data);
        // If we have sessions but none selected, select the most recent
        if (data.length > 0 && !activeSessionId) {
          setActiveSessionId(data[0].id);
        }
      }
    } catch (err) {
      console.error("Failed to load sessions", err);
    }
  };

  const fetchMessages = async (sessionId: string) => {
    setIsLoadingHistory(true);
    try {
      const res = await fetch(`${API_URL}/chat/sessions/${sessionId}`);
      if (res.ok) {
        const data = await res.json();
        // Backend returns { id, title, messages: [...] }
        setMessages(data.messages || []);
      }
    } catch (err) {
      console.error("Failed to load history", err);
    } finally {
      setIsLoadingHistory(false);
    }
  };

  const createNewSession = async () => {
    try {
      const res = await fetch(`${API_URL}/chat/sessions`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ title: "New Chat" }),
      });
      if (res.ok) {
        const newSession = await res.json();
        setSessions((prev) => [newSession, ...prev]);
        setActiveSessionId(newSession.id);
        setMessages([]); // Start empty
        setIsSidebarOpen(false); // Close mobile sidebar if open
      }
    } catch (err) {
      console.error("Failed to create session", err);
    }
  };

  const sendMessage = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim() || isSending) return;

    // If no session exists, create one first
    let currentSessionId = activeSessionId;
    if (!currentSessionId) {
      try {
        const res = await fetch(`${API_URL}/chat/sessions`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ title: "New Chat" }),
        });
        if (res.ok) {
          const newSession = await res.json();
          setSessions((prev) => [newSession, ...prev]);
          setActiveSessionId(newSession.id);
          currentSessionId = newSession.id;
        } else {
          return;
        }
      } catch (err) {
        console.error("Failed to create auto-session", err);
        return;
      }
    }

    const userText = input.trim();
    setInput("");
    setIsSending(true);

    // Optimistic UI update (show user message immediately)
    const tempUserMsg: Message = {
      id: crypto.randomUUID(),
      role: "user",
      content: userText,
      created_at: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, tempUserMsg]);

    try {
      const res = await fetch(`${API_URL}/chat/`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          session_id: currentSessionId,
          message: userText,
        }),
      });

      if (!res.ok) throw new Error("Failed to send");

      const data = await res.json(); // { reply, session_id, message_id }

      const assistantMsg: Message = {
        id: data.message_id,
        role: "assistant",
        content: data.reply,
        created_at: new Date().toISOString(),
      };

      setMessages((prev) => [...prev, assistantMsg]);
      
      // Refresh session list to update timestamps
      fetchSessions(); 

    } catch (err) {
      console.error("Chat error", err);
      const errorMsg: Message = {
        id: crypto.randomUUID(),
        role: "assistant",
        content: "Error: Could not connect to the backend.",
        created_at: new Date().toISOString(),
      };
      setMessages((prev) => [...prev, errorMsg]);
    } finally {
      setIsSending(false);
    }
  };

  // --- Render Helpers ---
  
  const handleToggleSidebar = () => setIsSidebarOpen((prev) => !prev);

  return (
    <div className="psc-root">
      {isSidebarOpen && (
        <div className="psc-sidebar-backdrop" onClick={handleToggleSidebar}></div>
      )}

      {/* Sidebar */}
      <aside className={`psc-sidebar ${isSidebarOpen ? "psc-sidebar--open" : ""}`}>
        <div className="psc-sidebar-header">
          <span className="psc-logo-mark">𝜋</span>
          <span className="psc-sidebar-title">History</span>
        </div>
        <button className="psc-new-chat-btn" onClick={createNewSession}>
          + New chat
        </button>
        <div className="psc-chat-list">
          {sessions.map((sess) => (
            <button
              key={sess.id}
              className={`psc-chat-list-item ${
                sess.id === activeSessionId ? "psc-chat-list-item--active" : ""
              }`}
              onClick={() => {
                setActiveSessionId(sess.id);
                setIsSidebarOpen(false);
              }}
            >
              <div className="psc-chat-list-title">{sess.title || "Untitled Chat"}</div>
              <div className="psc-chat-list-sub">
                {new Date(sess.updated_at).toLocaleDateString()}
              </div>
            </button>
          ))}
        </div>
      </aside>

      {/* Main shell */}
      <div className="psc-shell">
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
              {isLoadingHistory && <div className="psc-empty-state">Loading history...</div>}
              
              {!isLoadingHistory && messages.length === 0 && (
                <div className="psc-empty-state">
                  Start a new conversation to begin.
                </div>
              )}

              {messages.map((msg) => (
                <div
                  key={msg.id}
                  className={`psc-message psc-message--${msg.role}`}
                >
                  <div className="psc-message-bubble">{msg.content}</div>
                </div>
              ))}
            </div>

            {/* Input */}
            <form className="psc-input-row" onSubmit={sendMessage}>
              <input
                className="psc-input"
                placeholder="Ask about your products or Reddit reviews…"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                disabled={isSending}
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