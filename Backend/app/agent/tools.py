# Backend/app/agent/tools.py
from app.models import Comment, Post
from app.llm.client import analyze_comment_with_llm
from app.models.analysis import CommentAnalysis
from sqlalchemy import text, func  # <--- Added func
import json
from datetime import datetime
from sqlalchemy import text, func
from sqlalchemy.orm import Session
from app.models import Product, ScrapeSession, Post
from app.scrapers.scrape_posts import scrape_reddit_for_product
import difflib
from sqlalchemy import func
from app.models import Comment, CommentAnalysis  # Need these for analysis tools
from app.llm.client import analyze_comment_with_llm
# ---------------------------------------------------------
# 1. The "ALL Tool" for Analytics (Text-to-SQL)
# ---------------------------------------------------------

def run_read_only_sql(db: Session, query: str) -> str:
    """
    Executes a read-only SQL query.
    CRITICAL: Only allows SELECT statements. Blocks INSERT/UPDATE/DELETE/DROP.
    """
    query_stripped = query.strip().upper()
    
    # Basic Safety Guardrails
    forbidden_keywords = ["INSERT", "UPDATE", "DELETE", "DROP", "ALTER", "TRUNCATE", "CREATE"]
    
    # Allow SELECT (and CTEs starting with WITH if needed, but strict SELECT is safer for now)
    if not query_stripped.startswith("SELECT"):
        return json.dumps({"error": "Invalid Query: Must start with SELECT."})

    if any(kw in query_stripped for kw in forbidden_keywords):
        return json.dumps({"error": "Safety Alert: Destructive queries are not allowed."})

    try:
        result = db.execute(text(query))
        # Convert rows to list of dicts
        rows = [dict(row._mapping) for row in result]
        
        # Limit results to avoid blowing up context window
        if len(rows) > 20:
            return json.dumps({
                "note": f"Result truncated. Showing 20 of {len(rows)} rows.",
                "data": rows[:20]
            }, default=str)
            
        return json.dumps(rows, default=str)
        
    except Exception as e:
        return json.dumps({"error": f"SQL Execution Failed: {str(e)}"})


# ---------------------------------------------------------
# 2. Workflow Tools (State Checks)
# ---------------------------------------------------------

def lookup_product(db: Session, name: str) -> str:
    """
    Finds a product ID by name using Fuzzy Matching.
    Robust to typos like 'niacnamide' vs 'Niacinamide'.
    """
    # 1. Try strict SQL match first (Fastest)
    exact_match = db.query(Product).filter(Product.name.ilike(f"%{name}%")).first()
    if exact_match:
        return json.dumps({
            "id": exact_match.id,
            "name": str(exact_match.name),
            "category": str(exact_match.category),
            "match_type": "exact",
            "exists": True
        })

    # 2. If exact fail, load all names and Fuzzy Match (Smartest)
    # Since you likely have <1000 products, loading all names is instantaneous.
    all_products = db.query(Product).all()
    product_map = {str(p.name): p for p in all_products}
    all_names = list(product_map.keys())

    # Find closest match with a cutoff (0.4 means 40% similar)
    # n=1 means we only want the top winner
    matches = difflib.get_close_matches(name, all_names, n=1, cutoff=0.4)

    if matches:
        best_name = matches[0]
        found_prod = product_map[best_name]
        return json.dumps({
            "id": found_prod.id,
            "name": str(found_prod.name),
            "category": str(found_prod.category),
            "original_query": name,
            "match_type": "fuzzy",
            "exists": True
        })

    return json.dumps({"exists": False, "message": f"Product '{name}' not found."})


def create_product(db: Session, name: str, category: str = "General") -> str:
    """
    Creates a new product so we can start scraping it.
    """
    try:
        new_prod = Product(name=name, category=category)
        db.add(new_prod)
        db.commit()
        db.refresh(new_prod)
        return json.dumps({"id": new_prod.id, "name": str(new_prod.name), "status": "created"})
    except Exception as e:
        db.rollback()
        return json.dumps({"error": f"Failed to create product: {str(e)}"})


def check_scrape_status(db: Session, product_id: int) -> str:
    """
    Checks the status of data for a product.
    Crucial Fix: Checks TOTAL posts in DB (source of truth), not just the last scrape log.
    """
    # 1. Check actual data inventory (The Source of Truth)
    post_count = db.query(Post).filter(Post.product_id == product_id).count()

    # 2. Check metadata logs (for context)
    session = (
        db.query(ScrapeSession)
        .filter(ScrapeSession.product_id == product_id)
        .order_by(ScrapeSession.started_at.desc()) 
        .first()
    )
    
    last_scrape_info = "never_scraped"
    if session:
        last_scrape_info = {
            "id": session.id,
            "status": str(session.status),
            "finished_at": str(session.finished_at) if session.finished_at else None, # type: ignore
            "posts_found_in_last_run": session.total_posts_filtered # type: ignore
        }
    
    return json.dumps({
        "product_id": product_id,
        "total_posts_in_db": post_count,
        "last_scrape": last_scrape_info,
        "message": f"Database contains {post_count} posts. Last scrape status: {session.status if session else 'None'}"
    }, default=str)


