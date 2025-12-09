# Professional DevOps Workflow

## Agentic Product Sentiment Analyzer - Enterprise Workflow Guide

---

## 1. Team Roles & Responsibilities

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           TEAM STRUCTURE                                     │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│   ┌─────────────────┐   ┌─────────────────┐   ┌─────────────────┐          │
│   │ Mohammad Inaam  │   │    Shanmuka     │   │   Yashwanth     │          │
│   │                 │   │   Vattimilli    │   │     Reddy       │          │
│   │ Lead Architect  │   │ Frontend Lead   │   │  DevOps Lead    │          │
│   │ & AI Engineer   │   │ & Database Lead │   │                 │          │
│   └────────┬────────┘   └────────┬────────┘   └────────┬────────┘          │
│            │                     │                     │                    │
│            ▼                     ▼                     ▼                    │
│   ┌─────────────────┐   ┌─────────────────┐   ┌─────────────────┐          │
│   │ - Backend API   │   │ - React UI      │   │ - Azure Setup   │          │
│   │ - LLM Integration│  │ - Charts/Graphs │   │ - Docker Config │          │
│   │ - Agent Logic   │   │ - PostgreSQL    │   │ - CI/CD Pipeline│          │
│   │ - API Design    │   │ - Data Models   │   │ - Monitoring    │          │
│   └─────────────────┘   └─────────────────┘   └─────────────────┘          │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Daily Development Workflow

### Step 1: Developer Starts Work (Morning)

```bash
# On developer's local machine
cd ~/CapstoneMasters
git pull origin main                    # Get latest code
code .                                  # Open VS Code
```

### Step 2: Make Code Changes

```bash
# Developer works on their feature
# Example: Mohammad working on LLM improvements
git checkout -b feature/improve-sentiment-analysis
# ... make changes ...
git add .
git commit -m "feat: improve sentiment analysis accuracy"
git push origin feature/improve-sentiment-analysis
```

### Step 3: Code Review (Team Collaboration)

```
┌─────────────────────────────────────────────────────────────────┐
│                    PULL REQUEST WORKFLOW                         │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│   Developer ──► Create PR ──► Team Reviews ──► Approve ──► Merge │
│                    │              │                              │
│                    │              ▼                              │
│                    │     ┌─────────────────┐                    │
│                    │     │ Code Review:    │                    │
│                    │     │ - Logic correct?│                    │
│                    │     │ - Tests pass?   │                    │
│                    │     │ - Security OK?  │                    │
│                    │     └─────────────────┘                    │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

### Step 4: Deploy to Azure (DevOps Lead)

```bash
# Yashwanth (DevOps Lead) deploys to production

# Option A: SSH directly to app server
ssh azureuser@172.190.74.212

# Option B: Go through jumpbox (more secure)
# 1. RDP to jumpbox: mstsc /v:20.51.227.46
# 2. From jumpbox, SSH to app server

# On the app server:
cd /home/azureuser/capstone
git pull origin main
docker-compose down
docker-compose up -d --build
docker ps  # Verify all containers running
```

### Step 5: Verify Deployment

```bash
# Check application health
curl http://localhost:8000/health
curl http://localhost:3000

# Check logs if issues
docker logs capstone_backend
docker logs capstone_frontend
```

### Step 6: Monitor in Grafana

```
Open browser: http://52.188.193.20:3000
Login: admin / admin123
Check dashboards:
  - CPU spike during deployment? ✓
  - Memory usage normal? ✓
  - No errors in logs? ✓
```

---

## 3. Infrastructure Management Workflow

### Active Directory Management

```
┌─────────────────────────────────────────────────────────────────┐
│                  AD MANAGEMENT WORKFLOW                          │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│   Need to add new team member?                                   │
│                                                                  │
│   1. RDP to Jumpbox (20.51.227.46)                              │
│   2. From Jumpbox, RDP to AD Server (10.0.1.4)                  │
│   3. Open "Active Directory Users and Computers"                │
│   4. Navigate to CapstoneTeam OU                                │
│   5. Right-click → New → User                                   │
│   6. Fill in details, set password                              │
│                                                                  │
│   PowerShell alternative:                                        │
│   New-ADUser -Name "New Person" -SamAccountName "nperson" \     │
│     -Path "OU=CapstoneTeam,DC=capstone,DC=local" \              │
│     -AccountPassword (ConvertTo-SecureString "Pass123!" \       │
│       -AsPlainText -Force) -Enabled $true                       │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

### Monitoring & Alerting Workflow

