# 🚀 Azure Deployment Checklist

## Pre-Deployment Verification

### Local Testing (Do This First!)

- [ ] Clone/pull latest code from GitHub
- [ ] Copy `.env.example` to `.env`
- [ ] Edit `.env` with local values
- [ ] Run `docker-compose build` successfully
- [ ] Run `docker-compose up -d` successfully
- [ ] Verify containers are running: `docker-compose ps`
- [ ] Check backend logs: `docker-compose logs backend`
- [ ] Test backend API: `curl http://localhost:8000/docs`
- [ ] Test chat endpoint with a message
- [ ] Test frontend at `http://localhost:3000`
- [ ] Stop containers: `docker-compose down`

### Azure Infrastructure Verification

- [ ] 3 VMs created and running
  - [ ] Jumpbox Windows VM
  - [ ] Linux App VM
  - [ ] Windows AD Server VM
- [ ] Virtual Network configured
- [ ] Subnets created
- [ ] Network Security Groups (NSG) configured
  - [ ] Inbound rule for SSH (port 22)
  - [ ] Inbound rule for HTTP (port 80)
  - [ ] Inbound rule for Backend API (port 8000)
  - [ ] Inbound rule for Frontend (port 3000)
  - [ ] Inbound rule for Database (port 5432 - internal only)
- [ ] Linux VM has public IP assigned
- [ ] Can ping Linux VM from your machine
- [ ] Can SSH to Linux VM: `ssh azureuser@<ip>`

### Code Changes Verification

- [ ] `Backend/app/llm/client.py` updated with environment-aware loading
- [ ] `docker-compose.yml` has volume mount for models
- [ ] `docker-compose.yml` has MODEL_PATH environment variable
- [ ] `.env.example` created with template
- [ ] Dockerfile is clean and up-to-date
- [ ] No hardcoded paths in code

---

## Phase 1: Prepare for Azure Deployment

### Step 1.1: Final Local Test

```bash
# Navigate to project
cd c:\Users\MDIna\CapstoneMasters

# Quick test
docker-compose build
docker-compose up -d
sleep 5
docker-compose exec backend curl http://localhost:8000/docs
docker-compose down
```

**Expected Result**: All commands succeed, no errors in logs ✅

### Step 1.2: Commit Changes to GitHub

```bash
# Ensure all changes are committed
git status  # Should be clean
git add .
git commit -m "Fix model path and Azure setup"
git push origin main
```

**Expected Result**: Changes pushed to GitHub ✅

### Step 1.3: Optional - Push Images to Docker Hub

```bash
# Tag images
docker build -t <your-username>/capstone-backend:latest ./Backend
docker build -t <your-username>/capstone-frontend:latest ./Frontend

# Push
docker push <your-username>/capstone-backend:latest
docker push <your-username>/capstone-frontend:latest
```

**Expected Result**: Images available on Docker Hub ✅

---

## Phase 2: Deploy to Azure

### Step 2.1: SSH into Linux VM

```bash
# From Windows PowerShell
ssh azureuser@<your_azure_vm_ip>

# Expected: You're now logged into the Linux VM
```

**Expected Result**: Linux command prompt `azureuser@linux-app-vm:~$` ✅

### Step 2.2: Run Setup Script (Easiest Way)

```bash
# Option A: Automated (Recommended)
curl -fsSL https://raw.githubusercontent.com/MdInaam/Agentic-Product-Sentiment-CapstoneMasters/main/azure_setup.sh | bash

# Wait for completion (~5-10 minutes)
```

**Expected Result**: Setup completes, Docker is running ✅

### Step 2.3: Configure Environment Variables

```bash
# Edit .env file
nano .env

# Update these values:
# POSTGRES_PASSWORD=<secure_password>
# VITE_API_BASE_URL=http://<your_azure_vm_ip>:8000
# Keep MODEL_PATH as: /app/models/LLM/Qwen2.5-7B-Instruct-Q6_K_L.gguf

# Save: Ctrl+X, Y, Enter
```

**Expected Result**: .env file created and customized ✅

### Step 2.4: Start Application

```bash
# Navigate to project
cd /home/azureuser/Agentic-Product-Sentiment-CapstoneMasters

# Start containers
docker-compose up -d

# Wait for startup
sleep 10

# Check status
docker-compose ps

# View logs
docker-compose logs backend | tail -20
```

**Expected Result**: All containers running, no errors in logs ✅

---

## Phase 3: Verification

### Step 3.1: Test From Azure VM

```bash
# On the Azure VM, test locally
curl http://localhost:8000/docs
curl http://localhost:3000

# Both should respond without errors
```

**Expected Result**: Both return HTTP 200 ✅

### Step 3.2: Test Model Loading

```bash
# Check if model loaded successfully
docker-compose logs backend | grep -i "model\|llama"

# Should show: Model loaded, no FileNotFoundError
```

**Expected Result**: Model loaded successfully ✅

### Step 3.3: Test From Local Machine

```bash
# From your Windows PowerShell
curl http://<azure_vm_ip>:8000/docs
curl http://<azure_vm_ip>:3000

# Both should respond
```

**Expected Result**: Both endpoints accessible from local ✅

### Step 3.4: Test Chat Endpoint

