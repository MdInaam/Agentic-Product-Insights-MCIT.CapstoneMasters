from __future__ import annotations

# Backend/app/agent/tools.py

import json
import difflib
import time
import calendar
from datetime import datetime, timedelta
from typing import Any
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
    snapshot = _inventory_snapshot(db, product_id)
    post_count = snapshot["posts"]
    comment_count = snapshot["comments"]
    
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
        "posts_missing_comments": snapshot["posts_missing_comments"],
        "last_scrape": last_scrape_msg,
        "data_coverage": data_range,
        "advice": "Fresh" if days_since < 7 else "Stale"
    })


def _inventory_snapshot(db: Session, product_id: int) -> dict[str, int]:
    posts_total = db.query(Post).filter(Post.product_id == product_id).count()
    comments_total = (
        db.query(Comment)
        .join(Post, Comment.post_id == Post.id)
        .filter(Post.product_id == product_id)
        .count()
    )
    posts_missing_comments = db.query(Post).filter(
        Post.product_id == product_id,
        Post.comments_scraped_status != "done",
    ).count()
    return {
        "posts": posts_total,
        "comments": comments_total,
        "posts_missing_comments": posts_missing_comments,
    }


def _scrape_comments_for_post(db: Session, post: Post) -> dict[str, Any]:
    """Fetch and persist comments for a single post."""

    post_id = int(post.id)  # type: ignore[arg-type]
    reddit_id = str(post.reddit_id or "")

    if not reddit_id:
        setattr(post, "comments_scraped_status", "failed")
        db.commit()
        return {
            "post_id": post_id,
            "status": "failed",
            "new_comments_added": 0,
            "error": "Post missing reddit_id",
        }

    setattr(post, "comments_scraped_status", "in_progress")
    db.commit()

    try:
        # Respect Reddit rate limits
        time.sleep(2)
        raw_comments = scrape_comments_for_reddit_post(reddit_id)
    except Exception as exc:  # pragma: no cover - network errors
        setattr(post, "comments_scraped_status", "failed")
        db.commit()
        return {
            "post_id": post_id,
            "status": "failed",
            "new_comments_added": 0,
            "error": str(exc),
        }

    new_comments = 0
    for c in raw_comments:
        comment_reddit_id = c.get("reddit_id")
        if not comment_reddit_id:
            continue

        exists = (
            db.query(Comment)
            .filter(Comment.reddit_comment_id == comment_reddit_id)
            .first()
        )
        if exists:
            continue

        created_utc = c.get("created_utc")
        created_at = None
        if created_utc is not None:
            try:
                created_at = datetime.utcfromtimestamp(float(created_utc))
            except (TypeError, ValueError):
                created_at = None

        new_comment = Comment(
            reddit_comment_id=comment_reddit_id,
            post_id=post_id,
            parent_comment_id=c.get("parent_id"),
            body=c.get("body", ""),
            upvotes=c.get("score", 0),
            created_at=created_at,
            raw_json=json.dumps(c.get("raw", {})),
            comment_analysis_status="pending",
        )
        db.add(new_comment)
        new_comments += 1

    db.commit()

    new_status = "done" if new_comments > 0 else "no_comments"
    setattr(post, "comments_scraped_status", new_status)
    db.commit()

    return {
        "post_id": post_id,
        "status": new_status,
        "new_comments_added": new_comments,
        "reddit_id": reddit_id,
    }

