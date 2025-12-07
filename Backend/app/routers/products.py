from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func

from ..db import get_db
from ..models.product import Product
from ..models.post import Post
from ..models.comment import Comment
from ..models.analysis import CommentAnalysis
from ..schemas.product import ProductCreate, ProductRead
from ..schemas.insights import (
    ProductInsightsSummary,
    SentimentDistribution,
    ComplaintCounts,
    SentimentExamples,
    CommentExample,
)


router = APIRouter(prefix="/products", tags=["Products"])


@router.get("/", response_model=List[ProductRead])
def get_products(db: Session = Depends(get_db)):
    products = db.query(Product).all()
    return products


@router.post("/", response_model=ProductRead)
def add_product(payload: ProductCreate, db: Session = Depends(get_db)):
    product = Product(
        name=payload.name,
        description=payload.description or "",
        category=payload.category or "",
    )
    db.add(product)
    db.commit()
    db.refresh(product)
    return product

@router.get("/{product_id}/summary", response_model=ProductInsightsSummary)
def get_product_summary(product_id: int, db: Session = Depends(get_db)):
    """
    Return a detailed sentiment + complaint summary for a product,
    based on CommentAnalysis rows linked to that product.
    """
    # 1) Ensure product exists
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    # 2) Base analysis query: all analyses for this product
    analysis_q = (
        db.query(CommentAnalysis)
        .join(Comment, CommentAnalysis.comment_id == Comment.id)
        .join(Post, Comment.post_id == Post.id)
        .filter(Post.product_id == product_id)
    )

    total_reviews = analysis_q.count()

    # Initialize distributions so response is always well-formed
    sentiment_distribution_data = {
        "positive": 0,
        "neutral": 0,
        "negative": 0,
        "unknown": 0,
    }

    complaint_counts_data = {
        "breakouts": 0,
        "irritation": 0,
        "smell": 0,
        "texture": 0,
        "packaging": 0,
        "price": 0,
        "other": 0,
    }

    avg_confidence: float | None = None

    if total_reviews > 0:
        # 3) Sentiment distribution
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
            if key in sentiment_distribution_data:
                sentiment_distribution_data[key] += count
            else:
                sentiment_distribution_data["unknown"] += count

        # 4) Complaint category counts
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
            if key in complaint_counts_data:
                complaint_counts_data[key] += count
            else:
                complaint_counts_data["other"] += count

        # 5) Average confidence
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

    # 6) Recent example comments by sentiment (up to 3 each)
    examples_by_sentiment: dict[str, list[CommentExample]] = {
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

            examples: list[CommentExample] = []
            for analysis, comment in rows:
                examples.append(
                    CommentExample(
                        comment_id=comment.id,
                        body=comment.body or "",
                        sentiment=analysis.sentiment or s,
                        complaint_category=analysis.complaint_category,
                        confidence=analysis.confidence,
                        created_at=comment.created_at,
                    )
                )

            examples_by_sentiment[s] = examples

    return ProductInsightsSummary(
        product_id=int(product.id),  # type: ignore[arg-type]
        product_name=str(product.name),
        total_reviews=total_reviews,
        sentiment_distribution=SentimentDistribution(**sentiment_distribution_data),
        complaint_counts=ComplaintCounts(**complaint_counts_data),
        avg_confidence=avg_confidence,
        recent_examples=SentimentExamples(
            positive=examples_by_sentiment["positive"],
            neutral=examples_by_sentiment["neutral"],
            negative=examples_by_sentiment["negative"],
        ),
    )


@router.get("/{product_id}/sentiment_over_time")
def get_sentiment_over_time(product_id: int, db: Session = Depends(get_db)):
    """
    Returns daily counts of positive / neutral / negative sentiments
    for the given product, based on CommentAnalysis + Comment.created_at.
    
    Output shape:
    [
        { "date": "2025-01-01", "positive": 2, "neutral": 1, "negative": 0 },
        ...
    ]
    """
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    # Group by DATE(comment.created_at) and sentiment
    rows = (
        db.query(
            func.date(Comment.created_at).label("day"),
            CommentAnalysis.sentiment,
            func.count(CommentAnalysis.id).label("count"),
        )
        .join(Comment, CommentAnalysis.comment_id == Comment.id)
        .join(Post, Comment.post_id == Post.id)
        .filter(
            Post.product_id == product_id,
            Comment.created_at.isnot(None),
        )
        .group_by("day", CommentAnalysis.sentiment)
        .order_by("day")
        .all()
    )

    # Aggregate into a dict keyed by date
    data: dict[str, dict[str, int]] = {}

    for day, sentiment, count in rows:
        if day is None:
            continue
        day_str = str(day)

        if day_str not in data:
            data[day_str] = {"positive": 0, "neutral": 0, "negative": 0}

        key = (sentiment or "").lower()
        if key not in ["positive", "neutral", "negative"]:
            # Treat unknown/None as neutral or ignore; here we ignore
            continue

        data[day_str][key] += int(count)

    # Convert to sorted list
    result = []
    for day_str in sorted(data.keys()):
        day_counts = data[day_str]
        result.append(
            {
                "date": day_str,
                "positive": day_counts.get("positive", 0),
                "neutral": day_counts.get("neutral", 0),
                "negative": day_counts.get("negative", 0),
            }
        )

    return result
