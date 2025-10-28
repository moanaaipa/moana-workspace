from datetime import datetime, timezone
import uuid
import base64

from sqlalchemy import Column, DateTime, ForeignKey, LargeBinary, String, Text
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import JSONB

from .base import Base

class InsightTypes:
    IMAGE = "image"
    CHART = "chart"
    
class Insight(Base):
    __tablename__ = "insights"
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    agent_id = Column(String(36), ForeignKey("agents.id", ondelete="CASCADE"), nullable=False)

    type = Column(String(255), nullable=False)
    
    text_data = Column(Text, nullable=True)
    binary_data = Column(LargeBinary, nullable=True)
    json_data = Column(JSONB, nullable=True)

    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    agent = relationship("Agent", back_populates="insights")
    
    def as_dict(self):
        if self.type == InsightTypes.IMAGE:
            return {
                "id": self.id,
                "type": self.type,
                "content": base64.b64encode(self.binary_data).decode('utf-8') if self.binary_data else None,
            }

        if self.type == InsightTypes.CHART:
            return {
                "id": self.id,
                "type": self.type,
                "content": self.json_data,
            }
        
        raise ValueError(f"Unknown insight type: {self.type}")
