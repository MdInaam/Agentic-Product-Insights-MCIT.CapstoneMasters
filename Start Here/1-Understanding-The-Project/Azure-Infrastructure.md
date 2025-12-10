# ☁️ Azure Infrastructure

**How the system is deployed on Microsoft Azure.**

---

## 📖 Table of Contents

1. [Architecture Overview](#architecture-overview)
2. [VM Inventory](#vm-inventory)
3. [Network Design](#network-design)
4. [Active Directory](#active-directory)
5. [Monitoring Stack](#monitoring-stack)
6. [Access Points](#access-points)

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         AZURE RESOURCE GROUP                                │
│                      (linux-app-vm-vnet VNet)                               │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                    DEFAULT SUBNET (10.0.0.0/24)                      │   │
│  │                                                                      │   │
│  │   ┌──────────────────────────────────────────────────────────────┐  │   │
│  │   │              linux-app-vm (Ubuntu 24.04)                      │  │   │
│  │   │              Public IP: 172.190.74.212                        │  │   │
│  │   │              Private IP: 10.0.0.4                             │  │   │
│  │   │                                                               │  │   │
│  │   │   ┌─────────────┐ ┌─────────────┐ ┌─────────────────────┐    │  │   │
│  │   │   │   React     │ │  FastAPI    │ │    PostgreSQL       │    │  │   │
│  │   │   │  Frontend   │ │  Backend    │ │    Database         │    │  │   │
│  │   │   │   :3000     │ │   :8000     │ │      :5432          │    │  │   │
│  │   │   └─────────────┘ └─────────────┘ └─────────────────────┘    │  │   │
│  │   │                                                               │  │   │
│  │   │   ┌─────────────────────────────────────────────────────┐    │  │   │
│  │   │   │              AI Models (OpenAI API)                  │    │  │   │
│  │   │   │         Sentiment Analysis & Chat Agent              │    │  │   │
│  │   │   └─────────────────────────────────────────────────────┘    │  │   │
│  │   └──────────────────────────────────────────────────────────────┘  │   │
│  │                                                                      │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                     AD SUBNET (10.0.1.0/24)                          │   │
│  │                                                                      │   │
│  │   ┌────────────────────┐  ┌────────────────────┐                    │   │
│  │   │   win-ad-server    │  │   jumpbox-win11    │                    │   │
│  │   │  (Windows Server   │  │  (Windows 11)      │                    │   │
│  │   │       2022)        │  │                    │                    │   │
│  │   │                    │  │  Public IP:        │                    │   │
│  │   │  Private IP:       │  │  20.51.227.46      │                    │   │
│  │   │  10.0.1.4          │  │                    │                    │   │
│  │   │                    │  │  Private IP:       │                    │   │
│  │   │  ┌──────────────┐  │  │  10.0.1.5          │                    │   │
│  │   │  │   Active     │  │  │                    │                    │   │
│  │   │  │  Directory   │  │  │  ┌──────────────┐  │                    │   │
│  │   │  │   Domain     │  │  │  │  RDP Gateway │  │                    │   │
│  │   │  │  Controller  │  │  │  │  (Secure     │  │                    │   │
│  │   │  │              │  │  │  │   Entry)     │  │                    │   │
│  │   │  │ capstone.    │  │  │  └──────────────┘  │                    │   │
│  │   │  │   local      │  │  │                    │                    │   │
│  │   │  └──────────────┘  │  └────────────────────┘                    │   │
│  │   └────────────────────┘                                            │   │
│  │                                                                      │   │
│  │   ┌────────────────────┐                                            │   │
│  │   │   monitoring-vm    │                                            │   │
│  │   │  (Ubuntu 22.04)    │                                            │   │
│  │   │                    │                                            │   │
│  │   │  Public IP:        │                                            │   │
│  │   │  52.188.193.20     │                                            │   │
│  │   │                    │                                            │   │
│  │   │  Private IP:       │                                            │   │
│  │   │  10.0.1.6          │                                            │   │
│  │   │                    │                                            │   │
│  │   │  ┌──────────────┐  │                                            │   │
│  │   │  │  Prometheus  │  │                                            │   │
│  │   │  │    :9090     │  │                                            │   │
│  │   │  ├──────────────┤  │                                            │   │
│  │   │  │   Grafana    │  │                                            │   │
│  │   │  │    :3000     │  │                                            │   │
│  │   │  └──────────────┘  │                                            │   │
│  │   └────────────────────┘                                            │   │
│  │                                                                      │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## VM Inventory

| VM Name           | OS                  |      Public IP | Private IP | Role               | Services                           |
| ----------------- | ------------------- | -------------: | ---------: | ------------------ | ---------------------------------- |
| **linux-app-vm**  | Ubuntu 24.04 LTS    | 172.190.74.212 |   10.0.0.4 | Application Server | Docker, FastAPI, React, PostgreSQL |
| **jumpbox-win11** | Windows 11          |   20.51.227.46 |   10.0.1.5 | Secure Entry Point | RDP Gateway for admin access       |
| **win-ad-server** | Windows Server 2022 |           None |   10.0.1.4 | Domain Controller  | Active Directory, DNS              |
| **monitoring-vm** | Ubuntu 22.04 LTS    |  52.188.193.20 |   10.0.1.6 | Monitoring         | Prometheus, Grafana                |

---

## Network Design

### Subnet Configuration

| Subnet        | CIDR Range  | Purpose               | VMs                                         |
| ------------- | ----------- | --------------------- | ------------------------------------------- |
| **default**   | 10.0.0.0/24 | Application workloads | linux-app-vm                                |
| **ad-subnet** | 10.0.1.0/24 | Identity & Management | win-ad-server, jumpbox-win11, monitoring-vm |

### Security Design Principles

```
┌─────────────────────────────────────────────────────────────────┐
│                    DEFENSE IN DEPTH                             │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  Layer 1: Network Security Groups (NSGs)                        │
│           └─ Firewall rules at VM/subnet level                  │
│                                                                 │
│  Layer 2: Subnet Isolation                                      │
│           └─ App and management traffic separated               │
│                                                                 │
│  Layer 3: Jumpbox Architecture                                  │
│           └─ Admin access through jumpbox only                  │
│                                                                 │
│  Layer 4: Private IPs for Sensitive Systems                     │
│           └─ AD server has no public IP                         │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### Network Security Group Rules

| Rule              | Source  | Destination   | Port       | Action |
| ----------------- | ------- | ------------- | ---------- | ------ |
| Allow-RDP-Jumpbox | Your IP | jumpbox-win11 | 3389       | Allow  |
| Allow-SSH-AppVM   | Your IP | linux-app-vm  | 22         | Allow  |
| Allow-HTTP-App    | Any     | linux-app-vm  | 3000, 8000 | Allow  |
| Allow-Grafana     | Any     | monitoring-vm | 3000, 9090 | Allow  |
| Deny-All-Inbound  | Any     | Any           | Any        | Deny   |

---

## Active Directory

### Domain Configuration

| Setting                     | Value                    |
| --------------------------- | ------------------------ |
| **Domain Name**             | capstone.local           |
| **Domain Controller**       | win-ad-server (10.0.1.4) |
| **Forest Functional Level** | Windows Server 2022      |

### Organizational Unit: CapstoneTeam

| Username    | Full Name           | Role                         |
| ----------- | ------------------- | ---------------------------- |
| minaam      | Mohammad Inaam      | Lead Architect & AI Engineer |
| svattimilli | Shanmuka Vattimilli | Frontend & Database Lead     |
| yreddy      | Yashwanth Reddy     | Azure Cloud & DevOps Lead    |

---

## Application Stack

The application runs on **linux-app-vm** using Docker Compose:

```yaml
version: "3.8"
services:
  frontend:
    container_name: capstone_frontend
    ports:
      - "3000:80"

  backend:
    container_name: capstone_backend
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql://postgres:postgres@postgres:5432/capstone
      - ANALYTICS_SERVICE_TOKEN=${OPENAI_API_KEY}

  postgres:
    container_name: capstone_postgres
    ports:
      - "5432:5432"
```

### Container Status

```
CONTAINER NAME       STATUS    PORTS
capstone_frontend    Up        0.0.0.0:3000->80/tcp
capstone_backend     Up        0.0.0.0:8000->8000/tcp
capstone_postgres    Up        0.0.0.0:5432->5432/tcp
```

---

## Monitoring Stack

### Prometheus

| Setting             | Value                       |
| ------------------- | --------------------------- |
| **URL**             | http://52.188.193.20:9090   |
| **Scrape Interval** | 15 seconds                  |
| **Targets**         | monitoring-vm, linux-app-vm |

### Grafana

| Setting                 | Value                              |
| ----------------------- | ---------------------------------- |
| **URL**                 | http://52.188.193.20:3000          |
| **Default Credentials** | admin / admin123                   |
| **Dashboards**          | Infrastructure Overview, VM Health |

### Metrics Collected

- CPU usage per VM
- Memory utilization
- Network I/O (bytes in/out)
- Disk I/O (read/write)
- System load averages
- Application-specific metrics (products count, posts count, etc.)

---

## Access Points

| Service         | URL                             | Purpose               |
| --------------- | ------------------------------- | --------------------- |
| **Frontend**    | http://172.190.74.212:3000      | Main application UI   |
| **Backend API** | http://172.190.74.212:8000      | REST API endpoints    |
| **API Docs**    | http://172.190.74.212:8000/docs | Swagger documentation |
| **Grafana**     | http://52.188.193.20:3000       | Monitoring dashboards |
| **Prometheus**  | http://52.188.193.20:9090       | Metrics queries       |

---

## Deployment Workflow

```
┌─────────────────────────────────────────────────────────────────┐
│                    DEPLOYMENT PIPELINE                          │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│   Developer Machine                                             │
│         │                                                       │
│         │  git push origin main                                 │
│         ▼                                                       │
│   GitHub Repository                                             │
│         │                                                       │
│         │  SSH to linux-app-vm                                  │
│         ▼                                                       │
│   linux-app-vm                                                  │
│         │                                                       │
│         │  git pull                                             │
│         │  docker compose down                                  │
│         │  docker compose up -d --build                         │
│         ▼                                                       │
│   Application Updated                                           │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### Quick Deploy Command

```bash
ssh azureuser@172.190.74.212 "cd ~/capstone && git pull && docker compose down && docker compose up -d --build"
```

---

**[← Back to AI Agent System](./AI-Agent-System.md)** | **[Back to Start Here →](../README.md)**
