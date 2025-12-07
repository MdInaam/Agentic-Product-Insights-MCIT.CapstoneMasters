# pyright: reportGeneralTypeIssues=false
"""Analysis progress endpoints."""
import calendar
import json
from datetime import datetime
from typing import Any, Optional, cast

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..agent.tools import trigger_analysis, trigger_scrape
from ..db import get_db
from ..models.analysis import CommentAnalysis
from ..models.comment import Comment
from ..models.post import Post
from ..models.product import Product
from ..models.scrape_session import ScrapeSession
from ..schemas.analysis_progress import (
    AnalysisProgress,
    InsightsPayload,
    PeriodRange,
    ProductAnalysisProgress,
    ScrapeRequest,
    ScrapeSessionSummary,
    ScrapingProgress,
    TopComment,
)

router = APIRouter(prefix="/products", tags=["Analysis Progress"])


def _serialize_session(session: ScrapeSession) -> ScrapeSessionSummary:
    return ScrapeSessionSummary(
        id=cast(int, session.id),
        started_at=cast(Optional[datetime], session.started_at),
        finished_at=cast(Optional[datetime], session.finished_at),
        data_range_start=cast(Optional[datetime], session.data_range_start),
        data_range_end=cast(Optional[datetime], session.data_range_end),
        time_window=cast(Optional[str], session.time_window),
        total_posts_fetched=cast(int, session.total_posts_fetched or 0),
        total_posts_filtered=cast(int, session.total_posts_filtered or 0),
        status=cast(Optional[str], session.status),
        error_message=cast(Optional[str], session.error_message),
    )


def _serialize_comment(comment: Comment, analysis: Optional[CommentAnalysis]) -> TopComment:
    return TopComment(
        id=cast(int, comment.id),
        body=str(comment.body or ""),
        score=cast(int, comment.upvotes or 0),
        created_at=cast(Optional[datetime], comment.created_at),
        sentiment=getattr(analysis, "sentiment", None),
        complaint_category=getattr(analysis, "complaint_category", None),
    )


@router.get("/{product_id}/analysis_progress", response_model=ProductAnalysisProgress)
def get_analysis_progress(product_id: int, db: Session = Depends(get_db)):
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    # Scraping sessions
    sessions = (
        db.query(ScrapeSession)
        .filter(ScrapeSession.product_id == product_id)
        .order_by(ScrapeSession.started_at.desc())
        .all()
    )
    total_sessions = len(sessions)
    last_session = sessions[0] if sessions else None
    last_period = None
    if (
        last_session
        and last_session.data_range_start is not None
        and last_session.data_range_end is not None
    ):
        last_period = PeriodRange(
            start=cast(datetime, last_session.data_range_start),
            end=cast(datetime, last_session.data_range_end),
        )
    total_posts = db.query(Post).filter(Post.product_id == product_id).count()
    posts_with_comments = (
        db.query(Post)
        .filter(Post.product_id == product_id, Post.comments_scraped_status == "done")
        .count()
    )
    posts_missing_comments = (
        db.query(Post)
        .filter(
            Post.product_id == product_id,
            Post.comments_scraped_status.notin_(["done", "no_comments"]),
        )
        .count()
    )

    scraping_payload = ScrapingProgress(
        total_sessions=total_sessions,
        last_session=_serialize_session(last_session) if last_session else None,
        last_period=last_period,
        sessions=[_serialize_session(sess) for sess in sessions],
        total_posts=total_posts,
        posts_with_comments=posts_with_comments,
        posts_missing_comments=posts_missing_comments,
    )

    # Analysis counts
    total_comments = (
        db.query(Comment)
        .join(Post, Comment.post_id == Post.id)
        .filter(Post.product_id == product_id)
        .count()
    )
    status_rows = (
        db.query(Comment.comment_analysis_status, func.count(Comment.id))
        .join(Post, Comment.post_id == Post.id)
        .filter(Post.product_id == product_id)
        .group_by(Comment.comment_analysis_status)
        .all()
    )
    status_counts = {status or "unknown": count for status, count in status_rows}
    analysis_payload = AnalysisProgress(
        total_comments=total_comments,
        analyzed=status_counts.get("done", 0),
        pending=status_counts.get("pending", 0),
        failed=status_counts.get("failed", 0),
    )

    # Insights
    top_upvoted_row = (
        db.query(Comment, CommentAnalysis)
        .join(Post, Comment.post_id == Post.id)
        .outerjoin(CommentAnalysis, CommentAnalysis.comment_id == Comment.id)
        .filter(Post.product_id == product_id)
        .order_by(Comment.upvotes.desc())
        .first()
    )

    def _top_by_sentiment(sentiment: str):
        row = (
            db.query(Comment, CommentAnalysis)
            .join(Post, Comment.post_id == Post.id)
            .join(CommentAnalysis, CommentAnalysis.comment_id == Comment.id)
            .filter(Post.product_id == product_id, CommentAnalysis.sentiment == sentiment)
            .order_by(Comment.upvotes.desc())
            .first()
        )
        return row

    top_positive_row = _top_by_sentiment("positive")
    top_negative_row = _top_by_sentiment("negative")

    insights_payload = InsightsPayload(
        top_upvoted=_serialize_comment(*top_upvoted_row) if top_upvoted_row else None,
        top_positive=_serialize_comment(*top_positive_row) if top_positive_row else None,
        top_negative=_serialize_comment(*top_negative_row) if top_negative_row else None,
    )

    return ProductAnalysisProgress(
        product_id=cast(int, product.id),
        product_name=str(product.name),
        scraping=scraping_payload,
        analysis=analysis_payload,
        insights={
            "top_upvoted": insights_payload.top_upvoted,
            "top_positive": insights_payload.top_positive,
            "top_negative": insights_payload.top_negative,
        },
    )


@router.post("/{product_id}/scrape_sessions")
def start_scrape_session(product_id: int, payload: ScrapeRequest, db: Session = Depends(get_db)):
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    if payload.month < 1 or payload.month > 12:
        raise HTTPException(status_code=400, detail="Invalid month")

    if payload.year < 2005 or payload.year > datetime.utcnow().year + 1:
        raise HTTPException(status_code=400, detail="Invalid year")

    try:
        start = datetime(payload.year, payload.month, 1)
        last_day = calendar.monthrange(payload.year, payload.month)[1]
        end = datetime(payload.year, payload.month, last_day, 23, 59, 59)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid month/year combination")

    window_label = f"{calendar.month_name[payload.month]} {payload.year}"

    result_json = trigger_scrape(
        db,
        product_id,
        start=start,
        end=end,
        month=payload.month,
        year=payload.year,
        time_window=window_label,
        force=True,
    )
    try:
        result = json.loads(result_json)
    except json.JSONDecodeError:
        result = {"raw": result_json}

    return result


@router.post("/{product_id}/analysis/batch")
def run_analysis_batch(product_id: int, db: Session = Depends(get_db)):
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    result_json = trigger_analysis(db, product_id)
    try:
        return json.loads(result_json)
    except json.JSONDecodeError:
        return {"raw": result_json}
