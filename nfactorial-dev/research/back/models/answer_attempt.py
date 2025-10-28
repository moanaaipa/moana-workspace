import uuid
from sqlalchemy import Boolean, Column, ForeignKey, String, Integer, DateTime
from datetime import datetime
from .base import Base
from sqlalchemy.orm import relationship

class AnswerAttempt(Base):
    __tablename__ = "answer_attempts"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    question_id = Column(String(36), ForeignKey("questions.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    option_id = Column(String(36), ForeignKey("options.id", ondelete="CASCADE"), nullable=False)
    is_correct = Column(Boolean, nullable=False)
    attempt_count = Column(Integer, nullable=False, default=1)
    created_at = Column(DateTime, default=datetime.now, nullable=False)

    user = relationship("User", back_populates="answer_attempts")
    question = relationship("Question", back_populates="answer_attempts")
    option = relationship("Option", back_populates="answer_attempts")