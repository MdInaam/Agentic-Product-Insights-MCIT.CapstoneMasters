# pyright: reportAttributeAccessIssue=false
import json

from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..db import get_db
from ..models.product import Product
from ..models.post import Post
from ..models.comment import Comment
from ..models.analysis import CommentAnalysis
from ..schemas.analysis import RunAnalysisResult

router = APIRouter(
    prefix="/analysis",
    tags=["analysis"],
)


def analyze_comment_text(body: str) -> dict:
    """
    Placeholder analyzer. For now it just:
    - labels sentiment via dumb keyword rules
    - guesses complaint_category via very basic keywords
    - returns a dummy confidence

    You will later replace this with a real model (e.g. local LLM).
    """
    text = (body or "").lower()

    sentiment = "neutral"
    if any(w in text for w in ["love", "amazing", "great", "works so well"]):
        sentiment = "positive"
    if any(w in text for w in ["hate", "awful", "terrible", "broke me out", "irritated my skin"]):
        sentiment = "negative"

    complaint_category = None
    if "breakout" in text or "broke me out" in text or "acne" in text:
        complaint_category = "breakouts"
    elif "irritation" in text or "redness" in text or "burn" in text:
        complaint_category = "irritation"
    elif "smell" in text or "odor" in text:
        complaint_category = "smell"

    # Very naive confidence; you will replace this with model output later
    confidence = 0.6
    if complaint_category or sentiment != "neutral":
        confidence = 0.8

    return {
        "sentiment": sentiment,
        "complaint_category": complaint_category,
        "confidence": confidence,
        "analysis_json": {
            "sentiment": sentiment,
            "complaint_category": complaint_category,
            "rules_version": "v0.1-dummy",
        },
    }


@router.post("/run_for_product/{product_id}", response_model=RunAnalysisResult)
def run_analysis_for_product(product_id: int, db: Session = Depends(get_db)):
    """
    Find all comments for this product whose comment_analysis_status == 'pending',
    run a simple analysis, store CommentAnalysis rows, and update status to 'done'.

    Later you can extend this with:
    - limit / pagination
    - dry_run flag
    - async background tasks
    """

    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    # Join Product -> Post -> Comment where status is pending
    pending_comments = (
        db.query(Comment)
        .join(Post, Comment.post_id == Post.id)
        .filter(
            Post.product_id == product_id,
            Comment.comment_analysis_status == "pending",
        )
        .all()
    )

    total_pending = len(pending_comments)
    processed = 0
    skipped = 0

    positive_count = 0
    neutral_count = 0
    negative_count = 0

    for comment in pending_comments:
        body = comment.body or ""
        if not body.strip():
            skipped += 1
            continue

        result = analyze_comment_text(body) # pyright: ignore[reportArgumentType]

        analysis = CommentAnalysis(
            comment_id=comment.id,
            sentiment=result["sentiment"],
            complaint_category=result["complaint_category"],
            confidence=result["confidence"],
            # store as JSON string so SQLite is happy
            analysis_json=json.dumps(result["analysis_json"]),
        )
        db.add(analysis)

        # Update comment status
        comment.comment_analysis_status = "done"

        # Sentiment tallies
        if result["sentiment"] == "positive":
            positive_count += 1
        elif result["sentiment"] == "negative":
            negative_count += 1
        else:
            neutral_count += 1

        processed += 1

    db.commit()

    return RunAnalysisResult(
        product_id=product.id, # pyright: ignore[reportArgumentType]
        product_name=product.name, # pyright: ignore[reportArgumentType]
        total_pending_comments=total_pending,
        processed_comments=processed,
        skipped_comments=skipped,
        positive_count=positive_count,
        neutral_count=neutral_count,
        negative_count=negative_count,
    )