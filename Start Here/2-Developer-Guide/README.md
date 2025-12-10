# 🛠️ Developer Guide

**Everything you need to clone, set up, and contribute to this project.**

---

## 📖 Table of Contents

1. [Quick Start](#quick-start)
2. [Detailed Guides](#detailed-guides)
3. [Common Issues](#common-issues)

---

## Quick Start

If you're experienced with Git and Python, here's the fast track:

```bash
# 1. Clone the repository
git clone https://github.com/MdInaam/Agentic-Product-Sentiment-CapstoneMasters.git
cd Agentic-Product-Sentiment-CapstoneMasters

# 2. Set up Backend
cd Backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1   # Windows
# source .venv/bin/activate    # Mac/Linux
pip install -r requirements.txt

# 3. Configure environment
# Edit Backend/.env and add your OpenAI API key

# 4. Run Backend
uvicorn app.main:app --reload --port 8000

# 5. Run Frontend (new terminal)
cd Frontend
npm install
npm run dev
```

Open http://localhost:5173 and you're ready to go!

---

## Detailed Guides

New to development? Follow these step-by-step guides:

| Guide                                                          | Description                              | Time   |
| -------------------------------------------------------------- | ---------------------------------------- | ------ |
| [📋 Prerequisites](./Prerequisites.md)                         | What software you need installed         | 10 min |
| [📥 Cloning & Setup](./Cloning-And-Setup.md)                   | How to clone the repository (Git basics) | 15 min |
| [🚀 Running Locally](./Running-Locally.md)                     | How to start the app on your machine     | 10 min |
| [⚙️ Environment Configuration](./Environment-Configuration.md) | API keys, local models, database setup   | 15 min |
| [🤝 Contributing](./Contributing.md)                           | How to submit your changes               | 10 min |

---

## Common Issues

### "ModuleNotFoundError: No module named 'xyz'"

You're missing a Python package. Run:

```bash
pip install -r requirements.txt
```

### "ANALYTICS_SERVICE_TOKEN environment variable not set"

You need to set your OpenAI API key. See [Environment Configuration](./Environment-Configuration.md).

### "Connection refused" on port 5432

The backend is trying to connect to PostgreSQL but you're using SQLite locally. Make sure `DATABASE_URL` is NOT set in your `.env` file.

### Frontend shows blank page

Make sure the backend is running on port 8000. The frontend expects the API at `http://localhost:8000`.

---

## Project Structure

```
📁 Agentic-Product-Sentiment-CapstoneMasters/
│
├── 📁 Backend/                 ← Python FastAPI backend
│   ├── 📁 app/
│   │   ├── 📄 main.py         ← FastAPI app entry point
│   │   ├── 📄 db.py           ← Database configuration
│   │   ├── 📁 routers/        ← API route handlers
│   │   ├── 📁 models/         ← SQLAlchemy models
│   │   ├── 📁 schemas/        ← Pydantic schemas
│   │   ├── 📁 agent/          ← AI agent tools
│   │   ├── 📁 llm/            ← LLM client (OpenAI/local)
│   │   └── 📁 scrapers/       ← Reddit scraping logic
│   ├── 📄 requirements.txt    ← Python dependencies
│   ├── 📄 Dockerfile          ← Docker build instructions
│   └── 📄 .env                ← Environment variables (create this)
│
├── 📁 Frontend/                ← React TypeScript frontend
│   ├── 📁 src/
│   │   ├── 📄 App.tsx         ← Main React component
│   │   ├── 📄 App.css         ← Styles
│   │   └── 📄 main.tsx        ← Entry point
│   ├── 📄 package.json        ← Node dependencies
│   └── 📄 vite.config.ts      ← Vite configuration
│
├── 📁 Start Here/              ← Documentation (you are here)
├── 📁 Docs/                    ← Additional documents
├── 📁 infra/                   ← Infrastructure configs
│
├── 📄 docker-compose.yml       ← Multi-container setup
├── 📄 README.md                ← Main project readme
└── 📄 LICENSE                  ← MIT License
```

---

## Need Help?

- 📧 Open an issue on [GitHub](https://github.com/MdInaam/Agentic-Product-Sentiment-CapstoneMasters/issues)
- 📖 Check the [Project Understanding](../1-Understanding-The-Project/README.md) docs for how things work

---

**[← Back to Start Here](../README.md)** | **[Next: Prerequisites →](./Prerequisites.md)**
