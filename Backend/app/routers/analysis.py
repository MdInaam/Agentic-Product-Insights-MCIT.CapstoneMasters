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

# NEW: Import the real LLM function
from app.llm.client import analyze_comment_with_llm

router = APIRouter(
    prefix="/analysis",
    tags=["analysis"],
)

@router.post("/run_for_product/{product_id}", response_model=RunAnalysisResult)
def run_analysis_for_product(product_id: int, db: Session = Depends(get_db)):
    """
    Find all comments for this product whose comment_analysis_status == 'pending',
    run Qwen LLM analysis on them. 
    If RELEVANT -> store CommentAnalysis row.
    If IRRELEVANT -> delete the Comment row entirely.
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
    deleted_count = 0

    positive_count = 0
    neutral_count = 0
    negative_count = 0

    # SAFETY LIMIT: Keep this small (5-10) while using CPU!
    batch_comments = pending_comments[:5] 

    print(f"--- STARTING ANALYSIS for '{product.name}': {len(batch_comments)} comments ---")

    for i, comment in enumerate(batch_comments):
        body = str(comment.body or "") # Fixes Pylance
        if not body.strip():
            skipped += 1
            comment.comment_analysis_status = "done"
            continue

        print(f"[{i+1}/{len(batch_comments)}] Analyzing comment ID {comment.id}...")

        # --- THE REAL AI CALL (Pass product name now!) ---
        result = analyze_comment_with_llm(body, str(product.name))

        # --- CHECK FOR DELETION ---
        if result.get("action") == "delete":
            reason = result['analysis_json'].get('reason', 'Irrelevant')
            print(f"   -> MARKED FOR DELETION: {reason}")
            db.delete(comment) # Delete from comments table
            deleted_count += 1
            processed += 1
            continue

        # --- IF KEEPING, SAVE ANALYSIS ---
        print(f"   -> Result: {result['sentiment']} ({result['complaint_category']})")

        analysis = CommentAnalysis(
            comment_id=comment.id,
            sentiment=result["sentiment"],
            complaint_category=result["complaint_category"],
            confidence=result["confidence"],
            analysis_json=json.dumps(result["analysis_json"]),
        )
        db.add(analysis)

        # Update comment status
        comment.comment_analysis_status = "done"

        # Sentiment tallies
        s = str(result["sentiment"]).lower()
        if s == "positive":
            positive_count += 1
        elif s == "negative":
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
        skipped_comments=skipped + deleted_count, # Count deleted as skipped/handled
        positive_count=positive_count,
        neutral_count=neutral_count,
        negative_count=negative_count,
    )