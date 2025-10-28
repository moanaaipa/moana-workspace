from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from .base import Base

class Message(Base):
    __tablename__ = "messages"
    id = Column(Integer, primary_key=True, autoincrement=True)
    workspace_id = Column(String(36), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    author = Column(String(36))
    content = Column(Text)
    type = Column(String(36), default="text")
    workspace = relationship("Workspace", back_populates="messages")
    
    is_liked = Column(Boolean, nullable=True)  
    feedback_text = Column(Text, nullable=True) 
    feedback_category = Column(String(100), nullable=True)  # e.g 
    feedback_submitted_at = Column(DateTime(timezone=True), nullable=True)  # When feedback was submitted

    def as_dict(self):
        return {
            "id": self.id,
            "type": self.type,
            "author": self.author,
            "content": self.content,
        }

