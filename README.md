# Product Sentiment Cloud (Capstone Project)

## 1. Overview

This project builds a cloud-based system that collects and analyzes real user feedback about **general consumer products** (e.g., skincare, electronics, etc.) from online communities such as Reddit.

The system:

- Scrapes Reddit posts and comments for a given product.
- Stores them in a PostgreSQL database with metadata (upvotes, timestamps, etc.).
- Uses offline ML/LLM processing to tag sentiment and main complaint/review themes.
- Provides a web UI and API to answer questions like:
  - "What are the main complaints for Product X?"
  - "How many people report irritation / durability issues / bad smell, etc.?"
- Runs on Microsoft Azure using multiple virtual machines, Docker, and Active Directory.

This README documents the project from **start to finish**.

---

## 2. High-Level Architecture (Draft)

- **Frontend**: React + TypeScript single-page app (chat + dashboards).
- **Backend API**: FastAPI (Python), exposes endpoints for:
  - Chat/commands
  - Triggering data updates
  - Returning product statistics and complaints
- **Database**: PostgreSQL (products, posts, comments, analysis, aggregates).
- **Scraper**: Python service that uses Reddit JSON endpoints to fetch posts/comments.
- **ML/LLM Processing**:
  - Runs offline (locally) using small models for sentiment and complaint tagging.
  - Results are stored back into the database for fast querying.
- **Cloud / Infra (on Azure)**:
  - 4+ VMs in a single Resource Group
  - Windows Server 2022 with Active Directory
  - Linux VM with Docker hosting backend + scraper + DB
  - Windows 11 Desktop VM for admin tools and demos
  - Additional VM as needed for separation of roles

---

## 3. Tech Stack

**Frontend**

- React
- TypeScript
- Vite
- Chart library (e.g., Chart.js or Recharts)
- Fetch/Axios for API calls

**Backend**

- Python 3
- FastAPI
- Uvicorn
- SQLAlchemy
- python-dotenv

**Database**

- PostgreSQL

**Scraping**

- Python `requests` / `httpx`
- Reddit JSON endpoints

**ML / LLM (Offline)**

- Hugging Face Transformers (small CPU/GPU-friendly models)
- Custom scripts for sentiment + complaint tagging

**Infrastructure / Tools**

- Azure VMs (Windows Server, Linux, Windows 11)
- Active Directory (Windows Server)
- Docker & docker-compose (Linux VM)
- VS Code
- Git / GitHub
- Python virtual environments
