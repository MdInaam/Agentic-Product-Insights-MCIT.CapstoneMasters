from datetime import datetime

from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship

from ..db import Base


class ScrapeSession(Base):
    __tablename__ = "scrape_sessions"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)

    started_at = Column(DateTime, default=datetime.utcnow)
    finished_at = Column(DateTime, nullable=True)

    time_window = Column(String, default="month")  # e.g. "day", "week", "month"

    total_posts_fetched = Column(Integer, default=0)
    total_posts_filtered = Column(Integer, default=0)

    status = Column(String, default="success")  # "running", "success", "failed"
    error_message = Column(String, nullable=True)

    # Optional relationship back to Product
    product = relationship("Product", backref="scrape_sessions")