def trigger_scrape(
    db: Session,
    product_id: int,
    *,
    start: datetime | None = None,
    end: datetime | None = None,
    time_window: str | None = None,
    month: int | None = None,
    year: int | None = None,
    force: bool = False,
) -> str:
    """Fetch posts/comments for a product, with optional custom date ranges."""

    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        return json.dumps({"error": "Product not found"})

    now = datetime.utcnow()
    custom_range = False
    range_start = start
    range_end = end
    range_label = time_window

    if range_start and range_end:
        custom_range = True
    elif month and year:
        try:
            range_start = datetime(int(year), int(month), 1)
            last_day = calendar.monthrange(int(year), int(month))[1]
            range_end = datetime(int(year), int(month), last_day, 23, 59, 59)
            custom_range = True
            if not range_label:
                range_label = f"{calendar.month_name[int(month)]} {year}"
        except ValueError:
            return json.dumps({"error": "Invalid month/year for scraping."})

    if range_start is None or range_end is None:
        range_start = now - timedelta(days=30)
        range_end = now

    if range_end < range_start:
        return json.dumps({"error": "Invalid date range: end precedes start."})

    if custom_range and not range_label:
        range_label = "custom-range"

    if not range_label:
        range_label = "month"

    if custom_range:
        force = True

    # 1. Freshness Check (24h) unless forced/custom
    if not force:
        last_session = db.query(ScrapeSession).filter(
            ScrapeSession.product_id == product_id, ScrapeSession.status == "success"
        ).order_by(ScrapeSession.started_at.desc()).first()

        if last_session is not None and last_session.started_at is not None:  # type: ignore
            # Allow re-scrape if the last session found 0 posts (might have been a bug/fix)
            last_had_posts = (last_session.total_posts_filtered or 0) > 0
            if (now - last_session.started_at).total_seconds() < 86400 and last_had_posts:
                return json.dumps(
                    {
                        "status": "skipped",
                        "message": "Already scraped <24h ago.",
                        "requested_range": {
                            "start": range_start.isoformat(),
                            "end": range_end.isoformat(),
                        },
                        "time_window": range_label,
                        "inventory_snapshot": _inventory_snapshot(db, product_id),
                    }
                )

    # 2. Start Session
    scrape_sess = ScrapeSession(
        product_id=product.id,
        status="running",
        time_window=range_label,
        started_at=now,
        data_range_start=range_start,
        data_range_end=range_end,
    )
    db.add(scrape_sess)
    db.commit()

    try:
        # 3. Scrape Posts
        product_name_str = str(product.name)
        result = scrape_reddit_for_product(product_name_str, range_start, range_end)
        posts_data = result.get("posts", [])

        new_posts_count = 0
        new_comments_count = 0

        # 4. Save Posts & Fetch Comments
        for p in posts_data:
            if not p.get("reddit_id"):
                continue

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
                    raw_json=json.dumps(p),
                    comments_scraped_status="pending",
                )
                db.add(new_post)
                db.commit()  # Commit post so we can link comments
                db.refresh(new_post)
                new_posts_count += 1

                # --- AUTO-FETCH COMMENTS FOR NEW POST ---
                if p.get("num_comments", 0) > 0:
                    result = _scrape_comments_for_post(db, new_post)
                    new_comments_count += int(result.get("new_comments_added", 0))
                else:
                    setattr(new_post, "comments_scraped_status", "no_comments")
                    db.commit()
            else:
                # If the post already existed, ensure its comment status is accurate.
                if str(exists.comments_scraped_status or "pending") != "done":
                    has_comments = db.query(Comment.id).filter(Comment.post_id == exists.id).first()
                    if has_comments:
                        setattr(exists, "comments_scraped_status", "done")
                        db.commit()

        scrape_sess.status = "success"  # type: ignore
        scrape_sess.total_posts_filtered = new_posts_count  # type: ignore
        scrape_sess.finished_at = datetime.utcnow()  # type: ignore
        db.commit()

        return json.dumps(
            {
                "status": "success",
                "posts_added": new_posts_count,
                "comments_added": new_comments_count,
                "time_window": range_label,
                "data_range": {
                    "start": range_start.isoformat(),
                    "end": range_end.isoformat(),
                },
                "inventory_snapshot": _inventory_snapshot(db, product_id),
                "message": f"Scraped {new_posts_count} posts and {new_comments_count} comments. Data covers {range_start} to {range_end}.",
            },
            default=str,
        )

    except Exception as e:
        scrape_sess.status = "failed"  # type: ignore
        scrape_sess.error_message = str(e)  # type: ignore
        db.commit()
        return json.dumps({"error": f"Scrape failed: {str(e)}"})


def scrape_missing_post_comments(
    db: Session,
    product_id: int,
    *,
    limit: int | None = 5,
    post_ids: list[int] | None = None,
) -> str:
    """Backfill comments for posts that still have pending/failed statuses."""

    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        return json.dumps({"error": "Product not found"})

    posts_query = db.query(Post).filter(Post.product_id == product_id)

    if post_ids:
        posts_query = posts_query.filter(Post.id.in_(post_ids))
    else:
        posts_query = posts_query.filter(
            Post.comments_scraped_status.notin_(["done", "no_comments"])
        )

    posts_query = posts_query.order_by(Post.created_at.asc())

    if limit and limit > 0:
        posts_query = posts_query.limit(limit)

    posts = posts_query.all()

    if not posts:
        return json.dumps(
            {
                "status": "no_pending_posts",
                "message": "No posts require comment scraping.",
                "inventory_snapshot": _inventory_snapshot(db, product_id),
            }
        )

    per_post_results: list[dict[str, Any]] = []
    total_new_comments = 0

    for post in posts:
        result = _scrape_comments_for_post(db, post)
        per_post_results.append(result)
        total_new_comments += int(result.get("new_comments_added", 0))

    snapshot = _inventory_snapshot(db, product_id)

    return json.dumps(
        {
            "status": "completed",
            "posts_processed": len(posts),
            "new_comments_added": total_new_comments,
            "details": per_post_results,
            "inventory_snapshot": snapshot,
        },
        default=str,
    )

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



