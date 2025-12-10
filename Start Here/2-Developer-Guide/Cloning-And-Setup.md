# 📥 Cloning & Setup

**Step-by-step guide to get the code on your machine.**

---

## 📖 Table of Contents

1. [What is Git & Cloning?](#what-is-git--cloning)
2. [Clone the Repository](#clone-the-repository)
3. [Set Up the Backend](#set-up-the-backend)
4. [Set Up the Frontend](#set-up-the-frontend)
5. [Troubleshooting](#troubleshooting)

---

## What is Git & Cloning?

**Git** is a version control system that tracks changes to code. **Cloning** means downloading a copy of the code from GitHub to your computer.

```
GitHub Repository (cloud)          Your Computer (local)
        │                                  │
        │  ─────── git clone ──────────►   │
        │                                  │
        │  ◄────── git push ───────────    │
        │                                  │
```

---

## Clone the Repository

### Step 1: Open Terminal/PowerShell

**Windows:** Press `Win + X` → Select "Windows PowerShell" or "Terminal"

**macOS:** Press `Cmd + Space` → Type "Terminal" → Press Enter

**Linux:** Press `Ctrl + Alt + T`

### Step 2: Navigate to Your Projects Folder

```bash
# Windows
cd C:\Users\YourName\Projects

# macOS/Linux
cd ~/Projects

# If the folder doesn't exist, create it:
mkdir Projects
cd Projects
```

### Step 3: Clone the Repository

```bash
git clone https://github.com/MdInaam/Agentic-Product-Sentiment-CapstoneMasters.git
```

You should see:

```
Cloning into 'Agentic-Product-Sentiment-CapstoneMasters'...
remote: Enumerating objects: 1234, done.
remote: Counting objects: 100% (1234/1234), done.
remote: Compressing objects: 100% (567/567), done.
Receiving objects: 100% (1234/1234), 5.67 MiB | 10.00 MiB/s, done.
Resolving deltas: 100% (789/789), done.
```

### Step 4: Enter the Project Folder

```bash
cd Agentic-Product-Sentiment-CapstoneMasters
```

### Step 5: Verify the Clone

```bash
# List all files
ls

# You should see:
# Backend/  Frontend/  Start Here/  README.md  docker-compose.yml  ...
```

---

## Set Up the Backend

### Step 1: Navigate to Backend Folder

```bash
cd Backend
```

### Step 2: Create a Virtual Environment

A virtual environment keeps this project's Python packages separate from other projects.

**Windows (PowerShell):**

```powershell
python -m venv .venv
```

**macOS/Linux:**

```bash
python3 -m venv .venv
```

### Step 3: Activate the Virtual Environment

**Windows (PowerShell):**

```powershell
.\.venv\Scripts\Activate.ps1
```

> **Note:** If you get a "script execution disabled" error, run:
>
> ```powershell
> Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
> ```

**macOS/Linux:**

```bash
source .venv/bin/activate
```

You should see `(.venv)` at the start of your command line:

```
(.venv) PS C:\Users\YourName\Projects\Agentic-Product-Sentiment-CapstoneMasters\Backend>
```

### Step 4: Install Python Dependencies

```bash
pip install -r requirements.txt
```

This installs all required Python packages (FastAPI, SQLAlchemy, OpenAI, etc.)

You should see many packages being installed:

```
Collecting fastapi==0.109.0
  Downloading fastapi-0.109.0-py3-none-any.whl
Collecting uvicorn==0.27.0
  ...
Successfully installed fastapi-0.109.0 uvicorn-0.27.0 ...
```

### Step 5: Create Environment File

Create a file called `.env` in the `Backend` folder:

**Windows (PowerShell):**

```powershell
New-Item -Path .env -ItemType File
```

**macOS/Linux:**

```bash
touch .env
```

Open the file in a text editor and add:

```env
# OpenAI API Key (required for AI features)
ANALYTICS_SERVICE_TOKEN=your-openai-api-key-here

# Leave commented to use SQLite locally (recommended for development)
# DATABASE_URL=postgresql://postgres:postgres@localhost:5432/capstone
```

> 📝 **See [Environment Configuration](./Environment-Configuration.md) for detailed setup options.**

---

## Set Up the Frontend

### Step 1: Open a New Terminal

Keep the backend terminal open and open a new one.

### Step 2: Navigate to Frontend Folder

```bash
cd path/to/Agentic-Product-Sentiment-CapstoneMasters/Frontend
```

### Step 3: Install Node Dependencies

```bash
npm install
```

This installs all required JavaScript packages (React, TypeScript, Vite, etc.)

You should see:

```
added 234 packages in 15s
```

---

## ✅ Setup Complete!

Your project structure should now look like:

```
📁 Agentic-Product-Sentiment-CapstoneMasters/
│
├── 📁 Backend/
│   ├── 📁 .venv/              ← Virtual environment (created)
│   ├── 📄 .env                ← Environment variables (created)
│   └── ...
│
├── 📁 Frontend/
│   ├── 📁 node_modules/       ← Node packages (created)
│   └── ...
│
└── ...
```

---

## Troubleshooting

### "git: command not found"

Git is not installed. See [Prerequisites](./Prerequisites.md).

### "python: command not found"

Python is not installed or not in PATH. See [Prerequisites](./Prerequisites.md).

### "npm: command not found"

Node.js is not installed. See [Prerequisites](./Prerequisites.md).

### "pip: command not found"

Make sure your virtual environment is activated. The prompt should show `(.venv)`.

### Permission denied when activating venv (Windows)

Run this command first:

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

### "SSL: CERTIFICATE_VERIFY_FAILED" on macOS

Run:

```bash
/Applications/Python\ 3.11/Install\ Certificates.command
```

---

**[← Back to Prerequisites](./Prerequisites.md)** | **[Next: Running Locally →](./Running-Locally.md)**
