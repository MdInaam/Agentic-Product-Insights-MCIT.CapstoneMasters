# Azure Deployment & Setup Guide for Capstone Project

## Overview

This guide walks you through completing your Azure deployment for your Capstone Project. You've already set up the infrastructure (VMs, VNet, NSG), now we need to finalize the application deployment.

---

## Prerequisites Checklist

- ✅ Azure Account with active subscription
- ✅ 3 VMs created (Jumpbox Windows, Linux App VM, Windows AD Server)
- ✅ Virtual Network and Subnets configured
- ✅ Network Security Groups with appropriate inbound/outbound rules
- ✅ Docker images built and pushed to Docker Hub
- ✅ GitHub repository with code and Docker Compose
- ✅ $100 budget (no GPU resources - CPU only)

---

## Phase 1: Final Local Testing (Before Azure Deployment)

### Step 1.1: Create .env File Locally

```bash
# In project root: c:\Users\MDIna\CapstoneMasters\
cp .env.example .env
```

Edit `.env` with your values:

```
POSTGRES_USER=capstone_user
POSTGRES_PASSWORD=YourSecurePassword123!
POSTGRES_DB=capstone_db
DATABASE_URL=postgresql://capstone_user:YourSecurePassword123!@db:5432/capstone_db
VITE_API_BASE_URL=http://localhost:8000
MODEL_PATH=/app/models/LLM/Qwen2.5-7B-Instruct-Q6_K_L.gguf
```

### Step 1.2: Test Docker Build Locally

```bash
# Navigate to project root
cd c:\Users\MDIna\CapstoneMasters

# Build the images
docker-compose build

# Run the full stack
docker-compose up -d

# Check logs
docker-compose logs -f backend
docker-compose logs -f frontend

# Test the backend
curl http://localhost:8000/docs

# Test the frontend
# Open: http://localhost:3000
```

### Step 1.3: Test the Chat Endpoint

```bash
# Test that the model loads correctly
curl -X POST http://localhost:8000/chat/ \
  -H "Content-Type: application/json" \
  -d '{"message": "Hello, how are you?", "chat_session_id": "test-session-1"}'
```

### Step 1.4: Clean Up Before Rebuild

```bash
# Stop and remove containers
docker-compose down -v

# Remove old images if needed
docker image prune -a
```

---

## Phase 2: Push Updated Images to Docker Hub

### Step 2.1: Tag and Push Backend Image

```bash
# Build the latest backend image
docker build -t <your-docker-username>/capstone-backend:latest ./Backend

# Push to Docker Hub
docker push <your-docker-username>/capstone-backend:latest
```

### Step 2.2: Tag and Push Frontend Image

```bash
# Build the latest frontend image
docker build -t <your-docker-username>/capstone-frontend:latest ./Frontend

# Push to Docker Hub
docker push <your-docker-username>/capstone-frontend:latest
```

### Step 2.3: Update docker-compose.yml (Optional: For Azure)

If you want to use images from Docker Hub instead of building locally on Azure, update your `docker-compose.yml`:

```yaml
backend:
  image: <your-docker-username>/capstone-backend:latest
  # Instead of: build: ./Backend

frontend:
  image: <your-docker-username>/capstone-frontend:latest
  # Instead of: build: ...
```

---

## Phase 3: Azure Linux VM Deployment

### Step 3.1: SSH into Your Linux VM

Using VS Code or terminal:

```bash
# SSH to the Jumpbox first (Windows VM)
ssh azureuser@<jumpbox_ip>

# From Jumpbox, SSH to the Linux App VM (using private IP)
ssh azureuser@<linux_app_vm_private_ip>
```

Or directly (if your NSG allows):

```bash
ssh azureuser@<linux_app_vm_public_ip>
```

### Step 3.2: Install Docker on Linux VM

```bash
# Update packages
sudo apt-get update
sudo apt-get upgrade -y

# Install Docker
sudo apt-get install -y docker.io docker-compose

# Start Docker service
sudo systemctl start docker
sudo systemctl enable docker

# Add azureuser to docker group (to avoid sudo for docker commands)
sudo usermod -aG docker azureuser
newgrp docker
```

### Step 3.3: Clone Your Repository on Azure

