from sqlalchemy import Column, DateTime, String, Text, ForeignKey, LargeBinary, Enum, Float, BINARY
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
import uuid
from .base import Base
from datetime import datetime


# import enum

# class FileType:
#     FILE = "FILE"


class AuditFile(Base):
    __tablename__ = "auditfiles"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))

    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    user = relationship("User", back_populates="auditfiles")

    # file columns
    file_bytes = Column(LargeBinary, nullable=True, default=None)
    file_type = Column(String(255))
    file_name = Column(String(255))


    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

