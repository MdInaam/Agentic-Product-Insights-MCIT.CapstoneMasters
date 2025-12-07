from datetime import datetime
from typing import Optional, List

from pydantic import BaseModel


class CommentAnalysisBase(BaseModel):
    sentiment: str                    # "positive" | "neutral" | "negative" | etc.
    complaint_category: Optional[str] # "irritation", "breakouts", etc.
    confidence: float                 # 0.0 - 1.0
    analysis_json: dict               # full model output (free-form)


class CommentAnalysisRead(CommentAnalysisBase):
    id: int
    comment_id: int

    class Config:
        orm_mode = True


class RunAnalysisResult(BaseModel):
    product_id: int
    product_name: str
    total_pending_comments: int
    processed_comments: int
    skipped_comments: int

    # Optional: quick counts by sentiment to show in UI right away
    positive_count: int
    neutral_count: int
    negative_count: int
