# Quick Reference Card - Capstone Azure Deployment

## Files You Modified/Created

```
Modified:
✅ Backend/app/llm/client.py          - Environment-aware model loading
✅ docker-compose.yml                  - Volume mount + MODEL_PATH env var
✅ Backend/Dockerfile                  - Cleaned up

Created:
✅ .env.example                        - Configuration template
✅ AZURE_DEPLOYMENT_GUIDE.md           - Complete 10-phase guide (80+ sections)
✅ MODEL_PATH_FIX.md                   - Model troubleshooting guide
✅ SETUP_SUMMARY.md                    - Overview and quick start
✅ DEPLOYMENT_CHECKLIST.md             - Pre-deployment verification
✅ azure_setup.sh                      - Linux VM setup automation
✅ azure_setup_from_windows.ps1        - Windows user guide
```

---

## Critical Model Path Fix

### What Was Wrong

```python
# OLD: Hardcoded relative path
base_dir = Path(__file__).resolve().parent.parent
model_path = base_dir / "models" / "LLM" / "Qwen2.5-7B-Instruct-Q6_K_L.gguf"
# Result: /app/app/models/LLM/... ❌ WRONG
```

### What We Fixed

```python
# NEW: Environment-aware with fallbacks
model_path_env = os.getenv("MODEL_PATH")
if model_path_env:
    model_path = Path(model_path_env)
else:
    docker_path = Path("/app/models/LLM/Qwen2.5-7B-Instruct-Q6_K_L.gguf")
    if docker_path.exists():
        model_path = docker_path
    else:
        # Fallback to local path
        ...
# Result: Flexible path resolution ✅ CORRECT
```

### Docker Config Update

```yaml
backend:
  volumes:
    - ./Backend/app/models:/app/models
  environment:
    MODEL_PATH: /app/models/LLM/Qwen2.5-7B-Instruct-Q6_K_L.gguf
```

---

## 3-Step Local Testing

```bash
# Step 1: Setup
cd c:\Users\MDIna\CapstoneMasters
cp .env.example .env
# Edit .env

# Step 2: Build & Run
docker-compose build
docker-compose up -d

# Step 3: Verify
curl http://localhost:8000/docs
docker-compose logs -f backend
```

---

## 3-Step Azure Deployment

```bash
# Step 1: SSH
ssh azureuser@<your_azure_vm_ip>

# Step 2: Setup (Automated)
curl -fsSL https://raw.githubusercontent.com/MdInaam/Agentic-Product-Sentiment-CapstoneMasters/main/azure_setup.sh | bash

# Step 3: Configure & Deploy
nano .env  # Edit with Azure VM IP
docker-compose up -d
curl http://localhost:8000/docs
```

---

## Quick Commands Reference

### Local Development

```bash
# Build
docker-compose build

# Start
docker-compose up -d

# View logs
docker-compose logs -f backend

# Stop
docker-compose down

# Restart
docker-compose restart

# Test
curl http://localhost:8000/docs
```

### Azure Linux VM

```bash
# SSH
ssh azureuser@<ip>

# View services
docker-compose ps

# View logs
docker-compose logs backend

# Restart
docker-compose restart

# Update code
git pull origin main
docker-compose build
docker-compose up -d
```

### Model Troubleshooting

```bash
# Check file exists
docker-compose exec backend ls -la /app/models/LLM/

# Check env variable
docker-compose exec backend env | grep MODEL_PATH

# Check volume mount
docker inspect capstone_backend | grep -A 5 Mounts

# Check logs
docker-compose logs backend | tail -50
```

---

## Environment Variables Template

```bash
# Copy to .env and customize
POSTGRES_USER=capstone_user
POSTGRES_PASSWORD=YourSecurePassword123!
POSTGRES_DB=capstone_db
DATABASE_URL=postgresql://capstone_user:YourSecurePassword123!@db:5432/capstone_db
VITE_API_BASE_URL=http://localhost:8000
MODEL_PATH=/app/models/LLM/Qwen2.5-7B-Instruct-Q6_K_L.gguf
```

---

## Architecture Diagram

```
┌─────────────────────────────────┐
│   Your Local Computer           │
│  (Windows 10/11)                │
│                                 │
│  ┌─────────┐  ┌────────────┐   │
│  │Frontend │  │Backend API │   │
│  │:3000    │  │:8000       │   │
│  └─────────┘  └────────────┘   │
└──────────────────────────────────┘
              ↓
         Git Push
              ↓
┌─────────────────────────────────┐
│      GitHub Repository          │
│                                 │
│ Agentic-Product-Sentiment-...   │
└─────────────────────────────────┘
              ↓
         SSH + Git Pull
              ↓
┌─────────────────────────────────┐
│    Azure Virtual Network        │
│                                 │
│  ┌─────────────────────────┐   │
│  │  Linux App VM           │   │
│  │                         │   │
│  │  ┌─────────────────┐   │   │
│  │  │ Docker Services │   │   │
│  │  │                 │   │   │
│  │  │ Frontend:3000   │   │   │
│  │  │ Backend:8000    │   │   │
│  │  │ DB:5432         │   │   │
│  │  │ Model Files     │   │   │
│  │  └─────────────────┘   │   │
│  └─────────────────────────┘   │
│                                 │
│  ┌─────────────┐                │
│  │  Jumpbox    │ (RDP access)   │
│  └─────────────┘                │
└─────────────────────────────────┘
```

