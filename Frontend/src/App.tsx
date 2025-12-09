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
type ProductTab = "overview" | "progress";
type DashboardTab = "products" | "sql-viewer";

// SQL Viewer Types
interface TableInfo {
  name: string;
  rowCount: number;
  columns: string[];
}

interface SqlQueryResult {
  columns: string[];
  rows: Record<string, unknown>[];
  rowCount: number;
  executionTime: number;
}

interface Message {
  id: string;
  role: Role;
  content: string;
  created_at: string;
  meta_json?: string | null;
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

interface ProgressScrapeSession {
  id: number;
  started_at: string | null;
  finished_at: string | null;
  data_range_start: string | null;
  data_range_end: string | null;
  time_window: string | null;
  total_posts_fetched: number;
  total_posts_filtered: number;
  status: string | null;
  error_message: string | null;
}

interface ScrapingProgressData {
  total_sessions: number;
  last_session: ProgressScrapeSession | null;
  last_period: { start: string; end: string } | null;
  sessions: ProgressScrapeSession[];
  total_posts: number;
  posts_with_comments: number;
  posts_missing_comments: number;
}

interface AnalysisCounts {
  total_comments: number;
  analyzed: number;
  pending: number;
  failed: number;
}

interface ProgressTopComment {
  id: number;
  body: string;
  score: number;
  created_at: string | null;
  sentiment: string | null;
  complaint_category: string | null;
}

interface AnalysisProgressData {
  product_id: number;
  product_name: string;
  scraping: ScrapingProgressData;
  analysis: AnalysisCounts;
  insights: {
    top_upvoted: ProgressTopComment | null;
    top_positive: ProgressTopComment | null;
    top_negative: ProgressTopComment | null;
  };
}

// --- API Helper ---
const API_URL = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

const MONTH_OPTIONS = [
  { value: 1, label: "Jan" },
  { value: 2, label: "Feb" },
  { value: 3, label: "Mar" },
  { value: 4, label: "Apr" },
  { value: 5, label: "May" },
  { value: 6, label: "Jun" },
  { value: 7, label: "Jul" },
  { value: 8, label: "Aug" },
  { value: 9, label: "Sep" },
  { value: 10, label: "Oct" },
  { value: 11, label: "Nov" },
  { value: 12, label: "Dec" },
];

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
  const [productTab, setProductTab] = useState<ProductTab>("overview");
  const [analysisProgress, setAnalysisProgress] = useState<AnalysisProgressData | null>(null);
  const [isLoadingProgress, setIsLoadingProgress] = useState(false);
  const [progressError, setProgressError] = useState<string | null>(null);
  const [showScrapeForm, setShowScrapeForm] = useState(false);
  const [scrapeMonth, setScrapeMonth] = useState<string>("");
  const [scrapeYear, setScrapeYear] = useState<string>("");
  const [isStartingScrape, setIsStartingScrape] = useState(false);
  const [isRunningBatch, setIsRunningBatch] = useState(false);
  
  // SQL Viewer State
  const [dashboardTab, setDashboardTab] = useState<DashboardTab>("products");
  const [tables, setTables] = useState<TableInfo[]>([]);
  const [selectedTable, setSelectedTable] = useState<string | null>(null);
  const [tableData, setTableData] = useState<SqlQueryResult | null>(null);
  const [sqlQuery, setSqlQuery] = useState<string>("");
  const [queryResult, setQueryResult] = useState<SqlQueryResult | null>(null);
  const [isLoadingTables, setIsLoadingTables] = useState(false);
  const [isExecutingQuery, setIsExecutingQuery] = useState(false);
  const [sqlError, setSqlError] = useState<string | null>(null);
  
  // Natural Language to SQL State
  const [nlQuestion, setNlQuestion] = useState<string>("");
  const [isGeneratingSql, setIsGeneratingSql] = useState(false);
  const [generatedSqlError, setGeneratedSqlError] = useState<string | null>(null);

  // 1. Load Session List on Mount
  useEffect(() => {
    fetchSessions();
    fetchProducts();
  }, []);