def trigger_scrape(db: Session, product_id: int) -> str:
    """
    Triggers a scrape for the given product immediately.
    """
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        return json.dumps({"error": "Product not found"})
    
    # Create Session Record
    scrape_sess = ScrapeSession(product_id=product.id, status="running", time_window="month")
    db.add(scrape_sess)
    db.commit()
    
    try:
        # PYLANCE FIX: Explicitly cast product.name to str()
        product_name_str = str(product.name)
        result = scrape_reddit_for_product(product_name_str)
        
        posts_data = result.get("posts", [])
        
        count = 0
        for p in posts_data:
            if not p.get("reddit_id"): continue
            
            # Simple dedup check
            exists = db.query(Post).filter(Post.reddit_id == p["reddit_id"]).first()
            if not exists:
                created_at = None
                if p.get("created_utc"):
                    created_at = datetime.utcfromtimestamp(p.get("created_utc"))

                new_post = Post(
                    reddit_id=p["reddit_id"],
                    product_id=product.id,
                    title=p.get("title", ""),
                    url=p.get("url", ""),
                    upvotes=p.get("score", 0),
                    comments_count=p.get("num_comments", 0),
                    created_at=created_at,
                    raw_json=json.dumps(p)
                )
                db.add(new_post)
                count += 1
        
        # PYLANCE FIX: Add type ignore for these assignments
        scrape_sess.status = "success"  # type: ignore
        scrape_sess.total_posts_filtered = count  # type: ignore
        scrape_sess.finished_at = datetime.utcnow()  # type: ignore
        db.commit()
        
        return json.dumps({
            "status": "success", 
            "new_posts_count": count, 
            "message": "Scrape completed successfully."
        })
        
    except Exception as e:
        scrape_sess.status = "failed"  # type: ignore
        scrape_sess.error_message = str(e)  # type: ignore
        db.commit()
        return json.dumps({"error": f"Scrape failed: {str(e)}"})


# ---------------------------------------------------------
# 3. Analysis Tools
# ---------------------------------------------------------

def check_analysis_status(db: Session, product_id: int) -> str:
    """
    Checks how many comments are pending vs done for a product.
    """
    stats = (
        db.query(Comment.comment_analysis_status, func.count(Comment.id))
        .join(Post, Comment.post_id == Post.id)
        .filter(Post.product_id == product_id)
        .group_by(Comment.comment_analysis_status)
        .all()
    )
    
    status_counts = {s[0]: s[1] for s in stats}
    total = sum(status_counts.values())
    
    return json.dumps({
        "product_id": product_id,
        "total_comments": total,
        "breakdown": status_counts,
        "message": f"Found {total} comments. Status: {status_counts}"
    })


def trigger_analysis(db: Session, product_id: int) -> str:
    """
    Triggers analysis. If everything is already done, returns a summary of current stats
    so the Agent has something interesting to say immediately.
    """
    # 1. Check for pending work
    pending_comments = (
        db.query(Comment)
        .join(Post, Comment.post_id == Post.id)
        .filter(
            Post.product_id == product_id,
            Comment.comment_analysis_status == "pending",
        )
        .limit(10)
        .all()
    )
    
    # 2. SMART PATH: No work? Return Insights instead of just "Done"
    if not pending_comments:
        sentiment_stats = (
            db.query(CommentAnalysis.sentiment, func.count(CommentAnalysis.id))
            .join(Comment, CommentAnalysis.comment_id == Comment.id)
            .join(Post, Comment.post_id == Post.id)
            .filter(Post.product_id == product_id)
            .group_by(CommentAnalysis.sentiment)
            .all()
        )
        stats_dict = {s[0]: s[1] for s in sentiment_stats}
        
        return json.dumps({
            "status": "no_pending_work", 
            "message": "All comments are already analyzed.",
            "current_sentiment_stats": stats_dict
        })

    # 3. Standard Path: Process the pending comments
    processed_count = 0
    product = db.query(Product).filter(Product.id == product_id).first()
    product_name = str(product.name) if product else "Product"

    for comment in pending_comments:
        body = str(comment.body or "")
        if not body.strip():
            comment.comment_analysis_status = "done" # type: ignore
            continue

        result = analyze_comment_with_llm(body, product_name)
        
        if result.get("action") == "delete":
            db.delete(comment)
        else:
            analysis = CommentAnalysis(
                comment_id=comment.id,
                sentiment=result["sentiment"],
                complaint_category=result["complaint_category"],
                confidence=result["confidence"],
                analysis_json=json.dumps(result["analysis_json"]),
            )
            db.add(analysis)
            comment.comment_analysis_status = "done" # type: ignore
        
        processed_count += 1
    
    db.commit()
    
    return json.dumps({
        "status": "success", 
        "processed": processed_count, 
        "remaining_pending": len(pending_comments) - processed_count if len(pending_comments) > 10 else 0
    })