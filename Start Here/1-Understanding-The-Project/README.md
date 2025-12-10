# 🧠 Understanding The Project

**A comprehensive guide to how the Agentic Product Sentiment Analyzer works.**

---

## 📖 Table of Contents

1. [What is this project?](#what-is-this-project)
2. [How does it work?](#how-does-it-work)
3. [Deep-Dive Documentation](#deep-dive-documentation)

---

## What is this project?

The **Agentic Product Sentiment Analyzer** is an AI-powered system that helps businesses understand what customers think about their products by:

1. **Scraping Reddit** — Automatically collecting posts and comments about any product
2. **Analyzing Sentiment** — Using AI to classify feedback as positive, negative, or neutral
3. **Categorizing Complaints** — Identifying common issues (packaging, quality, shipping, etc.)
4. **Providing Insights** — Through a chat interface and visual dashboard

### 🎬 The User Journey

```
User: "Analyze The Ordinary Niacinamide serum"
    │
    ▼
┌─────────────────────────────────────────────────────────────┐
│  1. AI Agent creates the product in the database            │
│  2. Scrapes Reddit for posts mentioning the product         │
│  3. Collects all comments from those posts                  │
│  4. Analyzes each comment for sentiment & complaints        │
│  5. Returns a summary: "67% positive, main complaints are   │
│     packaging issues and texture concerns"                  │
└─────────────────────────────────────────────────────────────┘
```

---

## How does it work?

### The Three-Layer Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                     🖥️  FRONTEND (React)                        │
│  • Chat interface to talk to the AI agent                       │
│  • Dashboard with sentiment charts and metrics                  │
│  • Product management and analysis progress tracking            │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                   ⚙️  BACKEND (FastAPI + AI Agent)              │
│  • RESTful API endpoints                                        │
│  • Agentic AI that decides what tools to use                   │
│  • Reddit scraping engine                                       │
│  • Sentiment analysis pipeline                                  │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                    🗄️  DATABASE (PostgreSQL/SQLite)             │
│  • Products, Posts, Comments                                    │
│  • Sentiment analysis results                                   │
│  • Chat sessions and history                                    │
│  • Scraping session logs                                        │
└─────────────────────────────────────────────────────────────────┘
```

### What Makes This "Agentic"?

Unlike simple chatbots that just respond to questions, our AI agent can:

- **Decide** which tools to use based on your request
- **Execute** multi-step workflows autonomously
- **Reason** about what data it needs before responding
- **Act** on your behalf (scrape data, run analysis, query database)

> 💡 **Example:** When you say "Analyze iPhone 15", the agent automatically:
>
> 1. Checks if the product exists → Creates it if not
> 2. Checks if we have recent data → Scrapes Reddit if needed
> 3. Checks if comments are analyzed → Triggers analysis if needed
> 4. Returns a comprehensive summary with actual statistics

---

## Deep-Dive Documentation

Ready to learn more? Choose your topic:

| Topic                    | Description                                                         | Link                                                    |
| ------------------------ | ------------------------------------------------------------------- | ------------------------------------------------------- |
| **Architecture**         | Detailed system architecture, data flow, and component interaction  | [📄 Architecture.md](./Architecture.md)                 |
| **Tech Stack**           | All technologies, frameworks, and libraries used                    | [📄 Tech-Stack.md](./Tech-Stack.md)                     |
| **AI Agent System**      | How the agentic AI loop works, tools available, and decision making | [📄 AI-Agent-System.md](./AI-Agent-System.md)           |
| **Azure Infrastructure** | Cloud deployment architecture, VMs, networking, and monitoring      | [📄 Azure-Infrastructure.md](./Azure-Infrastructure.md) |

---

## 📊 Quick Stats

| Metric                 | Value                                |
| ---------------------- | ------------------------------------ |
| **Frontend Framework** | React + TypeScript + Vite            |
| **Backend Framework**  | FastAPI (Python 3.11)                |
| **AI Models**          | OpenAI GPT-4o-mini or Local Qwen 2.5 |
| **Database**           | PostgreSQL (Azure) / SQLite (Local)  |
| **Deployment**         | Docker + Azure VMs                   |
| **Agent Tools**        | 9 specialized tools                  |

---

**[← Back to Start Here](../README.md)** | **[Next: Architecture →](./Architecture.md)**
