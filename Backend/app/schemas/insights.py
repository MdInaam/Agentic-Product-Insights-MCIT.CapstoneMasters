# Backend/app/schemas/insights.py

from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class SentimentDistribution(BaseModel):
    positive: int = 0
    neutral: int = 0
    negative: int = 0
    unknown: int = 0


class ComplaintCounts(BaseModel):
    # Matches your LLM prompt categories, plus "other"
    breakouts: int = 0
    irritation: int = 0
    smell: int = 0
    texture: int = 0
    packaging: int = 0
    price: int = 0
    other: int = 0


class CommentExample(BaseModel):
    comment_id: int
    body: str
    sentiment: str
    complaint_category: Optional[str] = None
    confidence: Optional[float] = None
    created_at: Optional[datetime] = None


class SentimentExamples(BaseModel):
    positive: List[CommentExample] = Field(default_factory=list)
    neutral: List[CommentExample] = Field(default_factory=list)
    negative: List[CommentExample] = Field(default_factory=list)


class ProductInsightsSummary(BaseModel):
    product_id: int
    product_name: str
    total_reviews: int
    sentiment_distribution: SentimentDistribution
    complaint_counts: ComplaintCounts
    avg_confidence: Optional[float]
    recent_examples: SentimentExamples
