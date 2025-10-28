from sqlalchemy import Column, DateTime, String, Text, ForeignKey, LargeBinary, Enum, Float, BINARY
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
import uuid
from .base import Base
from datetime import datetime

class CategorizerFile(Base):
    __tablename__ = "categorizerfiles"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))

    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    user = relationship("User", back_populates="categorizerfiles")

    status = Column(String(255), nullable=True)
    content = Column(Text, nullable=True)

    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

