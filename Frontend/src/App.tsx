import React, { useEffect, useState } from "react";
import "./App.css";
import {
  PieChart,
  Pie,
  Cell,
  Tooltip as RechartsTooltip,
  ResponsiveContainer,
  LineChart,
  Line,
  CartesianGrid,
  XAxis,
  YAxis,
  BarChart,
  Bar,
} from "recharts";

// --- Types matching your Backend Schema ---
type Role = "user" | "assistant";
type ViewMode = "dashboard" | "chat";

interface Message {
  id: string;
  role: Role;
  content: string;
  created_at: string;
  // NEW: optional insights payload from the backend
  product_summary?: ProductSummary | null;
}

interface ChatSessionSummary {
  id: string;
  title: string;
  updated_at: string;
}

interface Product {
  id: number;
  name: string;
}

interface SentimentDistribution {
  positive: number;
  neutral: number;
  negative: number;
  unknown: number;
}

interface ComplaintCounts {
  breakouts: number;
  irritation: number;
  smell: number;
  texture: number;
  packaging: number;
  price: number;
  other: number;
}

interface CommentExample {
  comment_id: number;
  body: string;
  sentiment: string;
  complaint_category: string | null;
  confidence: number | null;
  created_at: string | null;
}

interface SentimentExamples {
  positive: CommentExample[];
  neutral: CommentExample[];
  negative: CommentExample[];
}

interface ProductSummary {
  product_id: number;
  product_name: string;
  total_reviews: number;
  sentiment_distribution: SentimentDistribution;
  complaint_counts: ComplaintCounts;
  avg_confidence: number | null;
  recent_examples: SentimentExamples;
}

interface SentimentOverTimePoint {
  date: string;
  positive: number;
  neutral: number;
  negative: number;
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
  const [isAssistantTyping, setIsAssistantTyping] = useState(false);
  const [currentView, setCurrentView] = useState<ViewMode>("chat");
  const [products, setProducts] = useState<Product[]>([]);
  const [selectedProduct, setSelectedProduct] = useState<number | null>(null);
  const [productSummary, setProductSummary] = useState<ProductSummary | null>(null);
  const [isLoadingSummary, setIsLoadingSummary] = useState(false);
  const [sentimentOverTime, setSentimentOverTime] = useState<SentimentOverTimePoint[]>([]);
  const [isLoadingTimeSeries, setIsLoadingTimeSeries] = useState(false);
  const [comparisonProduct, setComparisonProduct] = useState<Product | null>(null);
  const [comparisonSummary, setComparisonSummary] = useState<ProductSummary | null>(null);

  // 1. Load Session List on Mount
  useEffect(() => {
    fetchSessions();
    fetchProducts();
  }, []);

  // 2. Load Messages when Active Session Changes
  useEffect(() => {
    if (!activeSessionId) {
      setMessages([]);
      return;
    }
    fetchMessages(activeSessionId);
  }, [activeSessionId]);

  // 3. Load Product Summary when Selected Product Changes
  useEffect(() => {
    if (!selectedProduct) {
      setProductSummary(null);
      setSentimentOverTime([]);
      return;
    }
    fetchProductSummary(selectedProduct);
    fetchSentimentOverTime(selectedProduct);
  }, [selectedProduct]);

  // 4. Set Random Comparison Product when Summary Loads
  useEffect(() => {
    if (!productSummary || products.length === 0) {
      setComparisonProduct(null);
      setComparisonSummary(null);
      return;
    }
    // Get a random product that's not the current one
    const otherProducts = products.filter((p) => p.id !== selectedProduct);
    if (otherProducts.length > 0) {
      const randomProduct = otherProducts[Math.floor(Math.random() * otherProducts.length)];
      setComparisonProduct(randomProduct);
      
      // Fetch the comparison product summary
      (async () => {
        try {
          const res = await fetch(`${API_URL}/products/${randomProduct.id}/summary`);
          if (res.ok) {
            const data = await res.json();
            setComparisonSummary(data);
          }
        } catch (err) {
          console.error("Failed to load comparison summary", err);
        }
      })();
    }
  }, [productSummary, products, selectedProduct]);

  // --- API Functions ---

  const fetchProducts = async () => {
    try {
      const res = await fetch(`${API_URL}/products`);
      if (res.ok) {
        const data = await res.json();
        setProducts(data);
      }
    } catch (err) {
      console.error("Failed to load products", err);
    }
  };

