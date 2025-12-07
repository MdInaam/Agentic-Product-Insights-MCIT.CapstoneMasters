# Backend/app/routers/scrape.py

import json
from datetime import datetime, timedelta
from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..db import get_db
from ..models.product import Product
from ..models.post import Post
from ..models.comment import Comment
from ..models.scrape_session import ScrapeSession
from ..scrapers.scrape_posts import scrape_reddit_for_product
from ..scrapers.scrape_comments import scrape_comments_for_reddit_post

router = APIRouter(prefix="/scrape", tags=["Scraping"])


@router.post("/product/{product_id}")
def scrape_product(product_id: int, db: Session = Depends(get_db)) -> Dict[str, Any]:
    # 1) Look up product
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    time_window = "month"  # matches our Reddit param

    # 2) Create a scrape session row (status = running)
    session = ScrapeSession(
        product_id=product.id,
        started_at=datetime.utcnow(),
        time_window=time_window,
        status="running",
    )
    db.add(session)
    db.commit()
    db.refresh(session)

    try:
        # 3) Call scraper (Reddit + filtering)
        result = scrape_reddit_for_product(str(product.name))

        total_found = result.get("total_found", 0)
        filtered_posts = result.get("posts", [])
        filtered_count = len(filtered_posts)

        # 4) Store filtered posts into DB (skip duplicates by reddit_id)
        created_count = 0

        for p in filtered_posts:
            reddit_id = p.get("reddit_id")
            if not reddit_id:
                continue

            existing = db.query(Post).filter(Post.reddit_id == reddit_id).first()
            if existing:
                continue  # don't insert duplicates

            created_at = None
            created_utc = p.get("created_utc")
            if created_utc is not None:
                try:
                    created_at = datetime.utcfromtimestamp(created_utc)
                except Exception:
                    created_at = None

            new_post = Post(
                reddit_id=reddit_id,
                product_id=product.id,
                title=p.get("title") or "",
                url=p.get("url") or "",
                upvotes=p.get("score", 0),
                comments_count=p.get("num_comments", 0),
                created_at=created_at,
                raw_json=json.dumps(p),
            )
            db.add(new_post)
            created_count += 1

        db.commit()

        # 5) Update session as success AND SET DATA RANGES
        now = datetime.utcnow()
        session.finished_at = now  # type: ignore
        session.status = "success"  # type: ignore
        session.total_posts_fetched = total_found  # type: ignore
        session.total_posts_filtered = filtered_count  # type: ignore
        
        # --- NEW: Calculate Data Range ---
        # Since we asked Reddit for "t=month", we assume coverage is approx last 30 days
        session.data_range_end = now  # type: ignore
        if time_window == "month":
            session.data_range_start = now - timedelta(days=30)  # type: ignore
        elif time_window == "week":
            session.data_range_start = now - timedelta(days=7)  # type: ignore
        elif time_window == "year":
            session.data_range_start = now - timedelta(days=365)  # type: ignore
        else:
            session.data_range_start = now  # type: ignore

        db.commit()

        return {
            "product_id": product.id,
            "product_name": product.name,
            "scrape_session_id": session.id,
            "time_window": time_window,
            "data_range": {
                "start": str(session.data_range_start),
                "end": str(session.data_range_end)
            },
            "total_found": total_found,
            "filtered_count": filtered_count,
            "inserted_posts": created_count,
        }

    except Exception as e:
        # 6) Mark session failed if something blows up
        session.status = "failed"  # type: ignore
        session.error_message = str(e)  # type: ignore
        session.finished_at = datetime.utcnow()  # type: ignore
        db.commit()
        raise HTTPException(status_code=500, detail="Scrape failed")


@router.post("/post/{post_id}/comments")
def scrape_post_comments(post_id: int, db: Session = Depends(get_db)) -> Dict[str, Any]:
    # 1) Get post
    post = db.query(Post).filter(Post.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    if not post.reddit_id:  # type: ignore
        raise HTTPException(status_code=400, detail="Post has no reddit_id")

    # mark status as in_progress
    post.comments_scraped_status = "in_progress"  # type: ignore
    db.commit()

    try:
        # 2) Call Reddit comments scraper
        raw_comments = scrape_comments_for_reddit_post(str(post.reddit_id))  # type: ignore 

        created_count = 0

        for c in raw_comments:
            rid = c.get("reddit_id")
            if not rid:
                continue

            existing = db.query(Comment).filter(Comment.reddit_comment_id == rid).first()
            if existing:
                continue  # don't insert duplicates

            created_at = None
            created_utc = c.get("created_utc")
            if created_utc is not None:
                try:
                    created_at = datetime.utcfromtimestamp(created_utc)
                except Exception:
                    created_at = None

            new_comment = Comment(
                reddit_comment_id=rid,
                post_id=post.id,
                parent_comment_id=c.get("parent_id"),
                body=c.get("body") or "",
                upvotes=c.get("score", 0),
                created_at=created_at,
                raw_json=json.dumps(c.get("raw", {})),
            )

            db.add(new_comment)
            created_count += 1

        post.comments_scraped_status = "done"  # type: ignore
        db.commit()

        return {
            "post_id": post.id,
            "reddit_id": post.reddit_id,
            "inserted_comments": created_count,
            "status": post.comments_scraped_status,
        }

    except Exception as e:
        post.comments_scraped_status = "failed"  # type: ignore
        db.commit()
        raise HTTPException(status_code=500, detail=f"Comment scrape failed: {e}")