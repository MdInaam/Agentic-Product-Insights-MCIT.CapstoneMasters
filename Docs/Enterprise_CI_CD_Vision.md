# Enterprise CI/CD Pipeline Vision

## How Professional Teams Would Extend This Infrastructure

---

## Current State vs. Enterprise Vision

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                    CURRENT STATE (What You Have)                                 │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                                  │
│   ┌─────────┐      ┌─────────┐      ┌─────────┐      ┌─────────┐               │
│   │ GitHub  │ ──── │ Manual  │ ──── │  App    │ ──── │ Grafana │               │
│   │  Repo   │ Push │ Deploy  │ SSH  │ Server  │      │ Monitor │               │
│   └─────────┘      └─────────┘      └─────────┘      └─────────┘               │
│                                                                                  │
│   ✅ Version Control                                                             │
│   ✅ Docker Containerization                                                     │
│   ✅ Infrastructure Monitoring                                                   │
│   ✅ Centralized Identity (AD)                                                   │
│   ✅ Secure Access (Jumpbox)                                                     │
│                                                                                  │
└─────────────────────────────────────────────────────────────────────────────────┘

                                    ▼

┌─────────────────────────────────────────────────────────────────────────────────┐
│                 ENTERPRISE VISION (Professional Extension)                       │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                                  │
│   ┌─────────┐      ┌─────────┐      ┌─────────┐      ┌─────────┐               │
│   │ GitHub  │ ──── │ GitHub  │ ──── │ Azure   │ ──── │Staging  │               │
│   │  Repo   │      │ Actions │      │Container│      │  Env    │               │
│   └─────────┘      └────┬────┘      │Registry │      └────┬────┘               │
│                         │           └─────────┘           │                     │
│                         │                                 │                     │
│                    ┌────▼────┐                       ┌────▼────┐               │
│                    │  Run    │                       │  Run    │               │
│                    │  Tests  │                       │  E2E    │               │
│                    └────┬────┘                       │  Tests  │               │
│                         │                            └────┬────┘               │
│                         ▼                                 │                     │
│                    ┌─────────┐                            │                     │
│                    │ Build   │                            │                     │
│                    │ Docker  │                            │                     │
│                    │ Images  │                            ▼                     │
│                    └────┬────┘                       ┌─────────┐               │
│                         │                            │  Prod   │               │
│                         ▼                            │  Deploy │               │
│                    ┌─────────┐                       └─────────┘               │
│                    │Push to  │                            │                     │
│                    │ACR      │                            ▼                     │
│                    └─────────┘                       ┌─────────┐               │
│                                                      │ Grafana │               │
│                                                      │ Monitor │               │
│                                                      └─────────┘               │
│                                                                                  │
└─────────────────────────────────────────────────────────────────────────────────┘
```

---

## What You Would Tell Professors

### "Here's Our Current Architecture and The Professional Path Forward"

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                         MATURITY MODEL                                           │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                                  │
│   LEVEL 1: Basic                    LEVEL 2: Intermediate                        │
│   ──────────────                    ───────────────────                         │
│   ☐ Code in folders                 ✅ Git version control                       │
│   ☐ Manual copy to server           ✅ Docker containers                         │
│   ☐ No monitoring                   ✅ Basic monitoring                          │
│   ☐ Shared passwords                ✅ Centralized identity (AD)                 │
│                                                                                  │
│                                                                                  │
│   LEVEL 3: Professional             LEVEL 4: Enterprise                          │
│   ────────────────────              ─────────────────                           │
│   ✅ Jumpbox security               ☐ Automated CI/CD                           │
│   ✅ Network segmentation           ☐ Blue/Green deployments                    │
│   ✅ Real-time dashboards           ☐ Auto-scaling                              │
│   ☐ Automated testing               ☐ Disaster recovery                         │
│                                                                                  │
│   ┌──────────────────────────────────────────────────────────────────────┐     │
│   │                    WE ARE HERE ────────────┐                          │     │
│   │                                            ▼                          │     │
│   │   Level 1 ────► Level 2 ────► [Level 3] ────► Level 4                │     │
│   │                                                                       │     │
│   └──────────────────────────────────────────────────────────────────────┘     │
│                                                                                  │
└─────────────────────────────────────────────────────────────────────────────────┘
```

---

## Proposed GitHub Actions Pipeline (Future Enhancement)

```yaml
# .github/workflows/deploy.yml
# This is what we WOULD implement for full automation

name: Deploy to Azure

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3

      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: "3.11"

      - name: Install dependencies
        run: |
          cd Backend
          pip install -r requirements.txt
          pip install pytest

      - name: Run backend tests
        run: |
          cd Backend
          pytest tests/

  build-and-push:
    needs: test
    runs-on: ubuntu-latest
    if: github.ref == 'refs/heads/main'
    steps:
      - uses: actions/checkout@v3

      - name: Login to Azure Container Registry
        uses: azure/docker-login@v1
        with:
          login-server: capstonecr.azurecr.io
          username: ${{ secrets.ACR_USERNAME }}
          password: ${{ secrets.ACR_PASSWORD }}

      - name: Build and push images
        run: |
          docker build -t capstonecr.azurecr.io/backend:${{ github.sha }} ./Backend
          docker build -t capstonecr.azurecr.io/frontend:${{ github.sha }} ./Frontend
          docker push capstonecr.azurecr.io/backend:${{ github.sha }}
          docker push capstonecr.azurecr.io/frontend:${{ github.sha }}

  deploy:
    needs: build-and-push
    runs-on: ubuntu-latest
    steps:
      - name: Deploy to VM
        uses: appleboy/ssh-action@v0.1.10
        with:
          host: 172.190.74.212
          username: azureuser
          key: ${{ secrets.SSH_PRIVATE_KEY }}
          script: |
            cd /home/azureuser/capstone
            docker-compose pull
            docker-compose up -d

      - name: Health check
        run: |
          sleep 30
          curl -f http://172.190.74.212:8000/health || exit 1
```

