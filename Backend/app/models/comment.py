from datetime import datetime

from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, Boolean
from sqlalchemy.orm import relationship

from ..db import Base


class Comment(Base):
    __tablename__ = "comments"

    id = Column(Integer, primary_key=True, index=True)

    # which post this comment belongs to
    post_id = Column(Integer, ForeignKey("posts.id"), nullable=False)

    # Reddit identifiers
    reddit_comment_id = Column(String, unique=True, index=True)

    # nesting info
    # reddit_comment_id of the parent comment; NULL for top-level comments
    parent_comment_id = Column(String, nullable=True)

    # reddit_comment_id of the top-level ancestor in the thread
    root_comment_id = Column(String, nullable=True)

    # nesting depth: 0 = top-level, 1 = reply to top-level, 2 = reply to reply, etc.
    depth = Column(Integer, default=0)

    # actual content and metadata
    body = Column(String, default="")
    upvotes = Column(Integer, default=0)
    created_at = Column(DateTime, nullable=True)  # from Reddit's created_utc

    # full raw JSON from Reddit for future-proofing
    raw_json = Column(String)

    # analysis pipeline status for this comment
    # values: "pending", "in_progress", "done", "failed"
    comment_analysis_status = Column(String, default="pending")

    # ratio info: has this comment been "ratioed" by one of its direct children?
    is_ratioed = Column(Boolean, default=False)

    # relationship back to Post
    
    post = relationship("Post", back_populates="comments")