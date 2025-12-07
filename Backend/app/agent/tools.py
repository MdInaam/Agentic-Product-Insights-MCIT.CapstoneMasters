# Backend/app/agent/tools.py

import json
import difflib
import time
from datetime import datetime, timedelta
from sqlalchemy import text, func, case
from sqlalchemy.orm import Session
from app.models import Product, ScrapeSession, Post, Comment, CommentAnalysis
from app.scrapers.scrape_posts import scrape_reddit_for_product
from app.scrapers.scrape_comments import scrape_comments_for_reddit_post  # <--- NEW IMPORT
from app.llm.client import analyze_comment_with_llm

# ---------------------------------------------------------
# 1. The "God Tool" for Analytics
# ---------------------------------------------------------
def run_read_only_sql(db: Session, query: str) -> str:
    """Executes a read-only SQL query."""
    query_stripped = query.strip().upper()
    forbidden = ["INSERT", "UPDATE", "DELETE", "DROP", "ALTER", "TRUNCATE", "CREATE"]
    
    if not query_stripped.startswith("SELECT"):
        return json.dumps({"error": "Invalid Query: Must start with SELECT."})
    if any(kw in query_stripped for kw in forbidden):
        return json.dumps({"error": "Safety Alert: Destructive queries are not allowed."})

    try:
        result = db.execute(text(query))
        rows = [dict(row._mapping) for row in result]
        if len(rows) > 20:
            return json.dumps({"note": "Result truncated.", "data": rows[:20]}, default=str)
        return json.dumps(rows, default=str)
    except Exception as e:
        return json.dumps({"error": f"SQL Failed: {str(e)}"})

# ---------------------------------------------------------
# 2. Workflow Tools
# ---------------------------------------------------------
def lookup_product(db: Session, name: str) -> str:
    """Fuzzy finds a product."""
    exact = db.query(Product).filter(Product.name.ilike(f"%{name}%")).first()
    if exact:
        return json.dumps({"id": exact.id, "name": str(exact.name), "exists": True})

    all_prods = db.query(Product).all()
    names = [str(p.name) for p in all_prods]
    matches = difflib.get_close_matches(name, names, n=1, cutoff=0.4)
    
    if matches:
        found = next((p for p in all_prods if str(p.name) == matches[0]), None)  # type: ignore
        if found:
            return json.dumps({"id": found.id, "name": str(found.name), "match": "fuzzy", "exists": True})

    return json.dumps({"exists": False})

def create_product(db: Session, name: str, category: str = "General") -> str:
    try:
        new_prod = Product(name=name, category=category)
        db.add(new_prod)
        db.commit()
        return json.dumps({"id": new_prod.id, "name": name, "status": "created"})
    except Exception as e:
        db.rollback()
        return json.dumps({"error": str(e)})

def check_scrape_status(db: Session, product_id: int) -> str:
    """Checks inventory and freshness."""
    post_count = db.query(Post).filter(Post.product_id == product_id).count()
    comment_count = db.query(Comment).join(Post).filter(Post.product_id == product_id).count()
    
    session = db.query(ScrapeSession).filter(
        ScrapeSession.product_id == product_id, 
        ScrapeSession.status == "success"
    ).order_by(ScrapeSession.started_at.desc()).first()
    
    last_scrape_msg = "Never"
    days_since = 999
    data_range = "Unknown"

    if session is not None and session.started_at is not None:  # type: ignore
        delta = datetime.utcnow() - session.started_at
        days_since = delta.days
        last_scrape_msg = f"{days_since} days ago"
        if session.data_range_start is not None and session.data_range_end is not None:  # type: ignore
            data_range = f"{session.data_range_start.strftime('%Y-%m-%d')} to {session.data_range_end.strftime('%Y-%m-%d')}"

    return json.dumps({
        "product_id": product_id,
        "inventory": {"posts": post_count, "comments": comment_count},
        "last_scrape": last_scrape_msg,
        "data_coverage": data_range,
        "advice": "Fresh" if days_since < 7 else "Stale"
    })

