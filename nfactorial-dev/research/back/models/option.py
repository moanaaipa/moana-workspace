from sqlalchemy import Boolean, Column, ForeignKey, String, Text, DateTime
from datetime import datetime, timezone
from .base import Base
import uuid
from sqlalchemy.orm import relationship

class Option(Base):
    __tablename__ = "options"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    question_id = Column(String(36), ForeignKey("questions.id", ondelete="CASCADE"), nullable=False)
    option = Column(Text, nullable=False)
    is_correct = Column(Boolean, nullable=False, default=False)
    
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    
    # Correct relationship with Question
    question = relationship("Question", back_populates="options")
    answer_attempts = relationship("AnswerAttempt", back_populates="option", cascade="all, delete-orphan")  
    