from dotenv import load_dotenv
load_dotenv()  # Load .env file before anything else

from fastapi import FastAPI, Response
from fastapi.middleware.cors import CORSMiddleware
from .routers import products, scrape
from .db import Base, engine, SessionLocal
from app.routers import analysis  # NEW
from .routers import analysis_progress
from .routers import chat
from .routers import sql  # SQL Viewer
from .models import Product, Post, Comment, CommentAnalysis, ScrapeSession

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


@app.get("/metrics")
def prometheus_metrics():
    """
    Prometheus-compatible metrics endpoint for monitoring.
    Returns metrics in Prometheus text format.
    """
    db = SessionLocal()
    try:
        # Gather metrics
        product_count = db.query(Product).count()
        post_count = db.query(Post).count()
        comment_count = db.query(Comment).count()
        analyzed_count = db.query(CommentAnalysis).count()
        scrape_session_count = db.query(ScrapeSession).count()
        
        # Sentiment counts
        positive_count = db.query(CommentAnalysis).filter(CommentAnalysis.sentiment == "positive").count()
        negative_count = db.query(CommentAnalysis).filter(CommentAnalysis.sentiment == "negative").count()
        neutral_count = db.query(CommentAnalysis).filter(CommentAnalysis.sentiment == "neutral").count()
        
        # Pending analysis
        pending_analysis = db.query(Comment).filter(Comment.comment_analysis_status == "pending").count()
        
    finally:
        db.close()
    
    # Build Prometheus text format response
    metrics = f"""# HELP capstone_products_total Total number of products in the database
# TYPE capstone_products_total gauge
capstone_products_total {product_count}

# HELP capstone_posts_total Total number of Reddit posts scraped
# TYPE capstone_posts_total gauge
capstone_posts_total {post_count}

# HELP capstone_comments_total Total number of comments scraped
# TYPE capstone_comments_total gauge
capstone_comments_total {comment_count}

# HELP capstone_analyzed_comments_total Total number of comments analyzed by LLM
# TYPE capstone_analyzed_comments_total gauge
capstone_analyzed_comments_total {analyzed_count}

# HELP capstone_pending_analysis_total Comments pending LLM analysis
# TYPE capstone_pending_analysis_total gauge
capstone_pending_analysis_total {pending_analysis}

# HELP capstone_scrape_sessions_total Total scrape sessions executed
# TYPE capstone_scrape_sessions_total gauge
capstone_scrape_sessions_total {scrape_session_count}

# HELP capstone_sentiment_positive_total Comments with positive sentiment
# TYPE capstone_sentiment_positive_total gauge
capstone_sentiment_positive_total {positive_count}

# HELP capstone_sentiment_negative_total Comments with negative sentiment
# TYPE capstone_sentiment_negative_total gauge
capstone_sentiment_negative_total {negative_count}

# HELP capstone_sentiment_neutral_total Comments with neutral sentiment
# TYPE capstone_sentiment_neutral_total gauge
capstone_sentiment_neutral_total {neutral_count}

# HELP capstone_app_info Application information
# TYPE capstone_app_info gauge
capstone_app_info{{version="0.2.0",app="product-sentiment-cloud"}} 1
"""
    
    return Response(content=metrics, media_type="text/plain; charset=utf-8")