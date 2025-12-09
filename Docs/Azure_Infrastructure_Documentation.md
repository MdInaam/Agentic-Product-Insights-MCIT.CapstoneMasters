# Azure Infrastructure Documentation

## Agentic Product Sentiment Analyzer - Capstone Project

---

## 1. Architecture Overview

Our capstone project uses a **4-VM Azure infrastructure** that meets all project guidelines:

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
│  │   │   │              Qwen 7B LLM (Local)                     │    │  │   │
│  │   │   │         AI-Powered Sentiment Analysis                │    │  │   │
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
│  │   │  │              │  │  │  │  RDP Gateway │  │                    │   │
│  │   │  │ capstone.    │  │  │  │  (Secure     │  │                    │   │
│  │   │  │   local      │  │  │  │   Entry)     │  │                    │   │
│  │   │  └──────────────┘  │  │  └──────────────┘  │                    │   │
│  │   └────────────────────┘  └────────────────────┘                    │   │
│  │                                                                      │   │
│  │   ┌────────────────────┐                                            │   │
│  │   │   monitoring-vm    │                                            │   │
│  │   │  (Ubuntu 22.04)    │                                            │   │
│  │   │                    │                                            │   │
│  │   │  Public IP:        │                                            │   │
│  │   │  52.188.193.20     │                                            │   │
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

## 2. VM Inventory Table

| VM Name           | OS                  | Public IP      | Private IP | Role               | Services                                        |
| ----------------- | ------------------- | -------------- | ---------: | ------------------ | ----------------------------------------------- |
| **linux-app-vm**  | Ubuntu 24.04 LTS    | 172.190.74.212 |   10.0.0.4 | Application Server | Docker, FastAPI, React, PostgreSQL, Qwen 7B LLM |
| **jumpbox-win11** | Windows 11          | 20.51.227.46   |   10.0.1.5 | Secure Entry Point | RDP Gateway for admin access                    |
| **win-ad-server** | Windows Server 2022 | None           |   10.0.1.4 | Domain Controller  | Active Directory, DNS                           |
| **monitoring-vm** | Ubuntu 22.04 LTS    | 52.188.193.20  |   10.0.1.6 | Monitoring         | Prometheus, Grafana                             |

---

## 3. Network Design

### Subnet Configuration

| Subnet Name   | CIDR Range  | Purpose               | VMs                                         |
| ------------- | ----------- | --------------------- | ------------------------------------------- |
| **default**   | 10.0.0.0/24 | Application workloads | linux-app-vm                                |
| **ad-subnet** | 10.0.1.0/24 | Identity & Management | win-ad-server, jumpbox-win11, monitoring-vm |

### Network Security Design

1. **Defense in Depth**: Multiple layers of security protect our infrastructure
2. **Jumpbox Architecture**: Administrative access goes through jumpbox-win11, not directly to servers
3. **Private AD Server**: The domain controller (win-ad-server) has no public IP
4. **Subnet Isolation**: Application and management workloads are separated

---

## 4. Active Directory Configuration

### Domain Information

- **Domain Name**: capstone.local
- **Domain Controller**: win-ad-server (10.0.1.4)
- **Forest Functional Level**: Windows Server 2022

### Domain Users (CapstoneTeam OU)

| Username    | Full Name           | Role                         | Description                                   |
| ----------- | ------------------- | ---------------------------- | --------------------------------------------- |
| minaam      | Mohammad Inaam      | Lead Architect & AI Engineer | Built the LLM integration and FastAPI backend |
| svattimilli | Shanmuka Vattimilli | Frontend & Database Lead     | Built React dashboard and PostgreSQL schema   |
| yreddy      | Yashwanth Reddy     | Azure Cloud & DevOps Lead    | Managed Azure migration and Docker setup      |

---

## 5. Application Stack (Docker)

The application runs on **linux-app-vm** using Docker Compose:

```yaml
Services:
  - capstone_frontend (React)     → Port 3000
  - capstone_backend (FastAPI)    → Port 8000
  - capstone_postgres (PostgreSQL) → Port 5432
```

### Container Status

