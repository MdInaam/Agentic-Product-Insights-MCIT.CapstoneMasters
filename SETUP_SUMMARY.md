# Azure Setup - What We Fixed & Next Steps

## Summary of Changes Made

### 1. **Fixed Model Path Issue** ✅

**Problem:** Backend was looking for model at `/app/app/models/LLM/Qwen2.5-7B-Instruct-Q6_K_L.gguf` but it didn't exist there.

**Solution:**

- Updated `Backend/app/llm/client.py` to be environment-aware
- Now checks: Environment variable → Docker standard path → Local dev path
- Added volume mounting in `docker-compose.yml`

**Files Modified:**

- `Backend/app/llm/client.py` - Enhanced model loading logic
- `docker-compose.yml` - Added volume mount and MODEL_PATH environment variable
- `Backend/Dockerfile` - Cleaned up comments

### 2. **Created Configuration Templates** ✅

- `.env.example` - Template for environment variables
- Documents all required settings for development and Azure deployment

### 3. **Created Comprehensive Guides** ✅

- **AZURE_DEPLOYMENT_GUIDE.md** - Complete 10-phase deployment guide

  - Local testing
  - Docker image management
  - Linux VM setup
  - Database configuration
  - Firewall rules
  - Troubleshooting

- **MODEL_PATH_FIX.md** - Detailed model loading troubleshooting

  - How the fix works
  - Verification steps
  - Common issues and solutions

- **azure_setup.sh** - Automated Linux VM setup script

  - One command to install all dependencies
  - Clones repo, sets up Docker, creates .env template

- **azure_setup_from_windows.ps1** - Windows PowerShell guide
  - Commands for Windows users
  - Testing procedures
  - Troubleshooting reference

---

## Quick Start - Next Steps

### Phase 1: Local Testing (15-30 minutes)

```bash
cd c:\Users\MDIna\CapstoneMasters

# Create .env file
cp .env.example .env

# Edit .env with your values
notepad .env

# Build and test
docker-compose build
docker-compose up -d

# Check if working
docker-compose logs -f backend

# Test endpoint
curl http://localhost:8000/docs
```

### Phase 2: Azure Deployment (30-45 minutes)

**Option A: Quick Setup (Recommended)**

```bash
# SSH into your Linux VM
ssh azureuser@<your_vm_ip>

# Run one-command setup
curl -fsSL https://raw.githubusercontent.com/MdInaam/Agentic-Product-Sentiment-CapstoneMasters/main/azure_setup.sh | bash

# Edit environment variables
nano .env

# Start application
docker-compose up -d
```

**Option B: Manual Setup**

```bash
# See AZURE_DEPLOYMENT_GUIDE.md Phase 3 for step-by-step instructions
```

### Phase 3: Verification

```bash
# SSH into Azure VM
ssh azureuser@<your_vm_ip>

# Check containers are running
docker-compose ps

# View logs
docker-compose logs -f

# Test from local machine
curl http://<vm_ip>:8000/docs
```

---

## Files You Should Know About

```
CapstoneMasters/
├── .env.example                      ← Copy to .env and edit
├── docker-compose.yml                ← Updated with volume mount
├── AZURE_DEPLOYMENT_GUIDE.md         ← Full 10-phase guide
├── MODEL_PATH_FIX.md                 ← Model troubleshooting
├── azure_setup.sh                    ← Linux setup automation
├── azure_setup_from_windows.ps1      ← Windows setup guide
├── Backend/
│   ├── Dockerfile                    ← Updated, cleaned up
│   ├── app/
│   │   ├── llm/
│   │   │   └── client.py            ← MAIN FIX: Environment-aware model loading
│   │   └── models/LLM/
│   │       ├── Qwen2.5-7B-Instruct-Q6_K_L.gguf
│   │       └── Qwen_Qwen3-4B-Q8_0.gguf
│   └── requirements.txt
├── Frontend/
│   └── ...
└── [Other project files]
```

---

## Architecture Overview

### Local Development

```
Your Computer
├── Frontend (React) -> http://localhost:3000
├── Backend (FastAPI) -> http://localhost:8000
├── Database (PostgreSQL) -> localhost:5432
└── Model Files -> mounted at /app/models in container
```

### Azure Deployment

```
Azure VNet
├── Jumpbox (Windows) - Entry point for RDP
├── Linux App VM - Runs all services
│   ├── Frontend (React) -> :3000
│   ├── Backend (FastAPI) -> :8000
│   ├── Database (PostgreSQL) -> :5432
│   └── Model Files -> mounted at /app/models
└── Network Security Groups - Control traffic
```

---

## Key Configuration

### Environment Variables

