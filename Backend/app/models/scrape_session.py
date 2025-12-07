from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from ..db import Base

class ScrapeSession(Base):
    __tablename__ = "scrape_sessions"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)

    # Execution Timing (When did the scraper run?)
    started_at = Column(DateTime, default=datetime.utcnow)
    finished_at = Column(DateTime, nullable=True)

    # Data Scope (What time period does this data cover?)
    # Critical for LLM reasoning: "Do I have November's data?"
    data_range_start = Column(DateTime, nullable=True)
    data_range_end = Column(DateTime, nullable=True)

    # "month", "week", "year", "all"
    time_window = Column(String, default="month")

    # Stats
    total_posts_fetched = Column(Integer, default=0)
    total_posts_filtered = Column(Integer, default=0)

    # Status: "running", "success", "failed"
    status = Column(String, default="running") 
    error_message = Column(String, nullable=True)

    # Relationships
    product = relationship("Product", backref="scrape_sessions")