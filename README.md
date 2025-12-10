# 🚀 Product Sentiment Cloud

<div align="center">

**AI-Powered Customer Feedback Analysis**

_Turn thousands of Reddit comments into actionable product insights in minutes._

[![MIT License](https://img.shields.io/badge/License-MIT-green.svg)](https://choosealicense.com/licenses/mit/)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://www.python.org/)
[![React 18](https://img.shields.io/badge/React-18-61DAFB.svg)](https://reactjs.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.109-009688.svg)](https://fastapi.tiangolo.com/)

[**Explore the Docs »**](./Start%20Here/README.md)

[Live Demo](http://172.190.74.212:3000) · [Report Bug](https://github.com/MdInaam/Agentic-Product-Sentiment-CapstoneMasters/issues) · [Request Feature](https://github.com/MdInaam/Agentic-Product-Sentiment-CapstoneMasters/issues)

</div>

---

## 📋 What is this?

Product Sentiment Cloud is an **AI-powered platform** that helps businesses understand what customers think about their products by:

1. 🕷️ **Scraping Reddit** — Automatically collecting posts and comments
2. 🧠 **Analyzing Sentiment** — Using AI to classify feedback as positive/negative/neutral
3. 📊 **Visualizing Insights** — Dashboard with charts and metrics
4. 💬 **Conversational Interface** — Talk to the AI agent in plain English

### ✨ Key Features

| Feature                | Description                                                              |
| ---------------------- | ------------------------------------------------------------------------ |
| **AI Chat Agent**      | Ask questions naturally: "What are the main complaints about Product X?" |
| **Automated Scraping** | Collect Reddit data with one command                                     |
| **Sentiment Analysis** | GPT-4o-mini or local Qwen model                                          |
| **Visual Dashboard**   | Sentiment charts, complaint breakdowns, trends                           |
| **SQL Viewer**         | Explore data directly, AI-powered SQL generation                         |

---

## 🚀 Quick Start

### Prerequisites

- Python 3.11+
- Node.js 18+
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/MdInaam/Agentic-Product-Sentiment-CapstoneMasters.git
cd Agentic-Product-Sentiment-CapstoneMasters
```

### 2. Set Up Backend

```bash
cd Backend
python -m venv .venv

# Windows
.\.venv\Scripts\Activate.ps1

# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
```

### 3. Configure Environment

Create `Backend/.env`:

```env
# Option 1: Use OpenAI (recommended)
ANALYTICS_SERVICE_TOKEN=sk-your-openai-api-key

# Option 2: Use local model (free, no API key)
# USE_LOCAL_MODEL=true
```

### 4. Run Backend

```bash
uvicorn app.main:app --reload --port 8000
```

### 5. Run Frontend (new terminal)

```bash
cd Frontend
npm install
npm run dev
```

### 6. Open the App

🎉 Go to **http://localhost:5173**

---

## 📚 Documentation

New to the project? Start here:

| Guide                                                                                | Description                            |
| ------------------------------------------------------------------------------------ | -------------------------------------- |
| [**📖 Start Here**](./Start%20Here/README.md)                                        | Main documentation hub                 |
| [**🧠 Project Understanding**](./Start%20Here/1-Understanding-The-Project/README.md) | How it works, architecture, tech stack |
| [**🛠️ Developer Guide**](./Start%20Here/2-Developer-Guide/README.md)                 | Setup, running, contributing           |
| [**💼 Business Case**](./Start%20Here/3-Business-Case/README.md)                     | Problem, solution, features            |

### Quick Links

- [Architecture Deep-Dive](./Start%20Here/1-Understanding-The-Project/Architecture.md)
- [AI Agent System](./Start%20Here/1-Understanding-The-Project/AI-Agent-System.md)
- [Environment Configuration](./Start%20Here/2-Developer-Guide/Environment-Configuration.md)
- [Azure Infrastructure](./Start%20Here/1-Understanding-The-Project/Azure-Infrastructure.md)

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                     FRONTEND (React)                            │
│              Chat Panel │ Dashboard │ SQL Viewer                │
└─────────────────────────────────────────────────────────────────┘
                              │
                         REST API
                              │
┌─────────────────────────────────────────────────────────────────┐
│                     BACKEND (FastAPI)                           │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │                  AI AGENT (9 Tools)                      │   │
│  │  • Scrape Reddit    • Query Database    • Analyze Data  │   │
│  └─────────────────────────────────────────────────────────┘   │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │                   LLM Integration                        │   │
│  │         OpenAI GPT-4o-mini  OR  Local Qwen 2.5          │   │
│  └─────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
                              │
                ┌─────────────┴─────────────┐
                │                           │
        ┌───────────────┐           ┌───────────────┐
        │   Database    │           │    Reddit     │
        │ PostgreSQL/   │           │     API       │
        │   SQLite      │           │               │
        └───────────────┘           └───────────────┘
```

---

## 🤖 AI Configuration

### Option 1: OpenAI API (Recommended)

Best quality, fastest responses. Requires API key.

```env
ANALYTICS_SERVICE_TOKEN=sk-your-openai-api-key
```

### Option 2: Local Model (Free)

Completely free, offline capable. Requires powerful hardware.

```env
USE_LOCAL_MODEL=true
```

Download a Qwen model and place in `Backend/app/models/LLM/`:

- [Qwen2.5-7B](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct-GGUF) (~5.5GB, best quality)
- [Qwen2.5-3B](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct-GGUF) (~2.1GB, balanced)
- [Qwen2.5-0.5B](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF) (~400MB, fastest)

📝 [Full configuration guide](./Start%20Here/2-Developer-Guide/Environment-Configuration.md)

---

## 🐳 Docker Deployment

Run the full stack with Docker:

```bash
docker compose up --build
```

Access:

- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs

---

## ☁️ Azure Deployment

Production deployment on Azure with 4 VMs:

| VM                | Role               | Services                           |
| ----------------- | ------------------ | ---------------------------------- |
| **linux-app-vm**  | Application Server | Docker, FastAPI, React, PostgreSQL |
| **monitoring-vm** | Monitoring         | Prometheus, Grafana                |
| **win-ad-server** | Domain Controller  | Active Directory                   |
| **jumpbox-win11** | Secure Access      | RDP Gateway                        |

📝 [Azure Infrastructure Details](./Start%20Here/1-Understanding-The-Project/Azure-Infrastructure.md)

---

## 📁 Project Structure

```
📁 Agentic-Product-Sentiment-CapstoneMasters/
├── 📁 Backend/                 ← Python FastAPI backend
│   ├── 📁 app/
│   │   ├── main.py            ← FastAPI entry point
│   │   ├── db.py              ← Database config
│   │   ├── 📁 routers/        ← API endpoints
│   │   ├── 📁 agent/          ← AI agent tools
│   │   ├── 📁 llm/            ← LLM integration
│   │   └── 📁 scrapers/       ← Reddit scraping
│   └── requirements.txt
│
├── 📁 Frontend/                ← React TypeScript frontend
│   ├── 📁 src/
│   │   ├── App.tsx            ← Main component
│   │   └── App.css            ← Styles
│   └── package.json
│
├── 📁 Start Here/              ← 📚 Documentation
│   ├── 📁 1-Understanding-The-Project/
│   ├── 📁 2-Developer-Guide/
│   └── 📁 3-Business-Case/
│
├── docker-compose.yml          ← Docker orchestration
└── README.md                   ← You are here
```

---

## 🛠️ Tech Stack

| Layer          | Technology                           |
| -------------- | ------------------------------------ |
| **Frontend**   | React 18, TypeScript, Vite           |
| **Backend**    | FastAPI, Python 3.11, SQLAlchemy     |
| **Database**   | PostgreSQL (prod), SQLite (dev)      |
| **AI/LLM**     | OpenAI GPT-4o-mini, Qwen 2.5 (local) |
| **Scraping**   | Reddit JSON API, httpx               |
| **Deployment** | Docker, Azure VMs                    |
| **Monitoring** | Prometheus, Grafana                  |

---

## 🤝 Contributing

Contributions are welcome! See the [Contributing Guide](./Start%20Here/2-Developer-Guide/Contributing.md) for details.

```bash
# 1. Fork the repository
# 2. Create a feature branch
git checkout -b feature/amazing-feature

# 3. Make your changes
# 4. Commit
git commit -m "feat: Add amazing feature"

# 5. Push
git push origin feature/amazing-feature

# 6. Open a Pull Request
```

---

## 👥 Team

| Name                    | Role                         |
| ----------------------- | ---------------------------- |
| **Mohammad Inaam**      | Lead Architect & AI Engineer |
| **Shanmuka Vattimilli** | Frontend & Database Lead     |
| **Yashwanth Reddy**     | Azure Cloud & DevOps Lead    |

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 🙏 Acknowledgments

- [FastAPI](https://fastapi.tiangolo.com/) - Modern Python web framework
- [React](https://reactjs.org/) - UI library
- [OpenAI](https://openai.com/) - GPT models
- [Qwen](https://github.com/QwenLM/Qwen2.5) - Open-source LLM
- [Reddit](https://www.reddit.com/) - Data source

---

<div align="center">

**[⬆ Back to Top](#-product-sentiment-cloud)**

Made with ❤️ for the Capstone Project

</div>
