from sqlalchemy import Column, Integer, String, ForeignKey, Float
from sqlalchemy.orm import relationship
from ..db import Base

class CommentAnalysis(Base):
    __tablename__ = "comment_analysis"

    id = Column(Integer, primary_key=True, index=True)
    comment_id = Column(Integer, ForeignKey("comments.id"))
    sentiment = Column(String)            # "positive", "neutral", "negative"
    complaint_category = Column(String)   # "irritation", "smell", "durability", etc.
    confidence = Column(Float, default=0) # ML confidence score (optional)
    analysis_json = Column(String)

    comment = relationship("Comment", backref="analysis")