```bash
# Test the chat functionality
curl -X POST http://<azure_vm_ip>:8000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Hello, test message",
    "chat_session_id": "test-1"
  }'

# Should get a response from the model
# First request may take 1-5 minutes
```

**Expected Result**: Chat endpoint works, model responds ✅

### Step 3.5: Test Frontend UI

```bash
# Open in browser
http://<azure_vm_ip>:3000

# Navigate pages and test chat
# Verify API calls are working
```

**Expected Result**: Frontend loads and functions correctly ✅

---

## Phase 4: Production Hardening

### Step 4.1: Update NSG Rules (Azure Portal)

```
Security Rules to Add/Verify:

1. Allow SSH (port 22):
   - Source: Your IP or specific range
   - Destination Port: 22
   - Action: Allow

2. Allow Backend API (port 8000):
   - Source: Any or specific IPs
   - Destination Port: 8000
   - Action: Allow

3. Allow Frontend (port 3000):
   - Source: Any
   - Destination Port: 3000
   - Action: Allow

4. Deny unnecessary ports:
   - Review and remove unused rules
```

### Step 4.2: Add Auto-Restart

```bash
# Edit docker-compose.yml on Azure VM
nano docker-compose.yml

# Change to:
services:
  backend:
    restart: unless-stopped
  frontend:
    restart: unless-stopped
  db:
    restart: unless-stopped

# Save and apply
docker-compose up -d
```

### Step 4.3: Setup Monitoring

```bash
# Check costs in Azure Portal:
# - Cost Management > Cost Analysis
# - Set budget alert at $80

# Monitor in terminal:
docker stats  # Real-time resource usage
```

### Step 4.4: Backup Database

```bash
# Create database backup
docker-compose exec db pg_dump -U capstone_user capstone_db > backup.sql

# Store safely (download to local machine)
```

---

## Phase 5: Maintenance

### Daily Checks

```bash
# SSH into VM
ssh azureuser@<azure_vm_ip>

# Check services running
docker-compose ps

# View recent logs
docker-compose logs --tail=50

# Check disk space
df -h
```

### Weekly Tasks

- [ ] Check Azure cost portal
- [ ] Review logs for errors
- [ ] Test endpoints manually
- [ ] Backup database
- [ ] Check for GitHub updates

### Monthly Tasks

- [ ] Update system packages: `sudo apt-get update && sudo apt-get upgrade`
- [ ] Review and clean old Docker images
- [ ] Check NSG rules and security
- [ ] Full system health check

---

## Troubleshooting Quick Reference

### Model Not Loading

```bash
# Check 1
docker-compose exec backend ls -la /app/models/LLM/

# Check 2
docker-compose exec backend env | grep MODEL_PATH

# Check 3
docker-compose logs backend | grep -i error
```

**Solution**: Refer to `MODEL_PATH_FIX.md`

### Can't SSH to VM

```bash
# Check 1: Ping VM
ping <azure_vm_ip>

# Check 2: Check NSG rules in Azure Portal
# Allow port 22 (SSH)

# Check 3: Verify public IP
az vm list-ip-addresses
```

### Services Not Starting

```bash
# Check logs
docker-compose logs

# Restart services
docker-compose restart

# Full restart
docker-compose down
docker-compose up -d
```

### Disk Space Issues

```bash
# Check usage
df -h

# Clean Docker
docker system prune -a

# View model file sizes
ls -lh /app/models/LLM/
```

---

## Success Criteria ✅

Your deployment is successful when:

- [x] All containers running (`docker-compose ps`)
- [x] Model loads without error (check logs)
- [x] Backend API accessible: `http://<ip>:8000/docs`
- [x] Frontend accessible: `http://<ip>:3000`
- [x] Chat endpoint responds with model inference
- [x] All 3 VMs healthy in Azure Portal
- [x] NSG rules properly configured
- [x] Cost under $100/month

---

## Emergency Contacts / Resources

- **Azure Support**: https://portal.azure.com/support
- **Docker Issues**: https://github.com/moby/moby/issues
- **FastAPI Help**: https://fastapi.tiangolo.com
- **Your GitHub Repo**: https://github.com/MdInaam/Agentic-Product-Sentiment-CapstoneMasters

---

## Notes for Your Presentation

**Deployment Achievements:**

- Set up 3 VMs with proper networking in Azure
- Containerized full-stack application (Frontend, Backend, Database)
- Implemented environment-aware model loading for flexibility
- Created automated deployment scripts
- Maintained $100 budget with no GPU resources

**Technical Highlights:**

- Docker Compose for multi-container orchestration
- FastAPI backend with LLM integration
- React frontend with API integration
- PostgreSQL for production database
- Azure Virtual Network for secure communication

**Challenges Overcome:**

- Model path mismatch between local and Docker environments
- Fixed by implementing environment variables and volume mounting
- Tested locally before Azure deployment

---

## Final Reminders

1. ⚠️ Keep `.env` file secure - never commit to GitHub
2. ⚠️ First model load takes 1-5 minutes - be patient!
3. ⚠️ Monitor Azure costs weekly
4. ⚠️ Back up your database regularly
5. ⚠️ Keep system packages updated
6. ⚠️ Document any custom changes you make

---

**You're ready to deploy! Good luck! 🚀**

Document Version: 1.0
Last Updated: December 8, 2025