  const fetchProductSummary = async (productId: number) => {
    setIsLoadingSummary(true);
    try {
      const res = await fetch(`${API_URL}/products/${productId}/summary`);
      if (res.ok) {
        const data = await res.json();
        setProductSummary(data);
      }
    } catch (err) {
      console.error("Failed to load product summary", err);
    } finally {
      setIsLoadingSummary(false);
    }
  };

  const fetchSentimentOverTime = async (productId: number) => {
    setIsLoadingTimeSeries(true);
    try {
      const res = await fetch(`${API_URL}/products/${productId}/sentiment_over_time`);
      if (!res.ok) {
        console.error("Time series endpoint error", await res.text());
        setSentimentOverTime([]);
        return;
      }
      const data: SentimentOverTimePoint[] = await res.json();
      setSentimentOverTime(data);
    } catch (err) {
      console.error("Failed to load sentiment over time", err);
      setSentimentOverTime([]);
    } finally {
      setIsLoadingTimeSeries(false);
    }
  };

  const fetchSessions = async () => {
    try {
      const res = await fetch(`${API_URL}/chat/sessions`);
      if (res.ok) {
        const data = await res.json();
        setSessions(data);
        // DO NOT auto-select a session - let user choose or start fresh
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
      // Create session with default title - will be updated after first message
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
    setIsAssistantTyping(true);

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

      const data = await res.json(); // { reply, session_id, message_id, product_summary? }

      const assistantMsg: Message = {
        id: data.message_id,
        role: "assistant",
        content: data.reply,
        created_at: new Date().toISOString(),
        product_summary: data.product_summary ?? null, // NEW
      };

      // Generate a contextual title based on the first user message
      const session = sessions.find((s) => s.id === currentSessionId);
      if (session && session.title === "New Chat") {
        try {
          const titleRes = await fetch(`${API_URL}/chat/generate-title`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({}),
          });
          if (titleRes.ok) {
            const titleData = await titleRes.json();
            const newTitle = titleData.title || "New Chat";
            
            // Save the new title to the backend
            const updateRes = await fetch(`${API_URL}/chat/sessions/${currentSessionId}/title?title=${encodeURIComponent(newTitle)}`, {
              method: "PATCH",
              headers: { "Content-Type": "application/json" },
            });
            
            if (updateRes.ok) {
              // Update local state with the new title
              setSessions((prev) =>
                prev.map((s) => (s.id === currentSessionId ? { ...s, title: newTitle } : s))
              );
            }
          }
        } catch (err) {
          console.error("[TITLE] Failed to generate or update title", err);
          // Silently fail - keep "New Chat" title
        }
      }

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
      setIsAssistantTyping(false);
    }
  };

  // --- Derived values for dashboard ---
  
  const totalReviews = productSummary?.total_reviews ?? 0;

  const avgConfidenceDisplay =
    productSummary?.avg_confidence != null
      ? `${(productSummary.avg_confidence * 100).toFixed(1)}%`
      : "N/A";

  const topSentiment = (() => {
    if (!productSummary) return "N/A";
    const { positive, neutral, negative } = productSummary.sentiment_distribution;
    const entries: [string, number][] = [
      ["Positive", positive],
      ["Neutral", neutral],
      ["Negative", negative],
    ];
    const best = entries.reduce((max, cur) =>
      cur[1] > max[1] ? cur : max
    );
    if (best[1] === 0) return "N/A";
    return best[0];
  })();

  const topComplaint = (() => {
    if (!productSummary) return "N/A";
    const entries = Object.entries(productSummary.complaint_counts) as [
      keyof ComplaintCounts,
      number
    ][];
    const filtered = entries.filter(([key, value]) => key !== "other" && value > 0);
    if (filtered.length === 0) return "N/A";
    const best = filtered.reduce((max, cur) =>
      cur[1] > max[1] ? cur : max
    );
    return best[0].charAt(0).toUpperCase() + best[0].slice(1);
  })();

  // Chart data
  const sentimentChartData =
    productSummary && productSummary.total_reviews > 0
      ? [
          { name: "Positive", value: productSummary.sentiment_distribution.positive },
          { name: "Neutral", value: productSummary.sentiment_distribution.neutral },
          { name: "Negative", value: productSummary.sentiment_distribution.negative },
        ]
      : [];

