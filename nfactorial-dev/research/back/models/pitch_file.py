from sqlalchemy import Column, DateTime, String, Text, ForeignKey, LargeBinary, Enum, Float, BINARY
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
import uuid
from .base import Base
from datetime import datetime


# import enum

# class FileType:
#     FILE = "FILE"


class ReportFile(Base):
    __tablename__ = "reportfiles"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))

    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    user = relationship("User", back_populates="reportfiles")

    progress = Column(Float, nullable=False, default=0.0)

    # file type

    # TODO use enum in db
    # file_type = Column(Enum(FileType), default=FileType.FILE)

    file_type = Column(String(255))
    file_name = Column(String(255))

    # file columns
    file_bytes = Column(LargeBinary)
    report_bytes = Column(LargeBinary)

    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    def as_dict(self):
        return {
            "id": self.id,
            "type": self.file_type,
            "name": self.file_name,
            "progress": self.progress,
        }