```bash
# Install git if not present
sudo apt-get install -y git

# Clone your repository
cd /home/azureuser
git clone https://github.com/MdInaam/Agentic-Product-Sentiment-CapstoneMasters.git
cd Agentic-Product-Sentiment-CapstoneMasters
```

### Step 3.4: Create .env File on Azure

```bash
# Create .env from the example
cp .env.example .env

# Edit with your values
nano .env
```

Example content:

```
POSTGRES_USER=capstone_user
POSTGRES_PASSWORD=YourSecurePassword123!
POSTGRES_DB=capstone_db
DATABASE_URL=postgresql://capstone_user:YourSecurePassword123!@db:5432/capstone_db
VITE_API_BASE_URL=http://<your_azure_vm_ip>:8000
MODEL_PATH=/app/models/LLM/Qwen2.5-7B-Instruct-Q6_K_L.gguf
```

**Save and exit nano:** `Ctrl+X`, then `Y`, then `Enter`

### Step 3.5: Deploy with Docker Compose

```bash
# Navigate to project directory
cd /home/azureuser/Agentic-Product-Sentiment-CapstoneMasters

# Pull latest images or build locally
# Option A: Pull from Docker Hub (faster)
docker-compose pull

# Option B: Build locally on Azure (slower, but ensures latest code)
docker-compose build

# Start the application
docker-compose up -d

# Check status
docker-compose ps

# View logs
docker-compose logs -f
```

### Step 3.6: Verify Services are Running

```bash
# Check if containers are running
docker ps

# Check backend logs for model loading
docker-compose logs backend | tail -20

# Test the backend is accessible
curl -X GET http://localhost:8000/docs

# Test from outside the VM (on your local machine)
curl -X GET http://<linux_vm_ip>:8000/docs
```

---

## Phase 4: Database Setup

### Step 4.1: Initialize Database on Azure

The database will automatically initialize when Docker Compose starts. Verify:

```bash
# Connect to PostgreSQL container
docker-compose exec db psql -U capstone_user -d capstone_db

# List tables (should show your schema)
\dt

# Exit PostgreSQL
\q
```

### Step 4.2: Run Database Migrations (If Applicable)

If you have migration scripts:

```bash
# Execute migration script
docker-compose exec backend python -m alembic upgrade head

# Or manually run your migration script
docker-compose exec backend python /path/to/migration_script.py
```

---

## Phase 5: Configure Firewall & Network Security

### Step 5.1: Update Azure NSG Rules

In your Azure Portal:

1. Go to **Network Security Groups** → **Your NSG**
2. Add Inbound Rules:

   - **Rule 1:** Allow port 8000 (Backend API)

     - Source: Any or specific IP ranges
     - Destination Port: 8000
     - Protocol: TCP
     - Action: Allow

   - **Rule 2:** Allow port 3000 (Frontend)

     - Source: Any
     - Destination Port: 3000
     - Protocol: TCP
     - Action: Allow

   - **Rule 3:** Allow port 5432 (Database - only from app subnet)
     - Source: 10.0.1.0/24 (your app subnet)
     - Destination Port: 5432
     - Protocol: TCP
     - Action: Allow

3. Remove or restrict unnecessary rules

### Step 5.2: Verify VM Firewall (Linux)

```bash
# Check if UFW (Uncomplicated Firewall) is enabled
sudo ufw status

# If enabled, allow Docker ports
sudo ufw allow 8000/tcp
sudo ufw allow 3000/tcp
sudo ufw allow 5432/tcp
sudo ufw allow 22/tcp  # SSH
```

---

## Phase 6: Accessing Your Application

### From Local Machine:

```bash
# Backend API
curl -X GET http://<linux_vm_public_ip>:8000/docs

# Frontend (open in browser)
http://<linux_vm_public_ip>:3000
```

### From Windows Jumpbox:

```powershell
# RDP into Jumpbox first
# Then from Jumpbox, access via private IP
curl http://<linux_app_vm_private_ip>:8000/docs
```

---

## Phase 7: Testing the Full Application

### Test Backend Endpoints

