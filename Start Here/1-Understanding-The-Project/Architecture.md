# 🏗️ System Architecture

**A deep-dive into how all the pieces fit together.**

---

## 📖 Table of Contents

1. [High-Level Overview](#high-level-overview)
2. [Component Breakdown](#component-breakdown)
3. [Data Flow](#data-flow)
4. [Database Schema](#database-schema)
5. [API Endpoints](#api-endpoints)

---

## High-Level Overview

```
┌─────────────────────────────────────────────────────────────────────┐
│                         USER INTERFACE                              │
│                   React + TypeScript + Vite                         │
│                        (Port 3000)                                  │
│                                                                     │
│   ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐   │
│   │   Chat Panel    │  │   Dashboard     │  │   SQL Viewer    │   │
│   │                 │  │                 │  │                 │   │
│   │  • Talk to AI   │  │  • Sentiment    │  │  • Query DB     │   │
│   │  • Ask questions│  │    charts       │  │  • View tables  │   │
│   │  • Trigger      │  │  • Analysis     │  │  • AI SQL       │   │
│   │    workflows    │  │    progress     │  │    assistant    │   │
│   └─────────────────┘  └─────────────────┘  └─────────────────┘   │
└───────────────────────────────┬─────────────────────────────────────┘
                                │
                          HTTP/REST API
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────────┐
│                        FASTAPI BACKEND                              │
│                   Python 3.11 + FastAPI                             │
│                        (Port 8000)                                  │
│                                                                     │
│   ┌───────────────────────────────────────────────────────────┐   │
│   │                    AGENTIC AI LAYER                        │   │
│   │                                                            │   │
│   │   ┌────────────────────────────────────────────────────┐  │   │
│   │   │              System Prompt (1000+ lines)            │  │   │
│   │   │  • Strict rules for when to call tools              │  │   │
│   │   │  • Database schema knowledge                        │  │   │
│   │   │  • Response formatting guidelines                   │  │   │
│   │   └────────────────────────────────────────────────────┘  │   │
│   │                           │                                │   │
│   │                           ▼                                │   │
│   │   ┌────────────────────────────────────────────────────┐  │   │
│   │   │              9 Agent Tools                          │  │   │
│   │   │                                                     │  │   │
│   │   │  • run_read_only_sql()      • trigger_scrape()     │  │   │
│   │   │  • lookup_product()         • check_scrape_status()│  │   │
│   │   │  • create_product()         • trigger_analysis()   │  │   │
│   │   │  • get_product_summary()    • check_analysis_status│  │   │
│   │   │  • scrape_missing_post_comments()                  │  │   │
│   │   └────────────────────────────────────────────────────┘  │   │
│   └───────────────────────────────────────────────────────────┘   │
│                                                                     │
│   ┌───────────────────────────────────────────────────────────┐   │
│   │                    API ROUTERS                             │   │
│   │                                                            │   │
│   │   /chat/*           → Chat sessions and messages           │   │
│   │   /products/*       → Product management                   │   │
│   │   /scrape/*         → Reddit scraping                      │   │
│   │   /analysis/*       → Sentiment analysis                   │   │
│   │   /sql/*            → Database queries                     │   │
│   └───────────────────────────────────────────────────────────┘   │
│                                                                     │
│   ┌───────────────────────────────────────────────────────────┐   │
│   │                 SCRAPING ENGINE                            │   │
│   │                                                            │   │
│   │   • Reddit JSON API integration                            │   │
│   │   • Post filtering by keywords                             │   │
│   │   • Comment extraction and threading                       │   │
│   │   • Mock data fallback for cloud environments             │   │
│   └───────────────────────────────────────────────────────────┘   │
└───────────────────────────────────┬─────────────────────────────────┘
                                    │
                    ┌───────────────┼───────────────┐
                    │               │               │
                    ▼               ▼               ▼
            ┌─────────────┐ ┌─────────────┐ ┌─────────────┐
            │  DATABASE   │ │   REDDIT    │ │   OpenAI    │
            │             │ │     API     │ │     API     │
            │  PostgreSQL │ │             │ │             │
            │  or SQLite  │ │  JSON       │ │  GPT-4o     │
            │             │ │  Endpoints  │ │  -mini      │
            └─────────────┘ └─────────────┘ └─────────────┘
```

---

## Component Breakdown

### 🖥️ Frontend (React)

| Component            | Purpose                                   |
| -------------------- | ----------------------------------------- |
| **Chat Panel**       | Conversational interface to the AI agent  |
| **Dashboard**        | Visual analytics with charts and metrics  |
| **Product Cards**    | Display product info and analysis status  |
| **Progress Tracker** | Real-time analysis progress indicators    |
| **SQL Viewer**       | Database exploration and AI SQL assistant |

### ⚙️ Backend (FastAPI)

| Module                    | Purpose                                 |
| ------------------------- | --------------------------------------- |
| **`routers/chat.py`**     | Chat endpoint with agent loop logic     |
| **`routers/products.py`** | CRUD operations for products            |
| **`routers/scrape.py`**   | Reddit scraping endpoints               |
| **`routers/analysis.py`** | Sentiment analysis endpoints            |
| **`routers/sql.py`**      | SQL viewer and AI query generation      |
| **`agent/tools.py`**      | All 9 agent tool implementations        |
| **`llm/client.py`**       | LLM integration (OpenAI or local model) |
| **`scrapers/*`**          | Reddit scraping logic                   |

### 🗄️ Database

- **PostgreSQL** — Used in production (Azure deployment)
- **SQLite** — Used for local development (zero setup)

---

## Data Flow

### 1️⃣ User Asks a Question

```
User: "What are the main complaints about The Ordinary Niacinamide?"
         │
         ▼
┌─────────────────────────────────────────────────────────────────┐
│                    AGENT DECISION LOOP                          │
│                                                                 │
│  Turn 1: Agent receives message                                 │
│          → Decides: "I need to check if we have analysis data" │
│          → Calls: check_analysis_status(product_id=1)          │
│                                                                 │
│  Turn 2: Tool returns: "68 comments, 7 analyzed, 61 pending"   │
│          → Decides: "I should get the summary we have"         │
│          → Calls: get_product_summary(product_id=1)            │
│                                                                 │
│  Turn 3: Tool returns sentiment breakdown                       │
│          → Decides: "I have enough info to respond"            │
│          → Generates natural language response                 │
└─────────────────────────────────────────────────────────────────┘
         │
         ▼
Response: "Based on 7 analyzed comments, sentiment is 71% positive.
          The main complaints are about packaging (28%) and
          texture concerns (14%). There are 61 more comments
          pending analysis. Would you like me to continue?"
```

### 2️⃣ Scraping Pipeline

```
trigger_scrape(product_id, time_window="month")
         │
         ▼
┌─────────────────────────────────────────────────────────────────┐
│  1. Build search query from product name                        │
│  2. Call Reddit JSON API: reddit.com/search.json?q=...         │
│  3. Filter posts by relevance keywords                          │
│  4. Store posts in database                                     │
│  5. For each post, fetch all comments                          │
│  6. Store comments in database                                  │
│  7. Update scrape session status                               │
└─────────────────────────────────────────────────────────────────┘
         │
         ▼
Result: "Scraped 45 posts with 312 comments"
```

### 3️⃣ Analysis Pipeline

```
trigger_analysis(product_id, batch_size=10)
         │
         ▼
┌─────────────────────────────────────────────────────────────────┐
│  1. Fetch batch of unanalyzed comments                          │
│  2. For each comment:                                           │
│     a. Send to LLM with analysis prompt                        │
│     b. LLM returns: sentiment, complaint_category, confidence  │
│     c. Store analysis result in database                       │
│  3. Update comment status to "analyzed"                        │
└─────────────────────────────────────────────────────────────────┘
         │
         ▼
Result: "Analyzed 10 comments. 6 positive, 3 negative, 1 neutral."
```

---

## Database Schema

```sql
┌─────────────────────────────────────────────────────────────────┐
│                         products                                 │
├─────────────────────────────────────────────────────────────────┤
│  id            │ INTEGER PRIMARY KEY                            │
│  name          │ VARCHAR(255) NOT NULL                          │
│  description   │ TEXT                                           │
│  category      │ VARCHAR(100)                                   │
│  created_at    │ TIMESTAMP DEFAULT NOW()                        │
└─────────────────────────────────────────────────────────────────┘
                              │
                              │ 1:N
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                          posts                                   │
├─────────────────────────────────────────────────────────────────┤
│  id            │ INTEGER PRIMARY KEY                            │
│  product_id    │ INTEGER FOREIGN KEY → products.id             │
│  reddit_id     │ VARCHAR(50) UNIQUE                             │
│  title         │ TEXT NOT NULL                                  │
│  url           │ VARCHAR(500)                                   │
│  upvotes       │ INTEGER DEFAULT 0                              │
│  comments_count│ INTEGER DEFAULT 0                              │
│  created_at    │ TIMESTAMP                                      │
└─────────────────────────────────────────────────────────────────┘
                              │
                              │ 1:N
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                         comments                                 │
├─────────────────────────────────────────────────────────────────┤
│  id                     │ INTEGER PRIMARY KEY                   │
│  post_id                │ INTEGER FOREIGN KEY → posts.id       │
│  reddit_comment_id      │ VARCHAR(50) UNIQUE                    │
│  body                   │ TEXT NOT NULL                         │
│  upvotes                │ INTEGER DEFAULT 0                     │
│  created_at             │ TIMESTAMP                             │
│  comment_analysis_status│ VARCHAR(20) DEFAULT 'pending'        │
└─────────────────────────────────────────────────────────────────┘
                              │
                              │ 1:1
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                    comment_analyses                              │
├─────────────────────────────────────────────────────────────────┤
│  id                │ INTEGER PRIMARY KEY                        │
│  comment_id        │ INTEGER FOREIGN KEY → comments.id         │
│  sentiment         │ VARCHAR(20) [positive/negative/neutral]   │
│  complaint_category│ VARCHAR(100)                               │
│  confidence        │ FLOAT                                      │
│  raw_response      │ TEXT (JSON from LLM)                      │
│  created_at        │ TIMESTAMP DEFAULT NOW()                    │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│                      scrape_sessions                             │
├─────────────────────────────────────────────────────────────────┤
│  id               │ INTEGER PRIMARY KEY                         │
│  product_id       │ INTEGER FOREIGN KEY → products.id          │
│  status           │ VARCHAR(20) [pending/completed/failed]     │
│  time_window      │ VARCHAR(20) [day/week/month/year]          │
│  data_range_start │ TIMESTAMP                                   │
│  data_range_end   │ TIMESTAMP                                   │
│  total_posts_found│ INTEGER DEFAULT 0                           │
│  total_comments   │ INTEGER DEFAULT 0                           │
│  created_at       │ TIMESTAMP DEFAULT NOW()                     │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│                      chat_sessions                               │
├─────────────────────────────────────────────────────────────────┤
│  id         │ UUID PRIMARY KEY                                  │
│  title      │ VARCHAR(255)                                      │
│  created_at │ TIMESTAMP DEFAULT NOW()                           │
│  updated_at │ TIMESTAMP                                         │
└─────────────────────────────────────────────────────────────────┘
                              │
                              │ 1:N
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      chat_messages                               │
├─────────────────────────────────────────────────────────────────┤
│  id         │ INTEGER PRIMARY KEY                               │
│  session_id │ UUID FOREIGN KEY → chat_sessions.id              │
│  role       │ VARCHAR(20) [user/assistant/system]              │
│  content    │ TEXT NOT NULL                                     │
│  created_at │ TIMESTAMP DEFAULT NOW()                           │
└─────────────────────────────────────────────────────────────────┘
```

---

## API Endpoints

### Chat API

| Method | Endpoint              | Description               |
| ------ | --------------------- | ------------------------- |
| `POST` | `/chat/sessions`      | Create new chat session   |
| `GET`  | `/chat/sessions`      | List all chat sessions    |
| `GET`  | `/chat/sessions/{id}` | Get session with messages |
| `POST` | `/chat/`              | Send message to AI agent  |

### Products API

| Method | Endpoint         | Description         |
| ------ | ---------------- | ------------------- |
| `GET`  | `/products/`     | List all products   |
| `POST` | `/products/`     | Create new product  |
| `GET`  | `/products/{id}` | Get product details |

### Scrape API

| Method | Endpoint                      | Description                |
| ------ | ----------------------------- | -------------------------- |
| `POST` | `/scrape/{product_id}`        | Trigger scrape for product |
| `GET`  | `/scrape/status/{session_id}` | Check scrape status        |

### Analysis API

| Method | Endpoint                          | Description           |
| ------ | --------------------------------- | --------------------- |
| `POST` | `/analysis/{product_id}`          | Trigger analysis      |
| `GET`  | `/analysis/progress/{product_id}` | Get analysis progress |
| `GET`  | `/analysis/results/{product_id}`  | Get analysis results  |

### SQL API

| Method | Endpoint        | Description                           |
| ------ | --------------- | ------------------------------------- |
| `GET`  | `/sql/tables`   | List database tables                  |
| `POST` | `/sql/query`    | Execute SQL query                     |
| `POST` | `/sql/generate` | AI-generate SQL from natural language |

---

**[← Back to Project Overview](./README.md)** | **[Next: Tech Stack →](./Tech-Stack.md)**
