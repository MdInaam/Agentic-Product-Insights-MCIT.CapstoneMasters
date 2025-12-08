# ===========================
#  Backend Dockerfile (FastAPI)
# ===========================

# 1) Base image: slim Python 3.11
FROM python:3.11-slim

# 2) Install OS-level dependencies needed for some Python packages
RUN apt-get update && apt-get install -y \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# 3) Set working directory inside the container
WORKDIR /app

# 4) Copy requirements file first (better build cache)
COPY requirements.txt .

# 5) Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# 6) Copy the rest of the backend code
COPY . .

# 7) Expose backend port
EXPOSE 8000

# 8) Start FastAPI with Uvicorn
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
