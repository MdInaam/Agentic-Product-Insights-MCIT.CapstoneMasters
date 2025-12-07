from sqlalchemy import Column, Integer, String, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from ..db import Base
from datetime import datetime

class Post(Base):
    __tablename__ = "posts"

    id = Column(Integer, primary_key=True, index=True)
    reddit_id = Column(String, unique=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"))

    title = Column(String, default="")
    url = Column(String, default="")
    upvotes = Column(Integer, default=0)
    comments_count = Column(Integer, default=0)
    created_at = Column(DateTime, nullable=True)

    raw_json = Column(String)

    comments_scraped_status = Column(String, default="pending")

    # relationships
    product = relationship("Product", backref="posts")
    comments = relationship("Comment", back_populates="post")
