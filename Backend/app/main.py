from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .routers import products, scrape
from .db import Base, engine
from app.routers import analysis  # NEW
from .routers import analysis_progress
from .routers import chat
from .routers import sql  # SQL Viewer

# Create tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Product Sentiment Cloud API",
    version="0.2.0"
)

origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://172.190.74.212:3000",
    "http://172.190.74.212:8000",
    "http://172.190.74.212",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS", "PATCH"],
    allow_headers=["*"],
)

# Routers
app.include_router(products.router)
app.include_router(scrape.router)
app.include_router(analysis.router)
app.include_router(analysis_progress.router)
app.include_router(chat.router)
app.include_router(sql.router)  # SQL Viewer

@app.get("/health")
def health_check():
    return {"status": "healthy"}