  // 2. Load Messages when Active Session Changes
  useEffect(() => {
    console.log("[EFFECT] activeSessionId changed:", activeSessionId);
    if (!activeSessionId) {
      console.log("[EFFECT] No active session, clearing messages");
      setMessages([]);
      return;
    }
    console.log("[EFFECT] Fetching messages for session:", activeSessionId);
    fetchMessages(activeSessionId);
  }, [activeSessionId]);

  // 3a. Refresh products when entering dashboard view
  useEffect(() => {
    if (currentView === "dashboard") {
      fetchProducts();
    }
  }, [currentView]);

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

  useEffect(() => {
    if (!selectedProduct) {
      setAnalysisProgress(null);
      return;
    }
    fetchAnalysisProgress(selectedProduct);
  }, [selectedProduct]);

  useEffect(() => {
    setProductTab("overview");
  }, [selectedProduct]);

  // Load tables when SQL viewer tab is selected
  useEffect(() => {
    if (dashboardTab === "sql-viewer" && tables.length === 0) {
      fetchTables();
    }
  }, [dashboardTab]);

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

  const fetchAnalysisProgress = async (productId: number) => {
    setIsLoadingProgress(true);
    setProgressError(null);
    try {
      const res = await fetch(`${API_URL}/products/${productId}/analysis_progress`);
      if (!res.ok) {
        throw new Error(await res.text());
      }
      const data: AnalysisProgressData = await res.json();
      setAnalysisProgress(data);
    } catch (err) {
      console.error("Failed to load analysis progress", err);
      setAnalysisProgress(null);
      setProgressError("Failed to load analysis progress");
    } finally {
      setIsLoadingProgress(false);
    }
  };

  // --- SQL Viewer Functions ---
  const fetchTables = async () => {
    setIsLoadingTables(true);
    setSqlError(null);
    try {
      const res = await fetch(`${API_URL}/sql/tables`);
      if (res.ok) {
        const data = await res.json();
        setTables(data);
      } else {
        setSqlError("Failed to load tables");
      }
    } catch (err) {
      console.error("Failed to fetch tables", err);
      setSqlError("Failed to load table information");
    } finally {
      setIsLoadingTables(false);
    }
  };