def trigger_scrape(db: Session, product_id: int) -> str:
    """
    DEEP SCRAPE: Fetches Posts AND immediately fetches Comments for them.
    """
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        return json.dumps({"error": "Product not found"})

    # 1. Freshness Check (24h)
    last_session = db.query(ScrapeSession).filter(
        ScrapeSession.product_id == product_id, ScrapeSession.status == "success"
    ).order_by(ScrapeSession.started_at.desc()).first()
    
    if last_session is not None and last_session.started_at is not None:  # type: ignore
        if (datetime.utcnow() - last_session.started_at).total_seconds() < 86400:
            return json.dumps({"status": "skipped", "message": "Already scraped <24h ago."})

    # 2. Start Session
    now = datetime.utcnow()
    scrape_sess = ScrapeSession(
        product_id=product.id, 
        status="running", 
        time_window="month",
        started_at=now,
        data_range_start=now - timedelta(days=30),
        data_range_end=now
    )
    db.add(scrape_sess)
    db.commit()
    
    try:
        # 3. Scrape Posts
        product_name_str = str(product.name)
        result = scrape_reddit_for_product(product_name_str)
        posts_data = result.get("posts", [])
        
        new_posts_count = 0
        new_comments_count = 0
        
        # 4. Save Posts & Fetch Comments
        for p in posts_data:
            if not p.get("reddit_id"): continue
            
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
                db.commit() # Commit post so we can link comments
                new_posts_count += 1
                
                # --- AUTO-FETCH COMMENTS FOR NEW POST ---
                # Only fetch if the post has comments
                if p.get("num_comments", 0) > 0:
                    # CRITICAL: Add delay to avoid Reddit rate-limiting (bot detection)
                    time.sleep(2)
                    raw_comments = scrape_comments_for_reddit_post(p["reddit_id"])
                    for c in raw_comments:
                        # Basic dedupe
                        if not db.query(Comment).filter(Comment.reddit_comment_id == c["reddit_id"]).first():
                            c_created = None
                            created_utc = c.get("created_utc")
                            if created_utc is not None:
                                c_created = datetime.utcfromtimestamp(float(created_utc))
                                
                            new_comment = Comment(
                                reddit_comment_id=c["reddit_id"],
                                post_id=new_post.id,
                                parent_comment_id=c.get("parent_id"),
                                body=c.get("body", ""),
                                upvotes=c.get("score", 0),
                                created_at=c_created,
                                raw_json=json.dumps(c.get("raw", {})),
                                comment_analysis_status="pending"
                            )
                            db.add(new_comment)
                            new_comments_count += 1
                    db.commit() # Commit comments for this post

        scrape_sess.status = "success" # type: ignore
        scrape_sess.total_posts_filtered = new_posts_count # type: ignore
        scrape_sess.finished_at = datetime.utcnow() # type: ignore
        db.commit()
        
        return json.dumps({
            "status": "success", 
            "posts_added": new_posts_count, 
            "comments_added": new_comments_count,
            "message": f"Scraped {new_posts_count} posts and {new_comments_count} comments. Data covers {scrape_sess.data_range_start} to {scrape_sess.data_range_end}."
        }, default=str)
        
    except Exception as e:
        scrape_sess.status = "failed" # type: ignore
        scrape_sess.error_message = str(e) # type: ignore
        db.commit()
        return json.dumps({"error": f"Scrape failed: {str(e)}"})

# ---------------------------------------------------------
# 3. Analysis Tools
# ---------------------------------------------------------
def check_analysis_status(db: Session, product_id: int) -> str:
    """
    Checks analysis status. Distinguishes 'Empty' from 'Done'.
    """
    # 1. Total Comments
    total_comments = db.query(Comment).join(Post).filter(Post.product_id == product_id).count()
    
    if total_comments == 0:
        return json.dumps({
            "status": "empty",
            "message": "No comments found in database. Please scrape data first."
        })

    # 2. Status Breakdown
    stats = (
        db.query(Comment.comment_analysis_status, func.count(Comment.id))
        .join(Post, Comment.post_id == Post.id)
        .filter(Post.product_id == product_id)
        .group_by(Comment.comment_analysis_status)
        .all()
    )
    status_counts = {s[0]: s[1] for s in stats}
    pending = status_counts.get("pending", 0)
    
    return json.dumps({
        "status": "has_data",
        "total_comments": total_comments,
        "breakdown": status_counts,
        "pending": pending,
        "message": f"Found {total_comments} comments. {pending} are pending analysis."
    })

def trigger_analysis(db: Session, product_id: int) -> str:
    """
    Triggers analysis for a batch of pending comments.
    """
    # Count total comments for this product
    total_comments = (
        db.query(Comment)
        .join(Post, Comment.post_id == Post.id)
        .filter(Post.product_id == product_id)
        .count()
    )

    # Count pending comments
    pending_q = (
        db.query(Comment)
        .join(Post, Comment.post_id == Post.id)
        .filter(
            Post.product_id == product_id,
            Comment.comment_analysis_status == "pending",
        )
    )
    pending_count = pending_q.count()

    if total_comments == 0:
        # Nothing scraped yet
        return json.dumps({
            "status": "empty",
            "message": "No comments found for this product. Please run scraping first.",
            "stats": {}
        })

    if pending_count == 0:
        # There are comments, but none pending -> compute stats from CommentAnalysis
        sentiment_counts = (
            db.query(CommentAnalysis.sentiment, func.count(CommentAnalysis.id))
            .join(Comment, CommentAnalysis.comment_id == Comment.id)
            .join(Post, Comment.post_id == Post.id)
            .filter(Post.product_id == product_id)
            .group_by(CommentAnalysis.sentiment)
            .all()
        )

        stats = {sent or "unknown": count for sent, count in sentiment_counts}

        return json.dumps({
            "status": "complete",
            "message": "All scraped comments for this product are already analyzed.",
            "stats": stats,
        })

    # 2. Process a BATCH (limit 10 to keep chat responsive)
    batch_size = 10
    pending_comments = (
        db.query(Comment)
        .join(Post, Comment.post_id == Post.id)
        .filter(Post.product_id == product_id, Comment.comment_analysis_status == "pending")
        .limit(batch_size)
        .all()
    )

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
    
    # 3. Calculate REAL remaining
    remaining = pending_count - processed_count
    
    return json.dumps({
        "status": "batch_complete",  # Explicit: This batch is over.
        "processed_in_this_batch": processed_count, 
        "remaining_pending": remaining,
        "instruction": "To process more, call this tool again." # Direct command to LLM
    })