  const complaintChartData =
    productSummary && productSummary.total_reviews > 0
      ? (Object.entries(productSummary.complaint_counts) as [
          keyof ComplaintCounts,
          number
        ][])
          .filter(([key, value]) => key !== "other" && value > 0)
          .map(([key, value]) => ({
            name: key.charAt(0).toUpperCase() + key.slice(1),
            value,
          }))
      : [];

  const sentimentOverTimeChartData = sentimentOverTime.map((point) => ({
    date: point.date,
    positive: point.positive,
    neutral: point.neutral,
    negative: point.negative,
  }));

  const SENTIMENT_COLORS = ["#22c55e", "#e5e7eb", "#f97373"];
  const COMPLAINT_COLOR = "#38bdf8";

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
          <div className="psc-logo-mark">
            <svg viewBox="0 0 40 40" xmlns="http://www.w3.org/2000/svg">
              <path d="M 6 18 Q 12 12 16 18 T 26 18" stroke="#DFD0B8" strokeWidth="1.5" fill="none" strokeLinecap="round" />
              <rect x="6" y="22" width="2" height="6" fill="#DFD0B8" rx="1" />
              <rect x="10" y="20" width="2" height="8" fill="#948979" rx="1" />
              <rect x="14" y="21" width="2" height="7" fill="#DFD0B8" rx="1" />
              <rect x="18" y="19" width="2" height="9" fill="#948979" rx="1" />
              <rect x="22" y="20" width="2" height="8" fill="#DFD0B8" rx="1" />
            </svg>
          </div>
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
              ☰
            </button>
            <div className="psc-brand">
              <div className="psc-brand-mark">
                <span className="psc-brand-glow" />
                <svg className="psc-brand-icon" viewBox="0 0 40 40" xmlns="http://www.w3.org/2000/svg">
                  <path d="M 8 20 Q 15 12 20 20 T 32 20" stroke="#DFD0B8" strokeWidth="2" fill="none" strokeLinecap="round" />
                  <rect x="8" y="26" width="3" height="8" fill="#DFD0B8" rx="1" />
                  <rect x="13" y="23" width="3" height="11" fill="#948979" rx="1" />
                  <rect x="18" y="25" width="3" height="9" fill="#DFD0B8" rx="1" />
                  <rect x="23" y="22" width="3" height="12" fill="#948979" rx="1" />
                  <rect x="28" y="24" width="3" height="10" fill="#DFD0B8" rx="1" />
                </svg>
              </div>
              <div className="psc-brand-text">
                <span className="psc-brand-title">
                  Agentic Product Insights
                </span>
                <span className="psc-brand-subtitle">
                  Deep product insight from Reddit reviews
                </span>
              </div>
            </div>
          </div>
          <div className="psc-header-right">
            <div className="psc-view-toggle">
              <button
                className={`psc-view-btn ${currentView === "dashboard" ? "psc-view-btn--active" : ""}`}
                onClick={() => setCurrentView("dashboard")}
              >
                Dashboard
              </button>
              <button
                className={`psc-view-btn ${currentView === "chat" ? "psc-view-btn--active" : ""}`}
                onClick={() => setCurrentView("chat")}
              >
                AI Chat
              </button>
              <div className={`psc-view-indicator ${
                currentView === "dashboard" 
                  ? "psc-view-indicator--dashboard" 
                  : "psc-view-indicator--chat"
              }`} />
            </div>
          </div>
        </header>