```bash
# Database
POSTGRES_USER=capstone_user
POSTGRES_PASSWORD=<your_secure_password>
POSTGRES_DB=capstone_db
DATABASE_URL=postgresql://capstone_user:<password>@db:5432/capstone_db

# API
VITE_API_BASE_URL=http://localhost:8000  # Local
# Or
VITE_API_BASE_URL=http://<azure_vm_ip>:8000  # Azure

# Model
MODEL_PATH=/app/models/LLM/Qwen2.5-7B-Instruct-Q6_K_L.gguf
```

### Docker Compose Features

- **Volume Mounts**: `./Backend/app/models` → `/app/models`
- **Environment Variables**: Passed from `.env` file
- **Port Mapping**:
  - Backend: 8000
  - Frontend: 3000
  - Database: 5432
- **Auto-restart**: Services restart if they fail

---

## Troubleshooting Guide

### Model Not Found Error

```bash
# Check 1: File exists
docker-compose exec backend ls -la /app/models/LLM/

# Check 2: Environment variable set
docker-compose exec backend env | grep MODEL_PATH

# Check 3: Volume mounted
docker inspect capstone_backend | grep -A 5 Mounts

# Check 4: Logs
docker-compose logs backend | grep -i model
```

### Port Already in Use

```bash
docker-compose down
docker-compose up -d
```

### Connection Issues

```bash
# From Azure VM, test connections
curl http://localhost:8000/docs
curl http://localhost:3000

# Check firewall
sudo ufw status
sudo ufw allow 8000/tcp
sudo ufw allow 3000/tcp
```

---

## Cost Management ($100 Budget)

### Current Setup (Estimated)

- 3x B1S VMs: ~$30-40/month
- 1x PostgreSQL in container: ~$0 (running in Docker)
- Storage: ~$5-10/month
- **Total: ~$35-50/month** ✅ Under budget

### Cost-Saving Tips

1. **Schedule VMs** - Stop when not developing
2. **Monitor spending** - Set up Azure alerts at $80
3. **Use spot instances** - 70% discount (if available)
4. **Delete unused resources** - Check Costs Management regularly

---

## Development Workflow

### Making Changes

```bash
# Local development
cd c:\Users\MDIna\CapstoneMasters

# Edit code
# ... make your changes ...

# Test locally
docker-compose up -d
docker-compose logs -f

# Commit to GitHub
git add .
git commit -m "Your changes"
git push origin main

# Deploy to Azure
ssh azureuser@<vm_ip>
cd ~/Agentic-Product-Sentiment-CapstoneMasters
git pull origin main
docker-compose build
docker-compose up -d
```

### Testing Endpoints

**Backend API Documentation**

```
http://localhost:8000/docs          (Local)
http://<vm_ip>:8000/docs            (Azure)
```

**Frontend UI**

```
http://localhost:3000               (Local)
http://<vm_ip>:3000                 (Azure)
```

---

## Next Milestones

- [ ] Phase 1: Test local setup with fixed model paths
- [ ] Phase 2: Push updated images to Docker Hub (optional)
- [ ] Phase 3: Deploy to Azure Linux VM
- [ ] Phase 4: Configure NSG firewall rules
- [ ] Phase 5: Test all endpoints work
- [ ] Phase 6: Set up monitoring/alerts
- [ ] Phase 7: Prepare documentation for presentation
- [ ] Phase 8: Final testing and verification

---

## Important Notes

1. **Model Loading Time**: First request takes 1-5 minutes (model loads into memory)
2. **CPU Usage**: Model inference on CPU takes 30-60 seconds per request
3. **Memory**: Ensure VM has at least 4GB RAM (B2S recommended for production)
4. **Disk Space**: Need 10-15GB for both model files + OS
5. **Security**: Keep `.env` file out of Git (use `.gitignore`)

---

## Support Resources

- **Azure Documentation**: https://docs.microsoft.com/azure
- **Docker Documentation**: https://docs.docker.com
- **FastAPI Documentation**: https://fastapi.tiangolo.com
- **PostgreSQL Documentation**: https://www.postgresql.org/docs

---

## Questions or Issues?

1. Check the relevant guide:

   - Model issues → `MODEL_PATH_FIX.md`
   - Deployment → `AZURE_DEPLOYMENT_GUIDE.md`
   - Windows setup → `azure_setup_from_windows.ps1`

2. Review logs:

   ```bash
   docker-compose logs
   docker-compose logs backend
   docker-compose logs frontend
   docker-compose logs db
   ```

3. Test connectivity:
   ```bash
   curl http://localhost:8000/health
   curl http://localhost:3000
   ```

---

**Good luck with your Azure deployment! 🚀**

Last Updated: December 8, 2025