def get_product_summary(db: Session, product_id: int) -> str:
    """
    Aggregates sentiment + complaint stats for a product based on CommentAnalysis.
    Returns a JSON string with counts, avg confidence, and a few recent example comments.
    """
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        return json.dumps({"error": "Product not found"})

    # Base query: all analyses for this product
    analysis_q = (
        db.query(CommentAnalysis)
        .join(Comment, CommentAnalysis.comment_id == Comment.id)
        .join(Post, Comment.post_id == Post.id)
        .filter(Post.product_id == product_id)
    )

    total_reviews = analysis_q.count()

    sentiment_distribution = {
        "positive": 0,
        "neutral": 0,
        "negative": 0,
        "unknown": 0,
    }

    complaint_counts = {
        "breakouts": 0,
        "irritation": 0,
        "smell": 0,
        "texture": 0,
        "packaging": 0,
        "price": 0,
        "other": 0,
    }

    avg_confidence = None

    if total_reviews > 0:
        # Sentiment distribution
        sentiment_rows = (
            db.query(CommentAnalysis.sentiment, func.count(CommentAnalysis.id))
            .join(Comment, CommentAnalysis.comment_id == Comment.id)
            .join(Post, Comment.post_id == Post.id)
            .filter(Post.product_id == product_id)
            .group_by(CommentAnalysis.sentiment)
            .all()
        )

        for sentiment, count in sentiment_rows:
            key = (sentiment or "unknown").lower()
            if key in sentiment_distribution:
                sentiment_distribution[key] += count
            else:
                sentiment_distribution["unknown"] += count

        # Complaint category counts
        complaint_rows = (
            db.query(CommentAnalysis.complaint_category, func.count(CommentAnalysis.id))
            .join(Comment, CommentAnalysis.comment_id == Comment.id)
            .join(Post, Comment.post_id == Post.id)
            .filter(Post.product_id == product_id)
            .group_by(CommentAnalysis.complaint_category)
            .all()
        )

        for category, count in complaint_rows:
            if category is None:
                continue
            key = category.lower()
            if key in complaint_counts:
                complaint_counts[key] += count
            else:
                complaint_counts["other"] += count

        # Average confidence
        avg_conf_val = (
            db.query(func.avg(CommentAnalysis.confidence))
            .join(Comment, CommentAnalysis.comment_id == Comment.id)
            .join(Post, Comment.post_id == Post.id)
            .filter(Post.product_id == product_id)
            .scalar()
        )
        if avg_conf_val is not None:
            try:
                avg_confidence = float(avg_conf_val)
            except (TypeError, ValueError):
                avg_confidence = None

    # Recent example comments per sentiment (up to 3 each)
    examples_by_sentiment: dict[str, list[dict]] = {
        "positive": [],
        "neutral": [],
        "negative": [],
    }

    if total_reviews > 0:
        for s in ["positive", "neutral", "negative"]:
            rows = (
                db.query(CommentAnalysis, Comment)
                .join(Comment, CommentAnalysis.comment_id == Comment.id)
                .join(Post, Comment.post_id == Post.id)
                .filter(
                    Post.product_id == product_id,
                    CommentAnalysis.sentiment == s,
                )
                .order_by(Comment.created_at.desc())
                .limit(3)
                .all()
            )

            examples: list[dict] = []
            for analysis, comment in rows:
                examples.append(
                    {
                        "comment_id": comment.id,
                        "body": comment.body or "",
                        "sentiment": analysis.sentiment or s,
                        "complaint_category": analysis.complaint_category,
                        "confidence": analysis.confidence,
                        "created_at": comment.created_at.isoformat() if comment.created_at else None,
                    }
                )

            examples_by_sentiment[s] = examples

    return json.dumps(
        {
            "product_id": product_id,
            "product_name": str(product.name),
            "total_reviews": total_reviews,
            "sentiment_distribution": sentiment_distribution,
            "complaint_counts": complaint_counts,
            "avg_confidence": avg_confidence,
            "recent_examples": examples_by_sentiment,
        },
        default=str,
    )



