from sqlalchemy import Boolean, Column, ForeignKey, String, Text, DateTime
from datetime import datetime, timezone
from .base import Base
import uuid
from sqlalchemy.orm import relationship

class Question(Base):
    __tablename__ = "questions"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    quiz_id = Column(String(36), ForeignKey("quizzes.id", ondelete="CASCADE"), nullable=False)
    question = Column(Text, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    
    quiz = relationship("Quiz", back_populates="questions")
    options = relationship("Option", back_populates="question", cascade="all, delete-orphan")
    answer_attempts = relationship("AnswerAttempt", back_populates="question", cascade="all, delete-orphan")  # Added relationship