---

## Important Paths

### Local Machine

```
C:\Users\MDIna\CapstoneMasters\
├── .env
├── docker-compose.yml
├── Backend/
│   ├── Dockerfile
│   ├── app/
│   │   ├── llm/
│   │   │   └── client.py
│   │   └── models/LLM/
│   │       ├── Qwen2.5-7B-Instruct-Q6_K_L.gguf
│   │       └── Qwen_Qwen3-4B-Q8_0.gguf
│   └── requirements.txt
└── Frontend/
    └── ...
```

### Azure VM

```
/home/azureuser/
└── Agentic-Product-Sentiment-CapstoneMasters/
    ├── .env
    ├── docker-compose.yml
    └── Backend/
        └── app/
            └── models/LLM/
                └── (mounted at /app/models in container)
```

### Inside Container

```
/app/
├── app/
│   ├── llm/
│   │   └── client.py
│   ├── models/LLM/  (ignored)
│   └── ...
└── models/LLM/      (volume mount)
    └── Qwen2.5-7B-Instruct-Q6_K_L.gguf
```

---

## Testing Endpoints

```bash
# Backend API Docs
http://localhost:8000/docs          (Local)
http://<azure-ip>:8000/docs         (Azure)

# Frontend
http://localhost:3000               (Local)
http://<azure-ip>:3000              (Azure)

# Chat Endpoint
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Hello", "chat_session_id": "test"}'
```

---

## Troubleshooting Flowchart

```
Container won't start?
├─ Check logs: docker-compose logs
├─ Check ports: docker-compose ps
└─ Restart: docker-compose restart

Model not found?
├─ Check file: docker-compose exec backend ls /app/models/LLM/
├─ Check env var: docker-compose exec backend env | grep MODEL_PATH
└─ Check mount: docker inspect capstone_backend | grep Mounts

Can't connect to API?
├─ Check running: docker-compose ps
├─ Check port: netstat -an | grep 8000
├─ Check firewall: sudo ufw status
└─ Check Azure NSG rules

Database connection error?
├─ Check DB running: docker-compose ps
├─ Check .env: cat .env | grep DATABASE_URL
└─ Check logs: docker-compose logs db
```

---

## Budget Tracker ($100/month)

```
Current Azure Resources:
├── 3x B1S VMs (low-cost)       ~$30-40/month
├── Storage (models)            ~$5-10/month
├── Network traffic             ~$0-5/month
└── PostgreSQL (in container)   ~$0/month
                          ───────────────
                Total:           ~$35-55/month ✅

Cost Saving Tips:
✓ Stop VMs when not developing
✓ Use spot instances (70% discount)
✓ Monitor costs weekly in Azure Portal
✓ Set budget alert at $80
✓ Delete unused resources
```

---

## Common Issues & Fixes

| Issue              | Command                                       | Expected Result         |
| ------------------ | --------------------------------------------- | ----------------------- |
| Model not loading  | `docker-compose logs backend`                 | No FileNotFoundError    |
| Port in use        | `docker-compose down && docker-compose up -d` | Clean start             |
| Can't SSH          | Check NSG rule for port 22                    | SSH connection works    |
| API not responding | `docker-compose ps`                           | All containers running  |
| Slow response      | First request waits 1-5 min                   | Model loads into memory |
| Disk full          | `df -h`                                       | At least 10GB free      |

---

## Success Indicators ✅

After deployment, you should see:

```bash
# All containers running
$ docker-compose ps
NAME                      STATUS
capstone_frontend         Up 2 minutes
capstone_backend          Up 2 minutes
capstone_postgres         Up 2 minutes

# No errors in logs
$ docker-compose logs --tail=10
[No ERROR or FileNotFoundError messages]

# API responding
$ curl http://localhost:8000/docs
HTTP/1.1 200 OK
[Swagger UI loads]

# Frontend working
$ curl http://localhost:3000
HTTP/1.1 200 OK
[React app loads]

# Model loaded successfully
$ docker-compose logs backend | grep model
[Model loading messages without errors]
```

---

## Next Actions

1. ✅ Review all documentation above
2. ✅ Test locally with `docker-compose`
3. ✅ SSH into Azure Linux VM
4. ✅ Run Azure setup script
5. ✅ Verify all endpoints work
6. ✅ Monitor costs in Azure Portal
7. ✅ Prepare for presentation

---

**You've got this! 🚀**

Quick Links:

- 📘 Full Guide: `AZURE_DEPLOYMENT_GUIDE.md`
- 🔧 Model Fix: `MODEL_PATH_FIX.md`
- ✅ Checklist: `DEPLOYMENT_CHECKLIST.md`
- 📝 Summary: `SETUP_SUMMARY.md`

---

Created: December 8, 2025
Last Updated: December 8, 2025
