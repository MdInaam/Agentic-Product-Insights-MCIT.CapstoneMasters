# 🚀 Running Locally

**How to start the application on your machine.**

---

## 📖 Table of Contents

1. [Quick Start](#quick-start)
2. [Starting the Backend](#starting-the-backend)
3. [Starting the Frontend](#starting-the-frontend)
4. [Accessing the Application](#accessing-the-application)
5. [Stopping the Application](#stopping-the-application)

---

## Quick Start

You need **two terminal windows** running simultaneously:

| Terminal 1               | Terminal 2            |
| ------------------------ | --------------------- |
| Backend (Python/FastAPI) | Frontend (React/Vite) |
| Port 8000                | Port 5173             |

---

## Starting the Backend

### Step 1: Open Terminal and Navigate to Backend

```bash
cd path/to/Agentic-Product-Sentiment-CapstoneMasters/Backend
```

### Step 2: Activate Virtual Environment

**Windows (PowerShell):**

```powershell
.\.venv\Scripts\Activate.ps1
```

**macOS/Linux:**

```bash
source .venv/bin/activate
```

You should see `(.venv)` in your prompt.

### Step 3: Start the Backend Server

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

**What this command does:**

- `uvicorn` — ASGI server that runs FastAPI
- `app.main:app` — The FastAPI application to run
- `--reload` — Auto-restart when code changes
- `--host 0.0.0.0` — Accept connections from any IP
- `--port 8000` — Listen on port 8000

**Expected output:**

```
INFO:     Will watch for changes in these directories: ['C:\...\Backend']
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
INFO:     Started reloader process [12345]
INFO:     Started server process [12346]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
```

### Step 4: Verify Backend is Running

Open a browser and go to: http://localhost:8000/docs

You should see the **FastAPI Swagger UI** with all available endpoints.

---

## Starting the Frontend

### Step 1: Open a NEW Terminal

Keep the backend terminal running and open another one.

### Step 2: Navigate to Frontend

```bash
cd path/to/Agentic-Product-Sentiment-CapstoneMasters/Frontend
```

### Step 3: Start the Development Server

```bash
npm run dev
```

**Expected output:**

```
  VITE v5.0.0  ready in 500 ms

  ➜  Local:   http://localhost:5173/
  ➜  Network: http://192.168.1.100:5173/
  ➜  press h + enter to show help
```

---

## Accessing the Application

| Service                  | URL                         | Purpose             |
| ------------------------ | --------------------------- | ------------------- |
| **Frontend**             | http://localhost:5173       | Main application UI |
| **Backend API**          | http://localhost:8000       | REST API            |
| **API Documentation**    | http://localhost:8000/docs  | Swagger UI          |
| **Alternative API Docs** | http://localhost:8000/redoc | ReDoc UI            |

### What You Should See

1. **Frontend (localhost:5173):**

   - Chat panel on the left
   - Dashboard on the right
   - Product selector at the top

2. **Backend Swagger (localhost:8000/docs):**
   - List of all API endpoints
   - Ability to test endpoints directly

---

## Stopping the Application

### Stop Frontend

In the frontend terminal, press `Ctrl + C`

### Stop Backend

In the backend terminal, press `Ctrl + C`

---

## Running with Docker (Alternative)

If you prefer Docker, you can run everything with one command:

```bash
cd Agentic-Product-Sentiment-CapstoneMasters
docker compose up --build
```

This starts:

- Frontend on port 3000
- Backend on port 8000
- PostgreSQL on port 5432

Stop with `Ctrl + C` or `docker compose down`

---

## Terminal Layout Tip

For best experience, arrange your terminals like this:

```
┌─────────────────────────────────────────────────────────────────┐
│                         VS Code                                  │
├───────────────────────────────┬─────────────────────────────────┤
│                               │                                 │
│       Code Editor             │      Terminal 1: Backend        │
│                               │      uvicorn app.main:app ...   │
│                               │                                 │
│                               ├─────────────────────────────────┤
│                               │                                 │
│                               │      Terminal 2: Frontend       │
│                               │      npm run dev                │
│                               │                                 │
└───────────────────────────────┴─────────────────────────────────┘
```

VS Code has a built-in terminal. Press `` Ctrl + ` `` to open it, and click the `+` icon to add more terminals.

---

## Troubleshooting

### "Address already in use" (Port 8000)

Something else is using port 8000. Either:

- Stop the other process
- Use a different port: `uvicorn app.main:app --reload --port 8001`

### "ANALYTICS_SERVICE_TOKEN environment variable not set"

You need to configure your OpenAI API key. See [Environment Configuration](./Environment-Configuration.md).

### "connection to server at 'localhost' port 5432 failed"

The backend is trying to use PostgreSQL but you have SQLite configured. Make sure `DATABASE_URL` is NOT set in your `.env` file.

### Frontend shows "Network Error"

The backend isn't running. Start it first, then refresh the frontend.

### Changes not showing up

- **Backend:** Should auto-reload with `--reload` flag
- **Frontend:** Should auto-reload with Vite HMR
- Try hard refresh: `Ctrl + Shift + R`

---

**[← Back to Cloning & Setup](./Cloning-And-Setup.md)** | **[Next: Environment Configuration →](./Environment-Configuration.md)**
