from sqlalchemy import Column, DateTime, String, Text, ForeignKey, LargeBinary, Enum, Float, BINARY
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
import uuid
from .base import Base
from datetime import datetime


class Candidate(Base):
    __tablename__ = "candidates"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))

    agent_id = Column(String(36), ForeignKey("agents.id", ondelete="CASCADE"), nullable=False)
    agent = relationship("Agent", back_populates="candidates")
    
    candidate_data = Column(JSONB)
    evaluation = Column(JSONB)
    
    status = Column(String, default="extracted")

    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    
    def as_dict(self):
        return {
            "id": self.id,
            "candidate_data": self.candidate_data,
            "evaluation": self.evaluation,
            "status": self.status,
        }