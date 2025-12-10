# ⚙️ Environment Configuration

**How to configure API keys, models, and database settings.**

---

## 📖 Table of Contents

1. [The .env File](#the-env-file)
2. [OpenAI API Setup](#openai-api-setup)
3. [Local Model Setup](#local-model-setup)
4. [Database Configuration](#database-configuration)
5. [All Configuration Options](#all-configuration-options)

---

## The .env File

Environment configuration is stored in `Backend/.env`. This file is **not committed to Git** (it's in `.gitignore`) to keep your secrets safe.

### Create the File

If it doesn't exist, create it:

```bash
cd Backend
touch .env  # macOS/Linux
# or
New-Item -Path .env -ItemType File  # Windows PowerShell
```

### Basic Template

```env
# === AI Configuration ===
# Choose ONE of these options:

# Option 1: Use OpenAI API (recommended)
ANALYTICS_SERVICE_TOKEN=sk-your-openai-api-key-here

# Option 2: Use Local Model (no API key needed)
# USE_LOCAL_MODEL=true


# === Database Configuration ===
# Leave commented for SQLite (local development)
# Uncomment for PostgreSQL (production)
# DATABASE_URL=postgresql://postgres:postgres@localhost:5432/capstone


# === Optional Settings ===
# USE_MOCK_DATA=true  # Use fake Reddit data (for testing without scraping)
```

---

## OpenAI API Setup

### Why OpenAI?

The application uses AI for:

- **Chat Agent** — Understanding your questions and deciding what to do
- **Sentiment Analysis** — Classifying comments as positive/negative/neutral
- **SQL Generation** — Converting natural language to SQL queries

### Step 1: Get an API Key

1. Go to https://platform.openai.com/
2. Sign up or log in
3. Navigate to **API Keys** (https://platform.openai.com/api-keys)
4. Click **"Create new secret key"**
5. Copy the key (starts with `sk-`)

> ⚠️ **Important:** You'll only see the key once. Save it somewhere safe!

### Step 2: Add to .env

```env
ANALYTICS_SERVICE_TOKEN=sk-proj-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
```

> 📝 **Why "ANALYTICS_SERVICE_TOKEN"?**  
> We use a disguised variable name instead of `OPENAI_API_KEY` for security. If someone sees your code, they won't immediately know what this key is for.

### Step 3: Verify

Start the backend and send a chat message. If it works, you're set!

### Cost Considerations

- GPT-4o-mini is very affordable (~$0.15 per 1M input tokens)
- A typical chat session uses ~1000-5000 tokens
- Analyzing 100 comments costs approximately $0.01-0.05

---

## Local Model Setup

Don't want to use OpenAI? You can run a local LLM instead!

### Pros and Cons

| Aspect           | OpenAI API          | Local Model            |
| ---------------- | ------------------- | ---------------------- |
| **Cost**         | Pay per token       | Free                   |
| **Speed**        | Fast (cloud)        | Depends on hardware    |
| **Quality**      | Excellent           | Good (smaller models)  |
| **Privacy**      | Data sent to OpenAI | Everything stays local |
| **Requirements** | Internet + API key  | Powerful CPU/GPU       |

### Step 1: Download a Model

The project supports Qwen 2.5 models in GGUF format. Download one:

| Model                            | Size   | Quality | Download                                                              |
| -------------------------------- | ------ | ------- | --------------------------------------------------------------------- |
| **Qwen2.5-7B-Instruct-Q6_K_L**   | ~5.5GB | Best    | [HuggingFace](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct-GGUF)   |
| **Qwen2.5-3B-Instruct-Q5_K_M**   | ~2.1GB | Good    | [HuggingFace](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct-GGUF)   |
| **Qwen2.5-0.5B-Instruct-Q5_K_M** | ~400MB | Basic   | [HuggingFace](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF) |

### Step 2: Place the Model File

Put the downloaded `.gguf` file in:

```
Backend/app/models/LLM/
```

### Step 3: Configure .env

```env
# Enable local model
USE_LOCAL_MODEL=true

# Optional: Specify model path (if not in default location)
# MODEL_PATH=C:/path/to/your/model.gguf
```

### Step 4: Install llama-cpp-python

This should already be in `requirements.txt`, but if you have issues:

```bash
pip install llama-cpp-python
```

For GPU acceleration (NVIDIA):

```bash
CMAKE_ARGS="-DLLAMA_CUBLAS=on" pip install llama-cpp-python --force-reinstall --no-cache-dir
```

### Hardware Requirements

| Model Size | RAM Required | GPU VRAM | CPU Threads |
| ---------- | ------------ | -------- | ----------- |
| 0.5B       | 2GB          | 1GB      | 4+          |
| 3B         | 6GB          | 4GB      | 8+          |
| 7B         | 12GB         | 8GB      | 16+         |

---

## Database Configuration

### Local Development: SQLite (Default)

SQLite requires **zero configuration**. Just don't set `DATABASE_URL`:

```env
# DATABASE_URL is NOT set — SQLite will be used
# Data is stored in Backend/test.db
```

### Production: PostgreSQL

For production or if you want PostgreSQL locally:

```env
DATABASE_URL=postgresql://username:password@host:port/database
```

**Example for local PostgreSQL:**

```env
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/capstone
```

**Example for Docker Compose:**

```env
DATABASE_URL=postgresql://postgres:postgres@postgres:5432/capstone
```

---

## All Configuration Options

| Variable                  | Default       | Description                            |
| ------------------------- | ------------- | -------------------------------------- |
| `ANALYTICS_SERVICE_TOKEN` | (none)        | OpenAI API key                         |
| `USE_LOCAL_MODEL`         | `false`       | Use local Qwen model instead of OpenAI |
| `MODEL_PATH`              | (auto-detect) | Path to local GGUF model file          |
| `DATABASE_URL`            | SQLite        | PostgreSQL connection string           |
| `USE_MOCK_DATA`           | `false`       | Use fake Reddit data for testing       |

### Complete .env Example

```env
# === Production-like Setup ===
ANALYTICS_SERVICE_TOKEN=sk-proj-xxxxxxxxxxxxxxxxxxxxxxxxxxxxx
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/capstone

# === Local Development Setup ===
# ANALYTICS_SERVICE_TOKEN=sk-proj-xxxxxxxxxxxxxxxxxxxxxxxxxxxxx
# USE_LOCAL_MODEL=true
# (No DATABASE_URL = SQLite)

# === Testing/Demo Setup ===
# USE_LOCAL_MODEL=true
# USE_MOCK_DATA=true
# (No DATABASE_URL = SQLite)
```

---

## Switching Between Configurations

### Scenario 1: Full Cloud (Recommended for Production)

```env
ANALYTICS_SERVICE_TOKEN=sk-your-key
DATABASE_URL=postgresql://...
```

### Scenario 2: Full Local (Privacy-focused)

```env
USE_LOCAL_MODEL=true
# No DATABASE_URL (uses SQLite)
```

### Scenario 3: Hybrid (Development)

```env
ANALYTICS_SERVICE_TOKEN=sk-your-key
# No DATABASE_URL (uses SQLite)
```

### Scenario 4: Demo Mode (No External Dependencies)

```env
USE_LOCAL_MODEL=true
USE_MOCK_DATA=true
# No DATABASE_URL (uses SQLite)
```

---

## Troubleshooting

### "ANALYTICS_SERVICE_TOKEN environment variable not set"

You either:

1. Don't have a `.env` file
2. The `.env` file doesn't have `ANALYTICS_SERVICE_TOKEN`
3. You have `USE_LOCAL_MODEL=true` but the local model isn't working

### "Model file not found"

Check that your `.gguf` file is in the right location:

- `Backend/app/models/LLM/your-model.gguf`
- Or set `MODEL_PATH` to the full path

### "Not enough memory" with local model

Try a smaller model (0.5B instead of 7B) or use OpenAI API instead.

### "Connection refused to PostgreSQL"

Either:

1. PostgreSQL isn't running
2. Wrong connection string
3. Remove `DATABASE_URL` to use SQLite instead

---

**[← Back to Running Locally](./Running-Locally.md)** | **[Next: Contributing →](./Contributing.md)**
