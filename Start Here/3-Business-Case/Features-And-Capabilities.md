# ✨ Features & Capabilities

**Everything the Product Sentiment Cloud can do.**

---

## 📖 Table of Contents

1. [Core Features](#core-features)
2. [AI Agent Capabilities](#ai-agent-capabilities)
3. [Dashboard Features](#dashboard-features)
4. [Data Collection](#data-collection)
5. [Analysis Features](#analysis-features)
6. [Developer Features](#developer-features)

---

## Core Features

### 🗣️ Conversational AI Interface

Talk to the system in plain English. No commands to memorize, no complex UI to navigate.

**What you can ask:**

- "What products do we have?"
- "Analyze customer feedback for iPhone 15"
- "What are the main complaints about this product?"
- "Compare sentiment between Product A and Product B"
- "Show me negative comments from the last month"

**How it works:**

- AI understands your intent
- Automatically decides what actions to take
- Executes multi-step workflows
- Reports back in natural language

### 📊 Visual Dashboard

See your data at a glance with interactive visualizations.

| Visualization            | What It Shows                 |
| ------------------------ | ----------------------------- |
| **Sentiment Pie Chart**  | % Positive, Negative, Neutral |
| **Complaint Categories** | Breakdown by issue type       |
| **Trend Line**           | Sentiment changes over time   |
| **Comment Feed**         | Recent analyzed comments      |
| **Progress Tracker**     | Analysis completion status    |

### 🔍 SQL Viewer

Explore your data directly with SQL queries.

**Features:**

- Browse all database tables
- View table contents with one click
- Write custom SQL queries
- AI-powered natural language to SQL conversion

**Example:**

```
User: "Show me products with more than 100 negative comments"

AI generates: SELECT p.name, COUNT(*) as negative_count
              FROM products p
              JOIN posts po ON p.id = po.product_id
              JOIN comments c ON po.id = c.post_id
              JOIN comment_analyses ca ON c.id = ca.comment_id
              WHERE ca.sentiment = 'negative'
              GROUP BY p.name
              HAVING COUNT(*) > 100
```

---

## AI Agent Capabilities

### Available Tools (9 Total)

The AI agent has 9 specialized tools it can use autonomously:

| Tool                           | Purpose                    | Example Use                     |
| ------------------------------ | -------------------------- | ------------------------------- |
| `run_read_only_sql`            | Query the database         | "How many comments do we have?" |
| `lookup_product`               | Find a product by name     | "Do we have iPhone 15?"         |
| `create_product`               | Register a new product     | "Add Samsung Galaxy S24"        |
| `trigger_scrape`               | Collect Reddit data        | "Get latest posts"              |
| `check_scrape_status`          | See data collection status | "How much data do we have?"     |
| `scrape_missing_post_comments` | Fill in gaps               | "Get comments we missed"        |
| `trigger_analysis`             | Analyze sentiment          | "Analyze pending comments"      |
| `check_analysis_status`        | See analysis progress      | "How many analyzed?"            |
| `get_product_summary`          | Get sentiment overview     | "What's the overall sentiment?" |

### Autonomous Workflows

The agent can chain multiple tools together automatically:

**Example: "Analyze feedback for CeraVe moisturizer"**

```
Agent Workflow:
1. lookup_product("CeraVe moisturizer") → Not found
2. create_product("CeraVe Moisturizer") → Created, ID: 5
3. trigger_scrape(product_id=5) → Found 45 posts, 312 comments
4. check_scrape_status(product_id=5) → 12 posts missing comments
5. scrape_missing_post_comments(product_id=5) → Got 89 more comments
6. trigger_analysis(product_id=5) → Analyzed 10 comments
7. Report: "Created product, scraped 45 posts with 401 comments.
            Started analysis. Continue?"
```

---

## Dashboard Features

### Product Management

| Feature               | Description                      |
| --------------------- | -------------------------------- |
| **Product List**      | See all tracked products         |
| **Add Product**       | Create new product to track      |
| **Product Selection** | Switch between products          |
| **Product Stats**     | Posts, comments, analysis counts |

### Analysis Views

| View                    | Description                  |
| ----------------------- | ---------------------------- |
| **Sentiment Overview**  | Pie chart + percentages      |
| **Complaint Breakdown** | Bar chart of issue types     |
| **Confidence Metrics**  | How sure the AI is           |
| **Comment List**        | Scrollable analyzed comments |

### Progress Tracking

| Indicator             | Shows                    |
| --------------------- | ------------------------ |
| **Scrape Progress**   | Posts/comments collected |
| **Analysis Progress** | % of comments analyzed   |
| **Status Badge**      | Current operation status |

---

## Data Collection

### Reddit Scraping

**Capabilities:**

- Search Reddit for product mentions
- Filter by relevance keywords
- Collect posts with metadata (upvotes, date, URL)
- Extract all comments from posts
- Handle pagination for large threads

**Configuration Options:**

| Option            | Values                 | Description             |
| ----------------- | ---------------------- | ----------------------- |
| **Time Window**   | day, week, month, year | How far back to search  |
| **Post Limit**    | 10-100                 | Max posts per scrape    |
| **Comment Depth** | Full thread            | Gets all nested replies |

### Data Stored

**For each post:**

- Reddit ID (unique identifier)
- Title
- URL
- Upvotes
- Comment count
- Created timestamp

**For each comment:**

- Reddit comment ID
- Comment body (text)
- Upvotes
- Author
- Created timestamp
- Analysis status

### Mock Data Mode

For testing or demos without hitting Reddit:

```env
USE_MOCK_DATA=true
```

Generates realistic fake data for:

- Product discussions
- Comment threads
- Various sentiment distributions

---

## Analysis Features

### Sentiment Classification

Each comment is classified as:

| Sentiment    | Description                            | Example                             |
| ------------ | -------------------------------------- | ----------------------------------- |
| **Positive** | Expressing satisfaction, praise        | "Love this product!"                |
| **Negative** | Expressing dissatisfaction, complaints | "Terrible quality, broke in a week" |
| **Neutral**  | Factual, questions, neither            | "Does this work with iPhone?"       |

### Complaint Categorization

Negative comments are further categorized:

| Category             | Description                        |
| -------------------- | ---------------------------------- |
| **Quality**          | Product defects, durability issues |
| **Packaging**        | Damaged packaging, hard to open    |
| **Shipping**         | Late delivery, wrong item          |
| **Value**            | Too expensive, not worth it        |
| **Effectiveness**    | Doesn't work as advertised         |
| **Customer Service** | Bad support experience             |
| **Other**            | Doesn't fit other categories       |

### Confidence Scores

Each analysis includes a confidence score (0-1):

| Score   | Meaning                             |
| ------- | ----------------------------------- |
| 0.9-1.0 | Very confident                      |
| 0.7-0.9 | Confident                           |
| 0.5-0.7 | Moderate confidence                 |
| < 0.5   | Low confidence (review recommended) |

### Batch Processing

Analysis is done in batches for efficiency:

| Setting        | Default | Description                 |
| -------------- | ------- | --------------------------- |
| **Batch Size** | 10      | Comments per API call       |
| **Parallel**   | No      | Sequential for rate limits  |
| **Resume**     | Yes     | Continues where it left off |

---

## Developer Features

### REST API

Full API access for integration:

| Endpoint         | Method    | Purpose               |
| ---------------- | --------- | --------------------- |
| `/products/`     | GET, POST | Product management    |
| `/scrape/{id}`   | POST      | Trigger scraping      |
| `/analysis/{id}` | POST, GET | Run and view analysis |
| `/chat/`         | POST      | Send chat messages    |
| `/sql/query`     | POST      | Execute SQL           |
| `/sql/generate`  | POST      | AI SQL generation     |

### API Documentation

Interactive API docs available at:

- **Swagger UI:** `http://localhost:8000/docs`
- **ReDoc:** `http://localhost:8000/redoc`

### Extensibility

**Add new data sources:**

- Implement scraper in `Backend/app/scrapers/`
- Follow existing patterns

**Add new analysis types:**

- Modify prompts in `Backend/app/llm/client.py`
- Add new fields to models

**Add new tools:**

- Add function in `Backend/app/agent/tools.py`
- Register in tool schema

### Deployment Options

| Option                | Best For                      |
| --------------------- | ----------------------------- |
| **Local Development** | Single user, testing          |
| **Docker Compose**    | Simple deployment             |
| **Azure VMs**         | Production, scaling           |
| **Kubernetes**        | Enterprise, high availability |

---

## Feature Matrix

| Feature             | Free (Local)     | Free (API)  | Future Enterprise |
| ------------------- | ---------------- | ----------- | ----------------- |
| Chat Interface      | ✅               | ✅          | ✅                |
| Dashboard           | ✅               | ✅          | ✅                |
| Reddit Scraping     | ✅               | ✅          | ✅                |
| Sentiment Analysis  | ✅ (local model) | ✅ (OpenAI) | ✅                |
| SQL Viewer          | ✅               | ✅          | ✅                |
| AI SQL Assistant    | ❌               | ✅          | ✅                |
| Multi-user          | ❌               | ❌          | ✅                |
| Team Collaboration  | ❌               | ❌          | ✅                |
| Custom Integrations | ✅ (DIY)         | ✅ (DIY)    | ✅                |
| Support             | Community        | Community   | Dedicated         |

---

## Coming Soon

Planned features for future releases:

| Feature                | Status  | Description                     |
| ---------------------- | ------- | ------------------------------- |
| **Multi-platform**     | Planned | Twitter, forums support         |
| **Scheduled Scraping** | Planned | Automatic periodic updates      |
| **Alerts**             | Planned | Notify on sentiment changes     |
| **Export Reports**     | Planned | PDF/CSV export                  |
| **Team Features**      | Planned | Multi-user, permissions         |
| **Custom Categories**  | Planned | Define your own complaint types |

---

**[← Back to Solution Overview](./Solution-Overview.md)** | **[Back to Business Case →](./README.md)**
