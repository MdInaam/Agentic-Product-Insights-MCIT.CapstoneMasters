# 🤖 AI Agent System

**How the AI agent thinks, decides, and acts.**

---

## 📖 Table of Contents

1. [What is an "Agentic" AI?](#what-is-an-agentic-ai)
2. [The Agent Loop](#the-agent-loop)
3. [Available Tools](#available-tools)
4. [System Prompt Design](#system-prompt-design)
5. [Decision Making Process](#decision-making-process)
6. [Example Workflows](#example-workflows)

---

## What is an "Agentic" AI?

Traditional chatbots respond to messages with pre-programmed answers. Our **agentic AI** is different:

| Traditional Chatbot           | Agentic AI                               |
| ----------------------------- | ---------------------------------------- |
| Responds with static text     | Decides what actions to take             |
| Can't access external systems | Has tools to query databases, scrape web |
| Single-turn responses         | Multi-turn reasoning loops               |
| "I don't have that data"      | "Let me check the database..."           |

### The Key Difference

```
User: "How many comments do we have for Product X?"

Traditional Bot:
  → "I don't have access to that information."

Agentic AI:
  → [Thinks] "I need to query the database"
  → [Calls] run_read_only_sql("SELECT COUNT(*) FROM comments WHERE...")
  → [Gets] Result: 312
  → [Responds] "We have 312 comments for Product X."
```

---

## The Agent Loop

When a message arrives, the agent enters a **reasoning loop** that can run up to 10 turns:

```
┌─────────────────────────────────────────────────────────────────┐
│                        AGENT LOOP                               │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌───────────────────────────────────────────────────────────┐ │
│  │  TURN 1: Receive user message                             │ │
│  │          "Analyze The Ordinary Niacinamide"               │ │
│  └───────────────────────────────────────────────────────────┘ │
│                              │                                  │
│                              ▼                                  │
│  ┌───────────────────────────────────────────────────────────┐ │
│  │  DECIDE: Do I need to call a tool?                        │ │
│  │                                                           │ │
│  │  YES → Output JSON: {"tool": "lookup_product", ...}       │ │
│  │  NO  → Output natural language response                   │ │
│  └───────────────────────────────────────────────────────────┘ │
│                              │                                  │
│                        (if tool call)                          │
│                              ▼                                  │
│  ┌───────────────────────────────────────────────────────────┐ │
│  │  EXECUTE: Run the tool, get result                        │ │
│  │           Result: {"id": 1, "name": "Ordinary..."}        │ │
│  └───────────────────────────────────────────────────────────┘ │
│                              │                                  │
│                              ▼                                  │
│  ┌───────────────────────────────────────────────────────────┐ │
│  │  TURN 2: Add tool result to context, continue loop        │ │
│  │          Agent sees: "Product found with id 1"            │ │
│  │          Decides: "Now I need to check scrape status"     │ │
│  └───────────────────────────────────────────────────────────┘ │
│                              │                                  │
│                              ▼                                  │
│                     (repeat up to 10 turns)                    │
│                              │                                  │
│                              ▼                                  │
│  ┌───────────────────────────────────────────────────────────┐ │
│  │  FINAL: Agent has enough info, responds naturally         │ │
│  │         "I found The Ordinary Niacinamide. We have        │ │
│  │          312 comments, 45% positive sentiment..."         │ │
│  └───────────────────────────────────────────────────────────┘ │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## Available Tools

The agent has **9 specialized tools** at its disposal:

### 📊 Database Tools

| Tool                       | Purpose                | Example                      |
| -------------------------- | ---------------------- | ---------------------------- |
| `run_read_only_sql(query)` | Execute SELECT queries | `"SELECT * FROM products"`   |
| `lookup_product(name)`     | Find product by name   | `"The Ordinary Niacinamide"` |
| `create_product(name)`     | Register new product   | `"iPhone 15 Pro Max"`        |

### 🕷️ Scraping Tools

| Tool                                       | Purpose                   | Example                             |
| ------------------------------------------ | ------------------------- | ----------------------------------- |
| `trigger_scrape(product_id, time_window)`  | Scrape Reddit posts       | `product_id=1, time_window="month"` |
| `check_scrape_status(product_id)`          | Get scraping statistics   | Returns posts count, comments count |
| `scrape_missing_post_comments(product_id)` | Backfill missing comments | For posts that failed comment fetch |

### 🧠 Analysis Tools

| Tool                                       | Purpose                | Example                             |
| ------------------------------------------ | ---------------------- | ----------------------------------- |
| `trigger_analysis(product_id, batch_size)` | Analyze comments batch | `product_id=1, batch_size=10`       |
| `check_analysis_status(product_id)`        | Get analysis progress  | Returns done/pending counts         |
| `get_product_summary(product_id)`          | Get sentiment summary  | Returns % positive/negative/neutral |

---

## System Prompt Design

The agent's behavior is controlled by a **1000+ line system prompt** that includes:

### 1. Identity & Rules

```
YOU ARE THE PRODUCT SENTIMENT AGENT.

GOLDEN RULES:
✓ ALWAYS call a tool when you need current data
✓ NEVER make up numbers from memory
✓ ALWAYS verify before claiming something doesn't exist
✗ NEVER skip tool calls because you did it before
✗ NEVER respond without data when data is needed
```

### 2. Database Schema

```
The database has these tables:
- products (id, name, description, category)
- posts (id, product_id, reddit_id, title, url, upvotes)
- comments (id, post_id, body, comment_analysis_status)
- comment_analyses (id, comment_id, sentiment, complaint_category)
...
```

### 3. Tool Definitions

```
AVAILABLE TOOLS:

1. run_read_only_sql(query: str)
   - Execute a SELECT query
   - Returns: Query results as JSON
   - Use for: Custom data queries

2. lookup_product(name: str)
   - Find a product by name
   - Returns: Product info or "not found"
   - Use for: Checking if product exists
...
```

### 4. Response Format Rules

```
MODE 1 - TOOL EXECUTION:
When you need to call a tool, output ONLY a JSON object:
{"tool": "tool_name", "args": {"param": "value"}}

MODE 2 - NATURAL LANGUAGE:
When you have your answer, output ONLY English sentences.
Never mix JSON and natural language in the same response.
```

### 5. Workflow Playbooks

```
SCRAPE PLAYBOOK:
1. First call check_scrape_status to see what data we have
2. If data is recent (< 24h), explain what we have
3. If scrape is needed, call trigger_scrape
4. After scrape, check if posts need comments
5. If posts_missing_comments > 0, call scrape_missing_post_comments
6. Only offer analysis after all comments are fetched

ANALYSIS PLAYBOOK:
1. First call check_analysis_status
2. If no pending comments, provide summary
3. If pending > 0, ask user if they want to continue
4. Run analysis in batches of 10
5. Provide running progress updates
```

---

## Decision Making Process

### How the Agent Decides What Tool to Use

```
User: "What's the sentiment for CeraVe moisturizer?"
                    │
                    ▼
    ┌───────────────────────────────────────┐
    │  Parse user intent:                   │
    │  - Asking about sentiment             │
    │  - Product: "CeraVe moisturizer"      │
    │  - Need: sentiment data               │
    └───────────────────────────────────────┘
                    │
                    ▼
    ┌───────────────────────────────────────┐
    │  Do I know this product's ID?         │
    │  NO → Call lookup_product first       │
    └───────────────────────────────────────┘
                    │
                    ▼
    {"tool": "lookup_product", "args": {"name": "CeraVe moisturizer"}}
                    │
                    ▼
    ┌───────────────────────────────────────┐
    │  Tool returns: {"id": 5, "name":...}  │
    │  Now I have product_id = 5            │
    └───────────────────────────────────────┘
                    │
                    ▼
    ┌───────────────────────────────────────┐
    │  Do I have sentiment data for this?   │
    │  NOT SURE → Call check_analysis_status│
    └───────────────────────────────────────┘
                    │
                    ▼
    {"tool": "check_analysis_status", "args": {"product_id": 5}}
```

---

## Example Workflows

### 🔍 Example 1: Simple Query

**User:** "How many products do we have?"

```
Turn 1:
  Agent thinks: "I need to count products in the database"
  Agent calls:  {"tool": "run_read_only_sql",
                 "args": {"query": "SELECT COUNT(*) as count FROM products"}}
  Tool returns: {"count": 12}

Turn 2:
  Agent thinks: "I have the answer now"
  Agent responds: "We currently have 12 products in the database."
```

### 🕷️ Example 2: Full Analysis Pipeline

**User:** "Analyze skincare products from The Ordinary"

```
Turn 1:
  Agent calls: lookup_product("The Ordinary skincare")
  Result: Not found

Turn 2:
  Agent calls: create_product("The Ordinary Skincare Products")
  Result: {"id": 15, "name": "The Ordinary Skincare Products"}

Turn 3:
  Agent calls: trigger_scrape(product_id=15, time_window="month")
  Result: {"posts_found": 78, "comments_found": 456}

Turn 4:
  Agent calls: check_scrape_status(product_id=15)
  Result: {"posts_missing_comments": 12}

Turn 5:
  Agent calls: scrape_missing_post_comments(product_id=15)
  Result: {"new_comments": 89}

Turn 6:
  Agent responds: "I've created 'The Ordinary Skincare Products' and
                   scraped 78 posts with 545 comments from Reddit.
                   Would you like me to start the sentiment analysis?"

User: "Yes"

Turn 7:
  Agent calls: trigger_analysis(product_id=15, batch_size=10)
  Result: {"analyzed": 10, "positive": 7, "negative": 2, "neutral": 1}

Turn 8:
  Agent responds: "Analyzed 10/545 comments so far. 70% positive.
                   Continue with the next batch?"
```

---

## Temperature & Model Settings

| Setting         | Value                   | Purpose                                    |
| --------------- | ----------------------- | ------------------------------------------ |
| **Temperature** | 0.6                     | Balance between creativity and consistency |
| **Max Tokens**  | 1024                    | Response length limit                      |
| **Max Turns**   | 10                      | Prevent infinite loops                     |
| **Model**       | GPT-4o-mini or Qwen 2.5 | Configurable via environment               |

---

**[← Back to Tech Stack](./Tech-Stack.md)** | **[Next: Azure Infrastructure →](./Azure-Infrastructure.md)**
