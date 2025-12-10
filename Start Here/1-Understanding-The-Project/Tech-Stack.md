# 🛠️ Technology Stack

**Every technology, framework, and library used in this project.**

---

## 📖 Table of Contents

1. [Frontend Technologies](#frontend-technologies)
2. [Backend Technologies](#backend-technologies)
3. [Database](#database)
4. [AI/LLM](#aillm)
5. [Infrastructure](#infrastructure)
6. [Development Tools](#development-tools)

---

## Frontend Technologies

### Core Framework

| Technology     | Version | Purpose                 |
| -------------- | ------- | ----------------------- |
| **React**      | 18.x    | UI component library    |
| **TypeScript** | 5.x     | Type-safe JavaScript    |
| **Vite**       | 5.x     | Build tool & dev server |

### Styling & UI

| Technology             | Purpose                           |
| ---------------------- | --------------------------------- |
| **CSS**                | Custom styling with CSS variables |
| **CSS Grid & Flexbox** | Responsive layouts                |

### State Management

| Technology                   | Purpose                  |
| ---------------------------- | ------------------------ |
| **React useState/useEffect** | Local component state    |
| **Fetch API**                | HTTP requests to backend |

### Key Dependencies

```json
{
  "react": "^18.2.0",
  "react-dom": "^18.2.0",
  "typescript": "^5.0.0",
  "vite": "^5.0.0"
}
```

---

## Backend Technologies

### Core Framework

| Technology   | Version | Purpose                             |
| ------------ | ------- | ----------------------------------- |
| **Python**   | 3.11+   | Primary language                    |
| **FastAPI**  | 0.109+  | Web framework (async, fast, modern) |
| **Uvicorn**  | 0.27+   | ASGI server                         |
| **Pydantic** | 2.x     | Data validation & serialization     |

### Database Layer

| Technology     | Purpose                    |
| -------------- | -------------------------- |
| **SQLAlchemy** | ORM & database abstraction |
| **psycopg2**   | PostgreSQL adapter         |
| **sqlite3**    | SQLite adapter (built-in)  |

### HTTP & APIs

| Technology   | Purpose                        |
| ------------ | ------------------------------ |
| **httpx**    | Async HTTP client (Reddit API) |
| **requests** | HTTP client (fallback)         |

### AI Integration

| Technology           | Purpose             |
| -------------------- | ------------------- |
| **openai**           | OpenAI API SDK      |
| **llama-cpp-python** | Local LLM inference |

### Key Dependencies

```txt
fastapi==0.109.0
uvicorn==0.27.0
sqlalchemy==2.0.25
psycopg2-binary==2.9.9
python-dotenv==1.0.0
openai==1.58.1
llama-cpp-python==0.2.90
httpx==0.26.0
pydantic==2.5.3
```

---

## Database

### Production (Azure)

| Technology     | Version | Purpose             |
| -------------- | ------- | ------------------- |
| **PostgreSQL** | 15+     | Production database |

### Development (Local)

| Technology | Purpose                       |
| ---------- | ----------------------------- |
| **SQLite** | Zero-config local development |

### Why Both?

- **SQLite**: No setup required, just run the app. Perfect for development.
- **PostgreSQL**: Production-grade, concurrent connections, better performance at scale.

The app automatically detects which to use based on the `DATABASE_URL` environment variable.

---

## AI/LLM

### Option 1: OpenAI API (Recommended for Production)

| Model           | Purpose                               |
| --------------- | ------------------------------------- |
| **GPT-4o-mini** | Chat agent reasoning & tool decisions |
| **GPT-4o-mini** | Sentiment analysis of comments        |
| **GPT-4o-mini** | Natural language to SQL conversion    |

**Pros:**

- ✅ No GPU required
- ✅ Fast response times
- ✅ High quality reasoning

**Cons:**

- ❌ Requires API key
- ❌ Costs money per token

### Option 2: Local Model (Qwen 2.5)

| Model                            | Size   | Purpose                 |
| -------------------------------- | ------ | ----------------------- |
| **Qwen2.5-7B-Instruct-Q6_K_L**   | ~5.5GB | Full local inference    |
| **Qwen2.5-3B-Instruct-Q5_K_M**   | ~2.1GB | Lighter alternative     |
| **Qwen2.5-0.5B-Instruct-Q5_K_M** | ~400MB | Fastest, lowest quality |

**Pros:**

- ✅ Completely free
- ✅ No internet required
- ✅ Full privacy

**Cons:**

- ❌ Requires powerful CPU/GPU
- ❌ Slower response times
- ❌ Lower quality than GPT-4

> 📝 **See [Environment Configuration](../2-Developer-Guide/Environment-Configuration.md) for how to switch between models.**

---

## Infrastructure

### Containerization

| Technology         | Purpose                       |
| ------------------ | ----------------------------- |
| **Docker**         | Container runtime             |
| **Docker Compose** | Multi-container orchestration |

### Cloud Platform (Azure)

| Service                     | Purpose              |
| --------------------------- | -------------------- |
| **Azure Virtual Machines**  | Compute (4 VMs)      |
| **Azure Virtual Network**   | Networking & subnets |
| **Network Security Groups** | Firewall rules       |

### Monitoring

| Technology        | Purpose                  |
| ----------------- | ------------------------ |
| **Prometheus**    | Metrics collection       |
| **Grafana**       | Visualization dashboards |
| **Node Exporter** | System metrics           |

### VM Inventory

| VM                | OS                  | Role                        |
| ----------------- | ------------------- | --------------------------- |
| **linux-app-vm**  | Ubuntu 24.04        | Application server (Docker) |
| **monitoring-vm** | Ubuntu 22.04        | Prometheus + Grafana        |
| **win-ad-server** | Windows Server 2022 | Active Directory            |
| **jumpbox-win11** | Windows 11          | Secure admin access         |

---

## Development Tools

### IDE & Editor

| Tool               | Purpose             |
| ------------------ | ------------------- |
| **VS Code**        | Primary IDE         |
| **GitHub Copilot** | AI coding assistant |

### Version Control

| Tool       | Purpose            |
| ---------- | ------------------ |
| **Git**    | Version control    |
| **GitHub** | Repository hosting |

### Python Environment

| Tool     | Purpose                    |
| -------- | -------------------------- |
| **venv** | Python virtual environment |
| **pip**  | Package manager            |

### API Testing

| Tool        | Purpose                   |
| ----------- | ------------------------- |
| **curl**    | Command-line HTTP testing |
| **Postman** | GUI API testing           |

---

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│                        TECH STACK OVERVIEW                          │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│   FRONTEND              BACKEND                 DATABASE            │
│   ────────              ───────                 ────────            │
│   React 18              FastAPI                 PostgreSQL          │
│   TypeScript            Python 3.11             SQLite              │
│   Vite                  SQLAlchemy                                  │
│                         Pydantic                                    │
│                                                                     │
│   AI/LLM                INFRASTRUCTURE          MONITORING          │
│   ──────                ──────────────          ──────────          │
│   OpenAI API            Docker                  Prometheus          │
│   GPT-4o-mini           Docker Compose          Grafana             │
│   ─── OR ───            Azure VMs               Node Exporter       │
│   Qwen 2.5 Local        Azure VNet                                  │
│   llama-cpp-python                                                  │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

---

**[← Back to Project Overview](./README.md)** | **[Next: AI Agent System →](./AI-Agent-System.md)**
