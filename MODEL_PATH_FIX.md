# Model Path Troubleshooting Guide

## Problem Summary

Your application was failing with:

```
FileNotFoundError: LLM model not found at /app/app/models/LLM/Qwen2.5-7B-Instruct-Q6_K_L.gguf
```

The root cause was a path mismatch between where the code was looking for the model and where it actually was in the Docker container.

---

## What We Fixed

### 1. Updated `client.py`

Changed the model loading logic to be more flexible:

**Before (Brittle):**

```python
base_dir = Path(__file__).resolve().parent.parent
model_path = base_dir / "models" / "LLM" / "Qwen2.5-7B-Instruct-Q6_K_L.gguf"
```

This approach calculated paths assuming a specific directory structure, which failed in Docker.

**After (Flexible):**

```python
# Try 1: Use MODEL_PATH environment variable
# Try 2: Check Docker standard path: /app/models/LLM/Qwen2.5-7B-Instruct-Q6_K_L.gguf
# Try 3: Fall back to local development path
```

### 2. Updated `docker-compose.yml`

Added:

- Environment variable `MODEL_PATH`
- Volume mount for the models directory:
  ```yaml
  volumes:
    - ./Backend/app/models:/app/models
  ```

### 3. Created `.env.example`

Templates for configuration management.

---

## How the Model Loading Works Now

### Development Environment (Local)

1. Docker Compose mounts: `./Backend/app/models` → `/app/models`
2. Code checks environment variable `MODEL_PATH` first
3. If not set, checks `/app/models/LLM/Qwen2.5-7B-Instruct-Q6_K_L.gguf`
4. Falls back to local path: `Backend/app/models/LLM/Qwen2.5-7B-Instruct-Q6_K_L.gguf`

### Azure Deployment

1. Clone repo: models are at `/home/azureuser/.../Backend/app/models/LLM/`
2. Docker Compose mounts them to `/app/models`
3. Environment variable `MODEL_PATH=/app/models/LLM/Qwen2.5-7B-Instruct-Q6_K_L.gguf`
4. Code successfully loads from mounted volume

---

## Verification Steps

### Step 1: Verify Local File Structure

```bash
# Your local setup
ls -la Backend/app/models/LLM/
# Output should show:
# Qwen2.5-7B-Instruct-Q6_K_L.gguf
# Qwen_Qwen3-4B-Q8_0.gguf
```

### Step 2: Verify Docker Mount

```bash
# While containers are running
docker-compose exec backend ls -la /app/models/LLM/

# Should show the model files
```

### Step 3: Verify Environment Variable

```bash
# Check if MODEL_PATH is set
docker-compose exec backend printenv | grep MODEL_PATH

# Output should be:
# MODEL_PATH=/app/models/LLM/Qwen2.5-7B-Instruct-Q6_K_L.gguf
```

### Step 4: Test Model Loading

```bash
# Check backend logs for successful model loading
docker-compose logs backend | grep -i "model\|llama"

# Should show no errors during startup
```

### Step 5: Test Chat Endpoint

```bash
# Send a test request
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Hello, test message",
    "chat_session_id": "test-1"
  }'

# Should get a response without FileNotFoundError
```

---

## Troubleshooting Checklist

If you still get model loading errors:

### ❌ Model file doesn't exist locally

```bash
# Check if files exist
ls Backend/app/models/LLM/

# If not, copy them from:
# - Your download location
# - Or re-download from HuggingFace
```

### ❌ Volume mount not working

```bash
# Verify the mount
docker inspect capstone_backend | grep -A 10 "Mounts"

# Output should show:
# "Source": ".../Backend/app/models",
# "Destination": "/app/models"
```

### ❌ Wrong path in .env

```bash
# Check .env file
cat .env | grep MODEL_PATH

# Should be (for Docker):
# MODEL_PATH=/app/models/LLM/Qwen2.5-7B-Instruct-Q6_K_L.gguf
```

### ❌ Model path calculation still wrong

```bash
# Manually check inside container
docker-compose exec backend python -c "
from pathlib import Path
base_dir = Path('/app/app/llm').resolve().parent.parent
print(f'Base dir: {base_dir}')
print(f'Model path would be: {base_dir / \"models\" / \"LLM\" / \"Qwen2.5-7B-Instruct-Q6_K_L.gguf\"}')
"

# This should show the problem if path calculation is still wrong
```

---

## File Size Considerations

Your models are large files:

- `Qwen2.5-7B-Instruct-Q6_K_L.gguf`: ~3-5 GB
- `Qwen_Qwen3-4B-Q8_0.gguf`: ~2-3 GB

### For Azure Deployment:

The Linux VM needs enough disk space:

```bash
# Check available space on Azure VM
df -h

# You need at least 10-15 GB free for both models + OS + Docker overhead
```

If space is limited:

- Keep only one model file
- Delete the other one to save ~4GB

---

## Model Switching

If you want to use a different model:

### Option 1: Environment Variable

```bash
# In .env
MODEL_PATH=/app/models/LLM/Qwen_Qwen3-4B-Q8_0.gguf
```

### Option 2: Update Code

Edit `Backend/app/llm/client.py`:

```python
# Change the fallback filename
model_path = base_dir / "models" / "LLM" / "Qwen_Qwen3-4B-Q8_0.gguf"
```

Then rebuild:

```bash
docker-compose build
docker-compose up -d
```

---

## Performance Notes

- **CPU-only models** (no GPU): Load time ~1-5 minutes first request
- **Memory usage**: Ensure VM has at least 8GB RAM
- **Response time**: Each inference might take 30-60 seconds (CPU-based)

For Azure B1S VM (1 vCPU, 1GB RAM):

- ⚠️ May be tight for 7B model + other services
- Consider B2S (2 vCPU, 4GB RAM) if budget allows

---

## Next Steps

1. Verify model files exist locally
2. Test locally: `docker-compose up -d`
3. Check logs: `docker-compose logs backend`
4. Test endpoint: `curl http://localhost:8000/chat -X POST -H "Content-Type: application/json" -d '{"message": "Hi"}'`
5. If successful, proceed to Azure deployment

---

## Questions?

If you encounter issues:

1. Check all verification steps above
2. Review Azure DEPLOYMENT_GUIDE.md Phase 1
3. Check Docker logs for actual error messages
4. Verify file permissions: `chmod 644 Backend/app/models/LLM/*`