```
NAMES               STATUS          PORTS
capstone_frontend   Up              0.0.0.0:3000->80/tcp
capstone_backend    Up              0.0.0.0:8000->8000/tcp
capstone_postgres   Up              0.0.0.0:5432->5432/tcp
```

---

## 6. Monitoring Stack

### Prometheus (Metrics Collection)

- **URL**: http://52.188.193.20:9090
- **Scrape Interval**: 15 seconds
- **Targets**: monitoring-vm, linux-app-vm (when node_exporter installed)

### Grafana (Visualization)

- **URL**: http://52.188.193.20:3000
- **Credentials**: admin / admin123
- **Dashboards**: Infrastructure Overview, VM Health

### Metrics Collected

- CPU usage per VM
- Memory utilization
- Network I/O (bytes in/out)
- Disk I/O (read/write)
- System load averages

---

## 7. Security Measures

### Access Control

| Access Type            | Method                       | Who Can Access                 |
| ---------------------- | ---------------------------- | ------------------------------ |
| Admin RDP to AD Server | Jumpbox → RDP to 10.0.1.4    | Administrators only            |
| Admin SSH to Linux VMs | Direct SSH with key          | Authorized users with SSH keys |
| Web Application        | HTTPS to 172.190.74.212:3000 | End users                      |
| Monitoring Dashboard   | HTTPS to 52.188.193.20:3000  | Operations team                |

### Network Security Groups (Recommended Rules)

| Rule              | Source  | Destination   | Port       | Action |
| ----------------- | ------- | ------------- | ---------- | ------ |
| Allow-RDP-Jumpbox | Your IP | jumpbox-win11 | 3389       | Allow  |
| Allow-SSH-AppVM   | Your IP | linux-app-vm  | 22         | Allow  |
| Allow-HTTP-App    | Any     | linux-app-vm  | 3000, 8000 | Allow  |
| Allow-Grafana     | Any     | monitoring-vm | 3000       | Allow  |
| Deny-All-Inbound  | Any     | Any           | Any        | Deny   |

---

## 8. URLs and Access Points

| Service         | URL                             | Purpose               |
| --------------- | ------------------------------- | --------------------- |
| **Frontend**    | http://172.190.74.212:3000      | React web application |
| **Backend API** | http://172.190.74.212:8000      | FastAPI REST API      |
| **API Docs**    | http://172.190.74.212:8000/docs | Swagger documentation |
| **Grafana**     | http://52.188.193.20:3000       | Monitoring dashboards |
| **Prometheus**  | http://52.188.193.20:9090       | Metrics database      |

---

## 9. Requirements Compliance Matrix

| Requirement           | Status | Evidence                                                  |
| --------------------- | ------ | --------------------------------------------------------- |
| Minimum 4 VMs         | ✅ Met | 4 VMs deployed                                            |
| Windows Server 2022   | ✅ Met | win-ad-server                                             |
| Linux VM              | ✅ Met | linux-app-vm (Ubuntu 24.04), monitoring-vm (Ubuntu 22.04) |
| Windows 11 Desktop    | ✅ Met | jumpbox-win11                                             |
| Active Directory      | ✅ Met | capstone.local domain with 3 users                        |
| Docker Host           | ✅ Met | linux-app-vm runs Docker Compose                          |
| Secure Infrastructure | ✅ Met | Jumpbox architecture, subnet isolation, private AD        |

---

## 10. Team Contributions

| Team Member             | Role                         | Responsibilities                                                    |
| ----------------------- | ---------------------------- | ------------------------------------------------------------------- |
| **Mohammad Inaam**      | Lead Architect & AI Engineer | LLM integration (Qwen 7B), agentic workflow design, FastAPI backend |
| **Shanmuka Vattimilli** | Frontend & Database Lead     | React dashboard, PostgreSQL schema, data visualizations             |
| **Yashwanth Reddy**     | Azure Cloud & DevOps Lead    | Azure migration, 4-VM setup, Docker configuration, GPU setup        |

---

_Document generated: December 8, 2025_
_Project: Agentic Product Sentiment Analyzer_
_Course: MIT 572 Capstone_