---

## Complete Enterprise Architecture Vision

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                    FULL ENTERPRISE ARCHITECTURE                                  │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                                  │
│                              INTERNET                                            │
│                                  │                                               │
│                                  ▼                                               │
│                         ┌───────────────┐                                       │
│                         │ Azure Front   │                                       │
│                         │ Door / WAF    │  ◄── DDoS Protection                  │
│                         └───────┬───────┘      SSL Termination                  │
│                                 │                                                │
│    ┌────────────────────────────┼────────────────────────────┐                  │
│    │                     Azure VNet                           │                  │
│    │  ┌─────────────────────────────────────────────────────┐│                  │
│    │  │              PUBLIC SUBNET (10.0.0.0/24)            ││                  │
│    │  │  ┌─────────┐  ┌─────────┐  ┌─────────────────────┐  ││                  │
│    │  │  │ App GW  │  │ Load    │  │ linux-app-vm        │  ││                  │
│    │  │  │ (WAF)   │──│Balancer │──│ ┌─────┐ ┌─────┐    │  ││                  │
│    │  │  └─────────┘  └─────────┘  │ │Front│ │Back │    │  ││                  │
│    │  │                            │ │end  │ │end  │    │  ││                  │
│    │  │                            │ └─────┘ └─────┘    │  ││                  │
│    │  │                            │       │            │  ││                  │
│    │  │                            │    ┌──▼──┐         │  ││                  │
│    │  │                            │    │ DB  │         │  ││                  │
│    │  │                            │    └─────┘         │  ││                  │
│    │  │                            └─────────────────────┘  ││                  │
│    │  └─────────────────────────────────────────────────────┘│                  │
│    │                                                          │                  │
│    │  ┌─────────────────────────────────────────────────────┐│                  │
│    │  │            MANAGEMENT SUBNET (10.0.1.0/24)          ││                  │
│    │  │  ┌──────────────┐   ┌──────────────┐                ││                  │
│    │  │  │ jumpbox-win11│   │ win-ad-server│                ││                  │
│    │  │  │              │───│              │                ││                  │
│    │  │  │  Secure      │   │  capstone    │                ││                  │
│    │  │  │  Entry Point │   │  .local      │                ││                  │
│    │  │  └──────────────┘   └──────────────┘                ││                  │
│    │  └─────────────────────────────────────────────────────┘│                  │
│    │                                                          │                  │
│    │  ┌─────────────────────────────────────────────────────┐│                  │
│    │  │           MONITORING SUBNET (10.0.2.0/24)           ││                  │
│    │  │  ┌──────────────┐   ┌──────────────┐                ││                  │
│    │  │  │ monitoring-vm│   │ Log Analytics│                ││                  │
│    │  │  │              │   │  Workspace   │                ││                  │
│    │  │  │ Prometheus   │   │              │                ││                  │
│    │  │  │ Grafana      │   │ Alerts       │                ││                  │
│    │  │  └──────────────┘   └──────────────┘                ││                  │
│    │  └─────────────────────────────────────────────────────┘│                  │
│    └──────────────────────────────────────────────────────────┘                  │
│                                                                                  │
└─────────────────────────────────────────────────────────────────────────────────┘
```

---

## Key Talking Points for Professors

### What We Implemented ✅

1. **4-VM Architecture** - Meets project requirements
2. **Active Directory** - Enterprise identity management
3. **Jumpbox Pattern** - Security best practice
4. **Prometheus + Grafana** - Industry-standard monitoring
5. **Docker Containers** - Modern deployment practice
6. **Network Segmentation** - Defense in depth

### What We Understand (Enterprise Extensions) 📚

1. **CI/CD Pipelines** - Showed GitHub Actions design
2. **Container Registries** - Azure ACR for image management
3. **Load Balancing** - Application Gateway / WAF
4. **Auto-scaling** - Handle traffic spikes
5. **Disaster Recovery** - Multi-region deployment

### Why This Matters 💡

> "This project demonstrates that we understand not just how to write code,
> but how to deploy, secure, and operate it in a real-world environment.
>
> The architecture we built mirrors what you'd see at companies like
> Microsoft, Amazon, or any enterprise running cloud workloads."

---

## Comparison: Hobby Project vs. Our Project

| Aspect          | Hobby Project     | Our Capstone                |
| --------------- | ----------------- | --------------------------- |
| Deployment      | Manual FTP upload | Docker + SSH                |
| Identity        | Shared passwords  | Active Directory            |
| Security        | Direct access     | Jumpbox pattern             |
| Monitoring      | Check manually    | Prometheus + Grafana        |
| Network         | Flat network      | Segmented subnets           |
| Version Control | Maybe             | GitHub with proper workflow |

---

_This document shows the professional trajectory of our infrastructure design._

_Document generated: December 8, 2025_
