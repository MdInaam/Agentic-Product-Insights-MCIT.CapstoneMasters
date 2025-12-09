# Security Documentation

## Agentic Product Sentiment Analyzer - Capstone Project

---

## 1. Security Architecture Overview

Our infrastructure follows **defense-in-depth** principles with multiple security layers:

```
Layer 1: Azure Network Security Groups (NSGs) - Firewall rules
Layer 2: Subnet Isolation - Separate networks for different workloads
Layer 3: Jumpbox Architecture - Controlled admin access
Layer 4: Active Directory - Centralized identity management
Layer 5: Application Security - Docker isolation, API authentication
```

---

## 2. Network Security

### 2.1 Subnet Isolation

| Subnet    | CIDR        | Purpose               | Security Level           |
| --------- | ----------- | --------------------- | ------------------------ |
| default   | 10.0.0.0/24 | Application workloads | Medium - Public facing   |
| ad-subnet | 10.0.1.0/24 | Identity & Management | High - Restricted access |

### 2.2 Public IP Exposure

| VM            | Public IP      | Justification                                |
| ------------- | -------------- | -------------------------------------------- |
| linux-app-vm  | 172.190.74.212 | Required - Hosts web application for users   |
| jumpbox-win11 | 20.51.227.46   | Required - Admin entry point                 |
| monitoring-vm | 52.188.193.20  | Required - Grafana dashboards for operations |
| win-ad-server | **None**       | **Secure** - No direct internet access       |

### 2.3 Network Security Groups (NSG) - Recommended Rules

#### Jumpbox NSG

```
Priority  Name                Source          Dest Port   Action
100       Allow-RDP-Admin     <Your IP>       3389        Allow
200       Allow-RDP-Campus    <Campus CIDR>   3389        Allow
4096      Deny-All-Inbound    Any             Any         Deny
```

#### Application VM NSG

```
Priority  Name                Source          Dest Port   Action
100       Allow-SSH-Admin     <Your IP>       22          Allow
200       Allow-HTTP-Web      Any             3000        Allow
300       Allow-HTTP-API      Any             8000        Allow
4096      Deny-All-Inbound    Any             Any         Deny
```

#### AD Server NSG

```
Priority  Name                Source          Dest Port   Action
100       Allow-RDP-Jumpbox   10.0.1.5        3389        Allow
200       Allow-AD-VNet       10.0.0.0/16     389,636     Allow
300       Allow-DNS-VNet      10.0.0.0/16     53          Allow
4096      Deny-All-Inbound    Any             Any         Deny
```

---

## 3. Access Control

### 3.1 Administrative Access Flow

```
External Admin → Jumpbox (RDP) → Internal Resources
                     │
                     ├──► AD Server (RDP to 10.0.1.4)
                     ├──► Linux VMs (SSH to 10.0.0.4, 10.0.1.6)
                     └──► Other management tasks
```

**Key Security Points:**

- Administrators cannot directly access the AD server from the internet
- All admin RDP traffic goes through the jumpbox
- Jumpbox acts as a "single pane of glass" for management

### 3.2 User Access Matrix

| User Type      | Access Method   | Resources                         |
| -------------- | --------------- | --------------------------------- |
| End Users      | Web Browser     | Frontend (3000), API (8000)       |
| Operations     | Web Browser     | Grafana (3000), Prometheus (9090) |
| Administrators | RDP via Jumpbox | All internal VMs                  |
| Developers     | SSH with key    | Linux VMs only                    |

### 3.3 Authentication Methods

| Resource    | Authentication           | Notes                                   |
| ----------- | ------------------------ | --------------------------------------- |
| Jumpbox RDP | Local account + password | Could be enhanced with MFA              |
| AD Server   | Domain credentials       | CAPSTONE\Administrator                  |
| Linux VMs   | SSH key-based            | More secure than passwords              |
| Grafana     | Username/password        | admin / admin123 (change in production) |
| Application | API-based                | JWT tokens (if implemented)             |

---

## 4. Active Directory Security

### 4.1 Domain Configuration

- **Domain**: capstone.local
- **Forest Level**: Windows Server 2022
- **Password Policy**: Default (should be hardened for production)

### 4.2 Organizational Structure

```
capstone.local (Domain)
└── CapstoneTeam (OU)
    ├── minaam (User) - Lead Architect
    ├── svattimilli (User) - Frontend Lead
    └── yreddy (User) - DevOps Lead
```

### 4.3 AD Security Recommendations

| Setting             | Current        | Recommended                |
| ------------------- | -------------- | -------------------------- |
| Password Length     | 7+ chars       | 12+ chars                  |
| Password Complexity | Enabled        | Enabled                    |
| Account Lockout     | Not configured | 5 attempts, 30 min lockout |
| Audit Policy        | Default        | Enable logon auditing      |

---

## 5. Application Security

### 5.1 Docker Security

- Containers run as non-root where possible
- Images pulled from official repositories
- Container isolation prevents cross-container attacks

### 5.2 Database Security

- PostgreSQL runs in Docker container
- Database port (5432) not exposed to internet
- Access limited to backend container

### 5.3 API Security

- FastAPI with automatic input validation
- CORS configured for allowed origins
- Rate limiting (if implemented)

---

## 6. Monitoring & Logging

### 6.1 What We Monitor

| Metric          | Tool               | Alert Threshold   |
| --------------- | ------------------ | ----------------- |
| CPU Usage       | Prometheus/Grafana | > 80%             |
| Memory Usage    | Prometheus/Grafana | > 85%             |
| Disk Usage      | Prometheus/Grafana | > 90%             |
| Network I/O     | Prometheus/Grafana | Anomaly detection |
| VM Availability | Prometheus         | Down > 5 min      |

### 6.2 Log Sources

| Source      | Log Type       | Location                   |
| ----------- | -------------- | -------------------------- |
| Linux VMs   | System logs    | /var/log/syslog            |
| Docker      | Container logs | `docker logs <container>`  |
| Windows VMs | Event Viewer   | Security, Application logs |
| AD Server   | Security logs  | Event Viewer → Security    |

---

## 7. Security Checklist for Demo

### Before Presentation:

- [ ] Verify all VMs are running
- [ ] Confirm jumpbox is the only RDP entry point to AD
- [ ] Test application endpoints are accessible
- [ ] Grafana dashboards showing data
- [ ] AD users can be listed/demonstrated

### During Presentation - Security Points to Mention:

1. **"Our AD server has no public IP"** - must go through jumpbox
2. **"We use subnet isolation"** - separates app from management
3. **"Monitoring gives us visibility"** - Prometheus + Grafana
4. **"Docker provides application isolation"** - containers are sandboxed
5. **"SSH uses key-based authentication"** - more secure than passwords

---

## 8. Known Limitations & Future Improvements

| Current State            | Improvement for Production      |
| ------------------------ | ------------------------------- |
| HTTP (not HTTPS)         | Add SSL certificates, use HTTPS |
| Basic authentication     | Implement Azure AD / SSO        |
| Grafana default password | Change to strong password       |
| No backup strategy       | Implement Azure Backup          |
| No disaster recovery     | Add secondary region            |
| Manual deployment        | Implement CI/CD pipeline        |

---

## 9. Compliance Considerations

This infrastructure design addresses:

- **Confidentiality**: Private AD server, subnet isolation
- **Integrity**: Centralized identity management via AD
- **Availability**: Monitoring for uptime, Docker for app reliability

---

_Document generated: December 8, 2025_
_Project: Agentic Product Sentiment Analyzer_
_Course: MIT 572 Capstone_
