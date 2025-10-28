import uuid
from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, String, Integer, JSON, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
from sqlalchemy_json import mutable_json_type

from .base import Base


class IntegrationName:
    GOOGLE_DRIVE = "google_drive"  # TODO: use this enum instead of raw string
    AMO = "amo"


class AmoIntegrationStatus:
    PENDING = "pending"
    PROCESSING = "processing"
    ACTIVE = "active"
    FAILED = "failed"
    DEACTIVATED = "deactivated"


class Integration(Base):
    __tablename__ = "integrations"
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    name = Column(String(255))
    status = Column(String(255))
    creds = Column(JSONB)
    external_connection = Column(String(255), nullable=True, default=None)
    table_schema = Column(Text, nullable=True, default=None)
    schema_updated_at = Column(DateTime, nullable=True)

    agent_id = Column(String(36), ForeignKey("agents.id", ondelete="CASCADE"), nullable=False)

    agent = relationship("Agent", back_populates="integrations")
    files = relationship("File", back_populates="integration")