  const fetchTableData = async (tableName: string) => {
    setIsExecutingQuery(true);
    setSqlError(null);
    const startTime = Date.now();
    try {
      const res = await fetch(`${API_URL}/sql/query`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query: `SELECT * FROM ${tableName} ORDER BY id DESC LIMIT 100` }),
      });
      const data = await res.json();
      if (data.error) {
        setSqlError(data.error);
        setTableData(null);
      } else {
        const rows = data.data || data;
        const columns = data.columns || (rows.length > 0 ? Object.keys(rows[0]) : []);
        setTableData({
          columns,
          rows,
          rowCount: rows.length,
          executionTime: Date.now() - startTime,
        });
      }
    } catch (err) {
      console.error("Failed to fetch table data", err);
      setSqlError("Failed to execute query");
    } finally {
      setIsExecutingQuery(false);
    }
  };

  const executeCustomQuery = async () => {
    if (!sqlQuery.trim()) return;
    setIsExecutingQuery(true);
    setSqlError(null);
    const startTime = Date.now();
    try {
      const res = await fetch(`${API_URL}/sql/query`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query: sqlQuery }),
      });
      const data = await res.json();
      if (data.error) {
        setSqlError(data.error);
        setQueryResult(null);
      } else {
        const rows = data.data || data;
        const columns = data.columns || (rows.length > 0 ? Object.keys(rows[0]) : []);
        setQueryResult({
          columns,
          rows,
          rowCount: rows.length,
          executionTime: Date.now() - startTime,
        });
      }
    } catch (err) {
      console.error("Failed to execute query", err);
      setSqlError("Failed to execute query");
    } finally {
      setIsExecutingQuery(false);
    }
  };

  const generateSqlFromQuestion = async () => {
    if (!nlQuestion.trim()) return;
    setIsGeneratingSql(true);
    setGeneratedSqlError(null);
    try {
      const res = await fetch(`${API_URL}/sql/nl-to-sql`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: nlQuestion }),
      });
      const data = await res.json();
      if (data.error) {
        setGeneratedSqlError(data.error);
      } else if (data.generated_sql) {
        // Put the generated SQL in the query editor
        setSqlQuery(data.generated_sql);
        setGeneratedSqlError(null);
      }
    } catch (err) {
      console.error("Failed to generate SQL", err);
      setGeneratedSqlError("Failed to generate SQL query");
    } finally {
      setIsGeneratingSql(false);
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
    console.log(`[FETCH] Loading messages for session: ${sessionId}`);
    setIsLoadingHistory(true);
    try {
      const res = await fetch(`${API_URL}/chat/sessions/${sessionId}`);
      if (res.ok) {
        const data = await res.json();
        console.log(`[FETCH] Received data:`, data);
        // Backend returns { id, title, messages: [...] }
        const normalized: Message[] = (data.messages || []).map((msg: Message) => ({
          ...msg,
          product_summary: msg.product_summary ?? null,
        }));
        console.log(`[FETCH] Normalized ${normalized.length} messages`);
        setMessages(normalized);
        console.log(`[FETCH] State updated with messages`);
      } else {
        console.error(`[FETCH] Response not ok: ${res.status}`);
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

    // Use activeSessionId directly - if null, create session first
    if (!activeSessionId) {
      try {
        const res = await fetch(`${API_URL}/chat/sessions`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ title: "New Chat" }),
        });
        const newSession = await res.json();
        setSessions((prev) => [newSession, ...prev]);
        setActiveSessionId(newSession.id);
        // Exit and let user try again - now activeSessionId is set
        return;
      } catch (err) {
        console.error("Failed to create session", err);
        return;
      }
    }

    const userText = input.trim();
    setInput("");
    setIsSending(true);

    // Optimistically add user message to UI immediately
    const tempUserMsg: Message = {
      id: `temp-${Date.now()}`,
      role: "user",
      content: userText,
      created_at: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, tempUserMsg]);
    
    // Show typing indicator AFTER user message is displayed
    setIsAssistantTyping(true);

    try {
      // Send to backend
      const res = await fetch(`${API_URL}/chat/`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          session_id: activeSessionId,
          message: userText,
        }),
      });

      if (!res.ok) throw new Error("Failed to send");

      // Reload messages from backend to show latest state
      await fetchMessages(activeSessionId);

    } catch (err) {
      console.error("Chat error", err);
    } finally {
      setIsSending(false);
      setIsAssistantTyping(false);
    }
  };  const handleStartScrape = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedProduct) return;
    const monthNumber = Number(scrapeMonth);
    const yearNumber = Number(scrapeYear);
    if (!monthNumber || !yearNumber) {
      setProgressError("Please select month and year");
      return;
    }

    setIsStartingScrape(true);
    setProgressError(null);
    try {
      const res = await fetch(`${API_URL}/products/${selectedProduct}/scrape_sessions`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ month: monthNumber, year: yearNumber }),
      });
      if (!res.ok) {
        throw new Error(await res.text());
      }
      await fetchAnalysisProgress(selectedProduct);
      setShowScrapeForm(false);
      setScrapeMonth("");
      setScrapeYear("");
    } catch (err) {
      console.error("Failed to start scrape session", err);
      setProgressError("Failed to start new scrape session");
    } finally {
      setIsStartingScrape(false);
    }
  };

  const handleRunAnalysisBatch = async () => {
    if (!selectedProduct) return;
    setIsRunningBatch(true);
    setProgressError(null);
    try {
      const res = await fetch(`${API_URL}/products/${selectedProduct}/analysis/batch`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
      });
      if (!res.ok) {
        throw new Error(await res.text());
      }
      await fetchAnalysisProgress(selectedProduct);
    } catch (err) {
      console.error("Failed to run analysis batch", err);
      setProgressError("Failed to run analysis batch");
    } finally {
      setIsRunningBatch(false);
    }
  };

  // --- Derived values for dashboard ---
  
  const totalReviews = productSummary?.total_reviews ?? 0;

  const avgConfidenceDisplay =
    productSummary?.avg_confidence != null
      ? `${(productSummary.avg_confidence * 100).toFixed(1)}%`
      : "N/A";

  const formatDateTime = (iso?: string | null) =>
    iso ? new Date(iso).toLocaleString() : "—";

  const formatDateOnly = (iso?: string | null) =>
    iso ? new Date(iso).toLocaleDateString() : "—";

  const analysisPercentComplete =
    analysisProgress && analysisProgress.analysis.total_comments > 0
      ? Math.round(
          (analysisProgress.analysis.analyzed /
            analysisProgress.analysis.total_comments) *
            100
        )
      : 0;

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
  
  const handleToggleSidebar = () => {
    if (currentView === "chat") {
      setIsSidebarOpen((prev) => !prev);
    }
  };

  return (
    <div className="psc-root">
      {isSidebarOpen && currentView === "chat" && (
        <div className="psc-sidebar-backdrop" onClick={handleToggleSidebar}></div>
      )}

      {/* Sidebar - disabled when in dashboard view */}
      <aside className={`psc-sidebar ${isSidebarOpen ? "psc-sidebar--open" : ""}`} style={currentView === "dashboard" ? { pointerEvents: "none", opacity: 0.5 } : {}}>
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
        <button className="psc-new-chat-btn" onClick={createNewSession} disabled={currentView === "dashboard"}>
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
              disabled={currentView === "dashboard"}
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
              {/* Dashboard Level Tabs */}
              <div className="psc-dashboard-tabs">
                <button
                  className={`psc-dashboard-tab ${dashboardTab === "products" ? "psc-dashboard-tab--active" : ""}`}
                  onClick={() => { setDashboardTab("products"); setSelectedProduct(null); }}
                >
                  <span className="psc-dashboard-tab-icon">📊</span>
                  Products
                </button>
                <button
                  className={`psc-dashboard-tab ${dashboardTab === "sql-viewer" ? "psc-dashboard-tab--active" : ""}`}
                  onClick={() => { setDashboardTab("sql-viewer"); setSelectedProduct(null); }}
                >
                  <span className="psc-dashboard-tab-icon">🗃️</span>
                  SQL Viewer
                </button>
              </div>

              {dashboardTab === "sql-viewer" ? (
                /* SQL Viewer Panel */
                <div className="psc-sql-viewer">
                  <div className="psc-sql-header">
                    <h2>Database Explorer</h2>
                    <p className="psc-sql-subtitle">Browse tables and run read-only queries</p>
                  </div>

                  {/* Table Cards Grid */}
                  <div className="psc-sql-section">
                    <h3>📁 Tables</h3>
                    {isLoadingTables ? (
                      <div className="psc-sql-loading">
                        <span className="psc-spinner"></span>
                        Loading tables...
                      </div>
                    ) : (
                      <div className="psc-table-cards-grid">
                        {tables.map((table) => (
                          <button
                            key={table.name}
                            className={`psc-table-card ${selectedTable === table.name ? "psc-table-card--active" : ""}`}
                            onClick={() => {
                              setSelectedTable(table.name);
                              fetchTableData(table.name);
                              setSqlQuery(`SELECT * FROM ${table.name} LIMIT 100`);
                            }}
                          >
                            <div className="psc-table-card-icon">
                              {table.name === "products" ? "📦" :
                               table.name === "posts" ? "📝" :
                               table.name === "comments" ? "💬" :
                               table.name === "comment_analyses" ? "🧠" :
                               table.name === "scrape_sessions" ? "🔄" :
                               table.name === "chat_sessions" ? "💭" :
                               table.name === "chat_messages" ? "✉️" : "📋"}
                            </div>
                            <div className="psc-table-card-content">
                              <div className="psc-table-card-name">{table.name}</div>
                              <div className="psc-table-card-meta">
                                <span className="psc-table-card-rows">{table.rowCount.toLocaleString()} rows</span>
                                <span className="psc-table-card-cols">{table.columns.length} columns</span>
                              </div>
                            </div>
                            <div className="psc-table-card-arrow">→</div>
                          </button>
                        ))}
                      </div>
                    )}
                  </div>

                  {/* AI SQL Assistant Section */}
                  <div className="psc-sql-section psc-sql-ai-section">
                    <h3>🤖 AI SQL Assistant</h3>
                    <p className="psc-sql-ai-subtitle">Ask questions in plain English and get SQL queries</p>
                    <div className="psc-sql-ai-input-row">
                      <input
                        type="text"
                        className="psc-sql-ai-input"
                        placeholder="e.g., Show me all negative comments about iPhone 15"
                        value={nlQuestion}
                        onChange={(e) => setNlQuestion(e.target.value)}
                        onKeyDown={(e) => {
                          if (e.key === "Enter" && !isGeneratingSql && nlQuestion.trim()) {
                            generateSqlFromQuestion();
                          }
                        }}
                      />
                      <button
                        className="psc-sql-ai-btn"
                        onClick={generateSqlFromQuestion}
                        disabled={isGeneratingSql || !nlQuestion.trim()}
                      >
                        {isGeneratingSql ? (
                          <><span className="psc-spinner"></span> Generating...</>
                        ) : (
                          <>✨ Generate SQL</>
                        )}
                      </button>
                    </div>
                    {generatedSqlError && (
                      <div className="psc-sql-error">
                        <span className="psc-sql-error-icon">⚠️</span>
                        {generatedSqlError}
                      </div>
                    )}
                    <div className="psc-sql-ai-examples">
                      <span className="psc-sql-ai-examples-label">Try:</span>
                      <button onClick={() => setNlQuestion("How many comments are positive vs negative?")}>
                        Sentiment breakdown
                      </button>
                      <button onClick={() => setNlQuestion("Show me the most upvoted posts")}>
                        Top posts
                      </button>
                      <button onClick={() => setNlQuestion("Which products have the most comments?")}>
                        Product activity
                      </button>
                    </div>
                  </div>

                  {/* Custom Query Section */}
                  <div className="psc-sql-section psc-sql-query-section">
                    <h3>⚡ Custom Query</h3>
                    <div className="psc-sql-editor">
                      <textarea
                        className="psc-sql-input"
                        placeholder="SELECT * FROM products LIMIT 10"
                        value={sqlQuery}
                        onChange={(e) => setSqlQuery(e.target.value)}
                        rows={3}
                      />
                      <button
                        className="psc-sql-run-btn"
                        onClick={executeCustomQuery}
                        disabled={isExecutingQuery || !sqlQuery.trim()}
                      >
                        {isExecutingQuery ? (
                          <><span className="psc-spinner"></span> Running...</>
                        ) : (
                          <>▶ Run Query</>
                        )}
                      </button>
                    </div>
                    {sqlError && (
                      <div className="psc-sql-error">
                        <span className="psc-sql-error-icon">⚠️</span>
                        {sqlError}
                      </div>
                    )}
                  </div>

                  {/* Results Table */}
                  {(tableData || queryResult) && (
                    <div className="psc-sql-section psc-sql-results">
                      <div className="psc-sql-results-header">
                        <h3>📋 Results</h3>
                        <div className="psc-sql-results-meta">
                          <span className="psc-sql-results-count">
                            {(queryResult || tableData)?.rowCount} rows
                          </span>
                          <span className="psc-sql-results-time">
                            {(queryResult || tableData)?.executionTime}ms
                          </span>
                        </div>
                      </div>
                      <div className="psc-sql-table-wrapper">
                        <table className="psc-sql-table">
                          <thead>
                            <tr>
                              {(queryResult || tableData)?.columns.map((col) => (
                                <th key={col}>{col}</th>
                              ))}
                            </tr>
                          </thead>
                          <tbody>
                            {(queryResult || tableData)?.rows.slice(0, 50).map((row, idx) => (
                              <tr key={idx}>
                                {(queryResult || tableData)?.columns.map((col) => (
                                  <td key={col}>
                                    {typeof row[col] === "object" 
                                      ? JSON.stringify(row[col]).substring(0, 100) 
                                      : String(row[col] ?? "").substring(0, 100)}
                                    {String(row[col] ?? "").length > 100 && "..."}
                                  </td>
                                ))}
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                      {((queryResult || tableData)?.rowCount ?? 0) > 50 && (
                        <div className="psc-sql-truncated">
                          Showing 50 of {(queryResult || tableData)?.rowCount} rows
                        </div>
                      )}
                    </div>
                  )}
                </div>
              ) : !selectedProduct ? (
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

                  <div className="psc-product-tabs">
                    <button
                      className={`psc-tab ${productTab === "overview" ? "psc-tab--active" : ""}`}
                      onClick={() => setProductTab("overview")}
                    >
                      Overview
                    </button>
                    <button
                      className={`psc-tab ${productTab === "progress" ? "psc-tab--active" : ""}`}
                      onClick={() => setProductTab("progress")}
                    >
                      Analysis Progress
                    </button>
                  </div>

                  {productTab === "overview" ? (
                    /* Top: Insights from Real Data */
                    isLoadingSummary ? (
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
                    )
                  ) : (
                    <div className="psc-progress-view">
                      {isLoadingProgress ? (
                        <div className="psc-empty-state">Loading analysis progress...</div>
                      ) : analysisProgress ? (
                        <>
                          {progressError && (
                            <div className="psc-inline-error">{progressError}</div>
                          )}
                          <div className="psc-progress-row">
                            <section className="psc-progress-card">
                              <div className="psc-progress-card-header">
                                <h3>Data Scraping</h3>
                                <p>{analysisProgress.scraping.total_sessions} total sessions</p>
                              </div>
                              <div className="psc-progress-stats">
                                <p>
                                  Last session: {analysisProgress.scraping.last_session
                                    ? formatDateTime(analysisProgress.scraping.last_session.started_at)
                                    : "Never"}
                                </p>
                                <p>
                                  Last period: {analysisProgress.scraping.last_period
                                    ? `${formatDateOnly(analysisProgress.scraping.last_period.start)} → ${formatDateOnly(analysisProgress.scraping.last_period.end)}`
                                    : "Unknown"}
                                </p>
                                <p>
                                  Posts stored: {analysisProgress.scraping.total_posts} (comments ready: {analysisProgress.scraping.posts_with_comments})
                                </p>
                                <p>
                                  Posts missing comments: {analysisProgress.scraping.posts_missing_comments}
                                </p>
                              </div>
                              {analysisProgress.scraping.posts_missing_comments > 0 && (
                                <div className="psc-inline-warning">
                                  {analysisProgress.scraping.posts_missing_comments} posts still need their comments scraped. Trigger a targeted scrape to fill the gaps.
                                </div>
                              )}
                              <div className="psc-session-list">
                                {analysisProgress.scraping.sessions.length === 0 ? (
                                  <div className="psc-empty-inline">No sessions yet.</div>
                                ) : (
                                  analysisProgress.scraping.sessions.map((session) => (
                                    <div key={session.id} className="psc-session-row">
                                      <div className="psc-session-row-date">
                                        {formatDateOnly(session.started_at)} · {session.time_window || "—"}
                                      </div>
                                      <div className={`psc-session-status psc-session-status--${(session.status || "unknown").toLowerCase()}`}>
                                        {session.status || "unknown"}
                                      </div>
                                      <div className="psc-session-row-count">
                                        {session.total_posts_filtered} posts
                                      </div>
                                    </div>
                                  ))
                                )}
                              </div>
                            </section>

                            <section className="psc-progress-card">
                              <h3>Start New Scrape Session</h3>
                              {!showScrapeForm ? (
                                <button
                                  className="psc-primary-btn"
                                  onClick={() => setShowScrapeForm(true)}
                                >
                                  Start New Scrape Session
                                </button>
                              ) : (
                                <form className="psc-scrape-form" onSubmit={handleStartScrape}>
                                  <label className="psc-scrape-label">Month</label>
                                  <select
                                    value={scrapeMonth}
                                    onChange={(e) => setScrapeMonth(e.target.value)}
                                    disabled={isStartingScrape}
                                  >
                                    <option value="">Select month</option>
                                    {MONTH_OPTIONS.map((option) => (
                                      <option key={option.value} value={option.value}>
                                        {option.label}
                                      </option>
                                    ))}
                                  </select>
                                  <label className="psc-scrape-label">Year</label>
                                  <input
                                    type="number"
                                    min={2010}
                                    max={new Date().getFullYear() + 1}
                                    value={scrapeYear}
                                    onChange={(e) => setScrapeYear(e.target.value)}
                                    disabled={isStartingScrape}
                                  />
                                  <div className="psc-scrape-actions">
                                    <button
                                      type="button"
                                      className="psc-secondary-btn"
                                      onClick={() => {
                                        setShowScrapeForm(false);
                                        setScrapeMonth("");
                                        setScrapeYear("");
                                      }}
                                      disabled={isStartingScrape}
                                    >
                                      Cancel
                                    </button>
                                    <button
                                      type="submit"
                                      className="psc-primary-btn"
                                      disabled={isStartingScrape}
                                    >
                                      {isStartingScrape ? "Starting…" : "Run scrape"}
                                    </button>
                                  </div>
                                </form>
                              )}
                            </section>

                            <section className="psc-progress-card">
                              <div className="psc-progress-card-header">
                                <h3>Analysis Progress</h3>
                                <p>
                                  {analysisProgress.analysis.analyzed} / {analysisProgress.analysis.total_comments} comments
                                </p>
                              </div>
                              <div className="psc-progress-bar">
                                <div
                                  className="psc-progress-bar-fill"
                                  style={{ width: `${analysisPercentComplete}%` }}
                                />
                              </div>
                              <div className="psc-progress-stats">
                                <p>Pending: {analysisProgress.analysis.pending}</p>
                                <p>Failed: {analysisProgress.analysis.failed}</p>
                              </div>
                              <button
                                className="psc-primary-btn"
                                disabled={isRunningBatch || analysisProgress.analysis.pending === 0}
                                onClick={handleRunAnalysisBatch}
                              >
                                {analysisProgress.analysis.pending === 0
                                  ? "All comments analyzed"
                                  : isRunningBatch
                                  ? "Running batch…"
                                  : "Complete full analysis (batch of 10)"}
                              </button>
                            </section>
                          </div>

                          <section className="psc-progress-card psc-progress-card--insights">
                            <h3>Notable Signals</h3>
                            {analysisProgress.insights.top_upvoted ? (
                              <div className="psc-top-comment">
                                <p>
                                  Top upvoted comment ({analysisProgress.insights.top_upvoted.score} upvotes)
                                  {analysisProgress.insights.top_upvoted.sentiment
                                    ? ` · ${analysisProgress.insights.top_upvoted.sentiment}`
                                    : ""}
                                </p>
                                <p className="psc-comment-snippet">
                                  “{analysisProgress.insights.top_upvoted.body}”
                                </p>
                              </div>
                            ) : (
                              <p>No comments yet for this product.</p>
                            )}

                            <div className="psc-top-comment-grid">
                              {analysisProgress.insights.top_positive && (
                                <div>
                                  <p className="psc-comment-label">Top Positive</p>
                                  <p className="psc-comment-snippet">
                                    “{analysisProgress.insights.top_positive.body}”
                                  </p>
                                </div>
                              )}
                              {analysisProgress.insights.top_negative && (
                                <div>
                                  <p className="psc-comment-label">Top Negative</p>
                                  <p className="psc-comment-snippet">
                                    “{analysisProgress.insights.top_negative.body}”
                                  </p>
                                </div>
                              )}
                            </div>
                          </section>
                        </>
                      ) : progressError ? (
                        <div className="psc-empty-state">{progressError}</div>
                      ) : (
                        <div className="psc-empty-state">No progress data yet.</div>
                      )}
                    </div>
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