```
┌─────────────────────────────────────────────────────────────────┐
│                  MONITORING WORKFLOW                             │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│   Prometheus (Data Collection)                                   │
│   └──► Scrapes metrics every 15 seconds                         │
│        - CPU, Memory, Disk, Network                             │
│        - Application health endpoints                            │
│                                                                  │
│   Grafana (Visualization)                                        │
│   └──► Dashboards show:                                         │
│        - Real-time VM health                                    │
│        - Historical trends                                       │
│        - Alert status                                           │
│                                                                  │
│   Alert Flow (if configured):                                    │
│   Problem detected → Grafana Alert → Email/Slack → Team fixes   │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## 4. Incident Response Workflow

### When Something Goes Wrong

```
┌─────────────────────────────────────────────────────────────────┐
│                  INCIDENT RESPONSE                               │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│   1. DETECT                                                      │
│      │  - Grafana shows red alert                               │
│      │  - User reports issue                                    │
│      │  - Automated monitoring alert                            │
│      ▼                                                          │
│   2. ASSESS                                                      │
│      │  - Check Grafana dashboards                              │
│      │  - SSH to affected VM                                    │
│      │  - Review docker logs                                    │
│      ▼                                                          │
│   3. RESPOND                                                     │
│      │  - Restart containers: docker-compose restart            │
│      │  - Rollback code: git checkout <previous-commit>         │
│      │  - Scale resources: Azure Portal                         │
│      ▼                                                          │
│   4. RESOLVE                                                     │
│      │  - Verify fix in Grafana                                 │
│      │  - Test application functionality                        │
│      │  - Document incident                                     │
│      ▼                                                          │
│   5. POST-MORTEM                                                 │
│         - What happened?                                        │
│         - Why did it happen?                                    │
│         - How do we prevent it?                                 │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## 5. Security Workflow

### Secure Access Pattern

```
┌─────────────────────────────────────────────────────────────────┐
│                  SECURE ACCESS WORKFLOW                          │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│   NEVER DO:                                                      │
│   ✗ Share passwords in chat/email                               │
│   ✗ Use weak passwords                                          │
│   ✗ Leave RDP sessions open                                     │
│   ✗ Expose database ports to internet                           │
│                                                                  │
│   ALWAYS DO:                                                     │
│   ✓ Use SSH keys for Linux access                               │
│   ✓ Go through jumpbox for AD server                            │
│   ✓ Use strong, unique passwords                                │
│   ✓ Log out when done                                           │
│   ✓ Review access logs periodically                             │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

### Access Request Process

```
New team member needs access?

1. Request submitted to DevOps Lead (Yashwanth)
2. DevOps Lead creates AD account in capstone.local
3. DevOps Lead adds SSH key to linux VMs (if needed)
4. New member receives credentials securely
5. New member tests access through jumpbox
6. Access logged and documented
```

---

## 6. Demo Workflow for Professors

### The "Wow Factor" Demo Flow

```
┌─────────────────────────────────────────────────────────────────┐
│              IMPRESSIVE DEMO SEQUENCE (15 minutes)               │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│   PART 1: Show the Application (5 min)                          │
│   ─────────────────────────────────                             │
│   1. Open http://172.190.74.212:3000                            │
│   2. Search for a product (e.g., "iPhone 15")                   │
│   3. Show sentiment analysis results                            │
│   4. Demonstrate AI chat feature                                │
│   5. Show charts and visualizations                             │
│                                                                  │
│   PART 2: Show the Infrastructure (5 min)                       │
│   ─────────────────────────────────────                         │
│   1. Open Grafana: http://52.188.193.20:3000                    │
│   2. Show Infrastructure Dashboard                              │
│   3. Point out: "4 VMs, 2 subnets, real-time metrics"          │
│   4. Show CPU/Memory graphs moving in real-time                 │
│   5. Explain: "Prometheus collects, Grafana displays"          │
│                                                                  │
│   PART 3: Show Enterprise Features (5 min)                      │
│   ──────────────────────────────────────                        │
│   1. RDP to Jumpbox (show secure entry point)                   │
│   2. From Jumpbox, show AD Server access                        │
│   3. Open AD Users & Computers                                  │
│   4. Show team users: minaam, svattimilli, yreddy               │
│   5. Explain: "Centralized identity management"                 │
│                                                                  │
│   CLOSING STATEMENT:                                             │
│   "This is how real enterprises deploy applications -           │
│    with security, monitoring, and proper identity management."  │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## 7. Quick Reference Commands

### Deployment Commands

```bash
# SSH to app server
ssh azureuser@172.190.74.212

# Deploy latest code
cd /home/azureuser/capstone
git pull origin main
docker-compose up -d --build

# Check status
docker ps
docker logs capstone_backend -f
```

### Monitoring Commands

```bash
# SSH to monitoring server
ssh -i ~/.ssh/monitoring-vm_key.pem azureuser@52.188.193.20

# Check Prometheus
systemctl status prometheus

# Check Grafana
systemctl status grafana-server
```

### AD Management (PowerShell on AD Server)

```powershell
# List all domain users
Get-ADUser -Filter * -SearchBase "OU=CapstoneTeam,DC=capstone,DC=local"

# Create new user
New-ADUser -Name "New User" -SamAccountName "nuser" ...

# Reset password
Set-ADAccountPassword -Identity "minaam" -Reset
```

---

## 8. URLs Quick Reference

| Service     | URL                             | Credentials            |
| ----------- | ------------------------------- | ---------------------- |
| Frontend    | http://172.190.74.212:3000      | N/A                    |
| Backend API | http://172.190.74.212:8000      | N/A                    |
| API Docs    | http://172.190.74.212:8000/docs | N/A                    |
| Grafana     | http://52.188.193.20:3000       | admin / admin123       |
| Prometheus  | http://52.188.193.20:9090       | N/A                    |
| Jumpbox RDP | 20.51.227.46:3389               | Your credentials       |
| AD Server   | 10.0.1.4 (via jumpbox)          | CAPSTONE\Administrator |

---

_This workflow represents enterprise-grade DevOps practices applied to our capstone project._

_Document generated: December 8, 2025_