        {/* Main content - conditional rendering */}
        {currentView === "chat" ? (
          // Chat panel
          <main className="psc-main">
            <div className="psc-chat-card">
              <div className="psc-chat-scroll">
                {!activeSessionId ? (
                  // Homescreen when no session selected
                  <div className="psc-chat-homescreen">
                    <div className="psc-homescreen-content">
                      <h1 className="psc-homescreen-title">Welcome to Product Insights</h1>
                      <p className="psc-homescreen-subtitle">Deep product sentiment analysis powered by AI</p>
                      
                      <div className="psc-homescreen-spacer" />
                      
                      <div className="psc-homescreen-examples">
                        <p className="psc-homescreen-label">Try asking:</p>
                        {products.length > 0 ? (
                          <>
                            <button 
                              className="psc-homescreen-example"
                              onClick={() => {
                                setInput(`Do we have analysis for ${products[0].name}?`);
                              }}
                            >
                              Do we have analysis for {products[0].name}?
                            </button>
                            {products.length > 1 && (
                              <button 
                                className="psc-homescreen-example"
                                onClick={() => {
                                  setInput(`What are the top complaints about ${products[1].name}?`);
                                }}
                              >
                                What are the top complaints about {products[1].name}?
                              </button>
                            )}
                            <button 
                              className="psc-homescreen-example"
                              onClick={() => {
                                setInput(`Show me the sentiment visualization for ${products[0].name}`);
                              }}
                            >
                              Show me the sentiment visualization for {products[0].name}
                            </button>
                          </>
                        ) : (
                          <p className="psc-homescreen-label" style={{color: '#948979'}}>
                            Loading available products...
                          </p>
                        )}
                      </div>
                    </div>
                  </div>
                ) : (
                  <>
                    {isLoadingHistory && <div className="psc-empty-state">Loading history...</div>}
                    
                    {!isLoadingHistory && messages.length === 0 && (
                      <div className="psc-empty-state">
                        Start a new conversation to begin.
                      </div>
                    )}
                  </>
                )}

                {messages.map((msg) => (
                  <div
                    key={msg.id}
                    className={`psc-message psc-message--${msg.role}`}
                  >
                    <div className="psc-message-bubble">
                      <div className="psc-message-content">{msg.content}</div>

                      {/* Insights charts section - inside the message bubble */}
                      {msg.role === "assistant" && msg.product_summary && (
                        <div className="psc-chat-insights">
                          <h4 className="psc-chat-insights-title">
                            Insights for {msg.product_summary.product_name}
                          </h4>

                          <div className="psc-chat-insights-grid">
                          {/* Sentiment distribution pie chart */}
                          <div className="psc-chat-chart-box">
                            <h5 className="psc-chat-chart-title">Sentiment Distribution</h5>
                            <ResponsiveContainer width="100%" height={200}>
                              <PieChart>
                                <Pie
                                  data={[
                                    { name: "Positive", value: msg.product_summary.sentiment_distribution.positive, fill: "#22c55e" },
                                    { name: "Neutral", value: msg.product_summary.sentiment_distribution.neutral, fill: "#9ca3af" },
                                    { name: "Negative", value: msg.product_summary.sentiment_distribution.negative, fill: "#f97373" },
                                  ]}
                                  cx="50%"
                                  cy="50%"
                                  labelLine={false}
                                  label={({ value }) => (
                                    <text x="0" y="0" fill="white" textAnchor="middle" dominantBaseline="middle" fontSize="12">
                                      {value}
                                    </text>
                                  )}
                                  outerRadius={60}
                                >
                                  {[
                                    { name: "Positive", value: msg.product_summary.sentiment_distribution.positive, fill: "#22c55e" },
                                    { name: "Neutral", value: msg.product_summary.sentiment_distribution.neutral, fill: "#9ca3af" },
                                    { name: "Negative", value: msg.product_summary.sentiment_distribution.negative, fill: "#f97373" },
                                  ].map((entry, index) => (
                                    <Cell key={`cell-${index}`} fill={entry.fill} />
                                  ))}
                                </Pie>
                                <RechartsTooltip />
                              </PieChart>
                            </ResponsiveContainer>
                          </div>

                          {/* Top complaint categories bar chart */}
                          <div className="psc-chat-chart-box">
                            <h5 className="psc-chat-chart-title">Top Complaint Categories</h5>
                            <ResponsiveContainer width="100%" height={200}>
                              <BarChart
                                data={Object.entries(msg.product_summary.complaint_counts)
                                  .filter(([key]) => key !== "other")
                                  .map(([name, count]) => ({
                                    name: name.charAt(0).toUpperCase() + name.slice(1),
                                    count: typeof count === "number" ? count : 0,
                                  }))
                                  .sort((a, b) => (b.count as number) - (a.count as number))
                                  .slice(0, 5)}
                              >
                                <CartesianGrid strokeDasharray="3 3" stroke="#333" />
                                <XAxis
                                  dataKey="name"
                                  tick={{ fontSize: 11, fill: "#948979" }}
                                  angle={-45}
                                  textAnchor="end"
                                  height={80}
                                />
                                <YAxis tick={{ fontSize: 11, fill: "#948979" }} />
                                <RechartsTooltip />
                                <Bar dataKey="count" fill="#38bdf8" />
                              </BarChart>
                            </ResponsiveContainer>
                          </div>
                        </div>

                        {/* Recent reviews section */}
                        <div className="psc-chat-recent-reviews">
                          <h5 className="psc-chat-chart-title">Recent Examples</h5>
                          <div className="psc-chat-reviews-grid">
                            {msg.product_summary.recent_examples.positive
                              .slice(0, 1)
                              .map((ex: CommentExample, idx: number) => (
                                <div key={idx} className="psc-chat-review-card">
                                  <div className="psc-chat-review-header" style={{ borderColor: "#22c55e" }}>
                                    ✓ Positive
                                  </div>
                                  <div className="psc-chat-review-text">{ex.body}</div>
                                </div>
                              ))}
                            {msg.product_summary.recent_examples.neutral
                              .slice(0, 1)
                              .map((ex: CommentExample, idx: number) => (
                                <div key={idx} className="psc-chat-review-card">
                                  <div className="psc-chat-review-header" style={{ borderColor: "#9ca3af" }}>
                                    – Neutral
                                  </div>
                                  <div className="psc-chat-review-text">{ex.body}</div>
                                </div>
                              ))}
                            {msg.product_summary.recent_examples.negative
                              .slice(0, 1)
                              .map((ex: CommentExample, idx: number) => (
                                <div key={idx} className="psc-chat-review-card">
                                  <div className="psc-chat-review-header" style={{ borderColor: "#f97373" }}>
                                    ✗ Negative
                                  </div>
                                  <div className="psc-chat-review-text">{ex.body}</div>
                                </div>
                              ))}
                          </div>
                        </div>
                      </div>
                      )}
                    </div>
                  </div>
                ))}

                {isAssistantTyping && (
                  <div
                    key="typing"
                    className={`psc-message psc-message--assistant`}
                  >
                    <div className="psc-message-bubble psc-message-bubble--typing">
                      <div className="psc-typing-dots">
                        <span></span><span></span><span></span>
                      </div>
                    </div>
                  </div>
                )}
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
        ) : (
          // Dashboard panel
          <main className="psc-main">
            <div className="psc-dashboard-container">
              {!selectedProduct ? (
                <>
                  {/* Top: Textual Insights */}
                  <div className="psc-dashboard-section psc-dashboard-insights">
                    <h3>Select a Product to View Analytics</h3>
                    <div className="psc-insights-grid">
                      <div className="psc-insight-card">
                        <div className="psc-insight-label">Total Products</div>
                        <div className="psc-insight-value">{products.length}</div>
                      </div>
                      <div className="psc-insight-card">
                        <div className="psc-insight-label">Status</div>
                        <div className="psc-insight-value">Ready</div>
                      </div>
                    </div>
                  </div>

                  {/* Middle: Product Grid */}
                  <div className="psc-dashboard-section psc-dashboard-products">
                    <h3>Your Products</h3>
                    <div className="psc-product-grid">
                      {products.length === 0 ? (
                        <div className="psc-empty-state">No products found</div>
                      ) : (
                        products.map((product) => (
                          <button
                            key={product.id}
                            className={`psc-product-card ${selectedProduct === product.id ? "psc-product-card--active" : ""}`}
                            onClick={() => setSelectedProduct(product.id)}
                          >
                            <div className="psc-product-icon">📦</div>
                            <div className="psc-product-name">{product.name}</div>
                          </button>
                        ))
                      )}
                    </div>

                    {/* Search Bar */}
                    <div className="psc-search-wrapper">
                      <input
                        type="text"
                        className="psc-search-bar"
                        placeholder="Search products..."
                      />
                      <span className="psc-search-icon">🔍</span>
                    </div>
                  </div>
                </>
              ) : (
                <>
                  {/* Back button and product title */}
                  <div className="psc-dashboard-header">
                    <button
                      className="psc-back-btn"
                      onClick={() => {
                        setSelectedProduct(null);
                        setProductSummary(null);
                      }}
                    >
                      ← Back to Products
                    </button>
                    <h2>{productSummary?.product_name || "Loading..."}</h2>
                  </div>

                  {/* Top: Insights from Real Data */}
                  {isLoadingSummary ? (
                    <div className="psc-empty-state">Loading product insights...</div>
                  ) : productSummary ? (
                    <>
                      <div className="psc-dashboard-section psc-dashboard-insights">
                        <h3>Product Insights</h3>
                        <div className="psc-insights-grid">
                          <div className="psc-insight-card">
                            <div className="psc-insight-label">Selected Product</div>
                            <div className="psc-insight-value">
                              {selectedProduct != null
                                ? products.find((p) => p.id === selectedProduct)?.name ?? "—"
                                : "None"}
                            </div>
                          </div>
                          <div className="psc-insight-card">
                            <div className="psc-insight-label">Total Reviews (analyzed)</div>
                            <div className="psc-insight-value">{totalReviews}</div>
                          </div>
                          <div className="psc-insight-card">
                            <div className="psc-insight-label">Avg LLM Confidence</div>
                            <div className="psc-insight-value">{avgConfidenceDisplay}</div>
                          </div>
                          <div className="psc-insight-card">
                            <div className="psc-insight-label">Top Sentiment / Complaint</div>
                            <div className="psc-insight-value">
                              {topSentiment} {topComplaint !== "N/A" ? `· ${topComplaint}` : ""}
                            </div>
                          </div>
                        </div>
                      </div>

                      {/* Bottom: Real Charts */}
                      <div className="psc-dashboard-section psc-dashboard-charts">
                        <h3>Analytics</h3>
                        <div className="psc-charts-grid">
                          <div className="psc-chart-placeholder">
                            <div className="psc-chart-label">Sentiment Distribution</div>
                            {isLoadingSummary ? (
                              <div>Loading summary…</div>
                            ) : !productSummary || productSummary.total_reviews === 0 ? (
                              <div>No analyzed reviews yet.</div>
                            ) : (
                              <ResponsiveContainer width="100%" height={220}>
                                <PieChart>
                                  <RechartsTooltip />
                                  <Pie
                                    data={sentimentChartData}
                                    dataKey="value"
                                    nameKey="name"
                                    innerRadius={40}
                                    outerRadius={80}
                                    paddingAngle={3}
                                    label={({ name, value }) => `${name}: ${value}`}
                                  >
                                    {sentimentChartData.map((_, index) => (
                                      <Cell key={`cell-${index}`} fill={SENTIMENT_COLORS[index % SENTIMENT_COLORS.length]} />
                                    ))}
                                  </Pie>
                                </PieChart>
                              </ResponsiveContainer>
                            )}
                          </div>

                          <div className="psc-chart-placeholder">
                            <div className="psc-chart-label">Reviews Over Time</div>
                            {isLoadingTimeSeries ? (
                              <div>Loading time series…</div>
                            ) : sentimentOverTimeChartData.length === 0 ? (
                              <div>No time series data yet.</div>
                            ) : (
                              <ResponsiveContainer width="100%" height={220}>
                                <LineChart data={sentimentOverTimeChartData}>
                                  <CartesianGrid strokeDasharray="3 3" opacity={0.3} />
                                  <XAxis dataKey="date" />
                                  <YAxis allowDecimals={false} />
                                  <RechartsTooltip />
                                  <Line
                                    type="monotone"
                                    dataKey="positive"
                                    stroke="#22c55e"
                                    strokeWidth={2}
                                    dot={false}
                                  />
                                  <Line
                                    type="monotone"
                                    dataKey="neutral"
                                    stroke="#9ca3af"
                                    strokeWidth={2}
                                    dot={false}
                                  />
                                  <Line
                                    type="monotone"
                                    dataKey="negative"
                                    stroke="#f97373"
                                    strokeWidth={2}
                                    dot={false}
                                  />
                                </LineChart>
                              </ResponsiveContainer>
                            )}
                          </div>
                        </div>

                        {/* Complaint Categories Chart */}
                        {productSummary && productSummary.total_reviews > 0 && (
                          <div className="psc-dashboard-section">
                            <h3>Top Complaint Categories</h3>
                            <div className="psc-chart-placeholder">
                              {isLoadingSummary ? (
                                <div>Loading complaints…</div>
                              ) : complaintChartData.length === 0 ? (
                                <div>No clear complaint categories detected.</div>
                              ) : (
                                <ResponsiveContainer width="100%" height={220}>
                                  <BarChart data={complaintChartData}>
                                    <XAxis dataKey="name" />
                                    <YAxis allowDecimals={false} />
                                    <RechartsTooltip />
                                    <Bar dataKey="value" fill={COMPLAINT_COLOR} radius={[4, 4, 0, 0]} />
                                  </BarChart>
                                </ResponsiveContainer>
                              )}
                            </div>
                          </div>
                        )}

                        {/* Recent Reviews / Comments Section */}
                        {productSummary && (
                          <div className="psc-dashboard-section psc-reviews-section">
                            <h3>Recent Reviews</h3>
                            <div className="psc-reviews-grid">
                              {productSummary.recent_examples.positive.length > 0 && (
                                <div className="psc-review-group">
                                  <div className="psc-review-sentiment-header psc-positive">Positive</div>
                                  <div className="psc-review-list">
                                    {productSummary.recent_examples.positive.slice(0, 2).map((comment) => (
                                      <div key={comment.comment_id} className="psc-review-card">
                                        <div className="psc-review-body">{comment.body}</div>
                                        {comment.confidence != null && (
                                          <div className="psc-review-confidence">
                                            Confidence: {(comment.confidence * 100).toFixed(0)}%
                                          </div>
                                        )}
                                      </div>
                                    ))}
                                  </div>
                                </div>
                              )}

                              {productSummary.recent_examples.neutral.length > 0 && (
                                <div className="psc-review-group">
                                  <div className="psc-review-sentiment-header psc-neutral">Neutral</div>
                                  <div className="psc-review-list">
                                    {productSummary.recent_examples.neutral.slice(0, 2).map((comment) => (
                                      <div key={comment.comment_id} className="psc-review-card">
                                        <div className="psc-review-body">{comment.body}</div>
                                        {comment.confidence != null && (
                                          <div className="psc-review-confidence">
                                            Confidence: {(comment.confidence * 100).toFixed(0)}%
                                          </div>
                                        )}
                                      </div>
                                    ))}
                                  </div>
                                </div>
                              )}

                              {productSummary.recent_examples.negative.length > 0 && (
                                <div className="psc-review-group">
                                  <div className="psc-review-sentiment-header psc-negative">Negative</div>
                                  <div className="psc-review-list">
                                    {productSummary.recent_examples.negative.slice(0, 2).map((comment) => (
                                      <div key={comment.comment_id} className="psc-review-card">
                                        <div className="psc-review-body">{comment.body}</div>
                                        {comment.confidence != null && (
                                          <div className="psc-review-confidence">
                                            Confidence: {(comment.confidence * 100).toFixed(0)}%
                                          </div>
                                        )}
                                      </div>
                                    ))}
                                  </div>
                                </div>
                              )}
                            </div>
                          </div>
                        )}

                        {/* Comparison Section */}
                        {productSummary && (
                          <div className="psc-comparison-box">
                            <div className="psc-comparison-header">
                              <h3>Product Comparison</h3>
                            </div>
                            <div className="psc-comparison-row">
                              <div className="psc-comparison-product">
                                <div className="psc-comparison-product-name">Current: {productSummary.product_name}</div>
                                <div className="psc-comparison-stats">
                                  <span className="psc-comparison-stat">{totalReviews} reviews</span>
                                  <span className="psc-comparison-stat">{avgConfidenceDisplay} confidence</span>
                                  <span className="psc-comparison-stat">{topSentiment}</span>
                                </div>
                              </div>
                              <div className="psc-comparison-divider" />
                              {comparisonProduct && (
                                <div className="psc-comparison-product">
                                  <div className="psc-comparison-product-name">Compared: {comparisonProduct.name}</div>
                                  <div className="psc-comparison-stats">
                                    <span className="psc-comparison-stat">{comparisonSummary?.total_reviews ?? 0} reviews</span>
                                    <span className="psc-comparison-stat">
                                      {comparisonSummary?.avg_confidence != null
                                        ? `${(comparisonSummary.avg_confidence * 100).toFixed(1)}%`
                                        : "N/A"}
                                    </span>
                                    <span className="psc-comparison-stat">
                                      {comparisonSummary?.total_reviews && comparisonSummary.total_reviews > 0
                                        ? Object.entries(comparisonSummary.sentiment_distribution ?? {}).reduce(
                                            (max, [sentiment, count]) => (count > max.count ? { sentiment, count } : max),
                                            { sentiment: "N/A", count: 0 }
                                          ).sentiment
                                        : "N/A"}
                                    </span>
                                  </div>
                                </div>
                              )}
                            </div>
                          </div>
                        )}
                      </div>
                    </>
                  ) : (
                    <div className="psc-empty-state">Failed to load product summary</div>
                  )}
                </>
              )}
            </div>
          </main>
        )}
      </div>
    </div>
  );
};

export default App;