```bash
# Health check
curl http://<your_ip>:8000/health

# Create a product
curl -X POST http://<your_ip>:8000/products \
  -H "Content-Type: application/json" \
  -d '{"name": "Test Product"}'

# Test chat endpoint with the model
curl -X POST http://<your_ip>:8000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "message": "What do you think about this product?",
    "chat_session_id": "test-session-1"
  }'
```

### Test Frontend

Open browser: `http://<your_ip>:3000`

- Navigate to different pages
- Test the chat interface
- Verify API calls are working

---

## Phase 8: Monitoring & Troubleshooting

### Check Container Logs

```bash
# All containers
docker-compose logs

# Specific container
docker-compose logs backend
docker-compose logs frontend
docker-compose logs db

# Follow logs in real-time
docker-compose logs -f backend
```

### Common Issues & Solutions

#### Issue 1: Model Not Found

**Error:** `FileNotFoundError: LLM model not found at /app/models/LLM/...`

**Solution:**

```bash
# Verify model exists in container
docker-compose exec backend ls -la /app/models/LLM/

# Check MODEL_PATH environment variable
docker-compose exec backend env | grep MODEL_PATH

# Verify volume mounting
docker inspect capstone_backend | grep -A 5 Mounts
```

#### Issue 2: Database Connection Error

**Error:** `could not connect to database`

**Solution:**

```bash
# Check if postgres is running
docker-compose ps

# Check postgres logs
docker-compose logs db

# Verify DATABASE_URL in .env
cat .env | grep DATABASE_URL
```

#### Issue 3: Port Already in Use

**Error:** `bind: address already in use`

**Solution:**

```bash
# Find process using the port
sudo lsof -i :8000

# Kill the process or change port in docker-compose.yml
docker-compose down
docker-compose up -d
```

---

## Phase 9: Cost Optimization for $100 Budget

### Current Setup:

- 3 x B1S VMs (low-cost, CPU-only)
- PostgreSQL Database (if using managed Azure Database)
- Storage for model files

### Cost-Saving Tips:

1. **Use Spot Instances** (if available for your VM type)
2. **Schedule VMs** - Stop VMs when not needed:

   ```bash
   # Via Azure CLI
   az vm deallocate --resource-group <rg-name> --name <vm-name>
   ```

3. **Monitor Costs** in Azure Portal:

   - Go to **Cost Management**
   - Set up budget alerts at $80

4. **Database**:

   - Keep using PostgreSQL in container (not Azure managed DB)
   - This saves ~$15-20/month

5. **Storage**:
   - Use local storage first
   - Consider Azure Blob Storage if you need shared storage

---

## Phase 10: Production Hardening (Optional)

### Add SSL/TLS Certificate

```bash
# Option 1: Self-signed (for testing)
openssl req -x509 -newkey rsa:4096 -nodes -out cert.pem -keyout key.pem -days 365

# Option 2: Let's Encrypt (requires domain name)
# Use Certbot with your domain
```

### Add Environment Variable Secrets

```bash
# Use Azure Key Vault for sensitive data
# (Advanced topic - implement later if needed)
```

### Setup Auto-Restart on Failure

```bash
# Update docker-compose.yml
services:
  backend:
    restart: unless-stopped
  frontend:
    restart: unless-stopped
  db:
    restart: unless-stopped
```

---

## Quick Reference: Common Commands on Azure VM

```bash
# SSH into Linux VM
ssh azureuser@<ip>

# Start application
cd ~/Agentic-Product-Sentiment-CapstoneMasters
docker-compose up -d

# Stop application
docker-compose down

# View logs
docker-compose logs -f

# Restart a service
docker-compose restart backend

# Update code from GitHub
git pull origin main
docker-compose build
docker-compose up -d

# Check disk space
df -h

# Monitor resources
top
```

---

## Next Steps

1. ✅ Test locally with updated code
2. ✅ Push images to Docker Hub
3. ✅ Deploy on Azure Linux VM
4. ✅ Test all endpoints
5. ✅ Set up monitoring
6. ✅ Document any changes
7. ✅ Prepare for presentation

---

## Support & Resources

- **Azure Docs:** https://docs.microsoft.com/azure
- **Docker Docs:** https://docs.docker.com
- **FastAPI Docs:** https://fastapi.tiangolo.com
- **PostgreSQL Docs:** https://www.postgresql.org/docs

---

Good luck with your deployment! 🚀
