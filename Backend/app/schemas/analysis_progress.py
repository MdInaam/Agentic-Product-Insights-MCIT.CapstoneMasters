from __future__ import annotations

from datetime import datetime
from typing import Dict, Optional

from pydantic import BaseModel


class PeriodRange(BaseModel):
    start: datetime
    end: datetime


class ScrapeSessionSummary(BaseModel):
    id: int
    started_at: Optional[datetime]
    finished_at: Optional[datetime]
    data_range_start: Optional[datetime]
    data_range_end: Optional[datetime]
    time_window: Optional[str]
    total_posts_fetched: int
    total_posts_filtered: int
    status: Optional[str]
    error_message: Optional[str]

    class Config:
        orm_mode = True


class ScrapingProgress(BaseModel):
    total_sessions: int
    last_session: Optional[ScrapeSessionSummary]
    last_period: Optional[PeriodRange]
    sessions: list[ScrapeSessionSummary]
    total_posts: int
    posts_with_comments: int
    posts_missing_comments: int


class AnalysisProgress(BaseModel):
    total_comments: int
    analyzed: int
    pending: int
    failed: int


class TopComment(BaseModel):
    id: int
    body: str
    score: int
    created_at: Optional[datetime]
    sentiment: Optional[str]
    complaint_category: Optional[str]


class InsightsPayload(BaseModel):
    top_upvoted: Optional[TopComment]
    top_positive: Optional[TopComment]
    top_negative: Optional[TopComment]


class ProductAnalysisProgress(BaseModel):
    product_id: int
    product_name: str
    scraping: ScrapingProgress
    analysis: AnalysisProgress
    insights: Dict[str, Optional[TopComment]]


class ScrapeRequest(BaseModel):
    year: int
    month: int
