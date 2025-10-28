from sqlalchemy import Column, DateTime, String, Text, ForeignKey, LargeBinary, Enum, Float
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
import uuid
from .base import Base
from datetime import datetime

# import enum


def format_size(size):
    if size is None:
        return "0 B"
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size < 1024:
            return f"{size:.2f} {unit}"
        size /= 1024
    return f"{size:.2f} PB"


class FileType:
    FILE = "FILE"
    WEBFILE = "WEBFILE"


class File(Base):
    __tablename__ = "files"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))

    content = Column(Text)
    content_summary = Column(Text)

    jsonb = Column(JSONB)

    agent_id = Column(String(36), ForeignKey("agents.id", ondelete="CASCADE"), nullable=False)
    agent = relationship("Agent", back_populates="files")

    integration_id = Column(String(36), ForeignKey("integrations.id", ondelete="SET NULL"), nullable=True)
    integration = relationship("Integration", back_populates="files", passive_deletes=True)
    
    progress = Column(Float, nullable=False, default=0.0)

    # file type

    # TODO use enum in db
    # file_type = Column(Enum(FileType), default=FileType.FILE)

    file_type = Column(String(255)) 
    file_name = Column(String(255))
    
    # file columns
    file_bytes = Column(LargeBinary)

    # webfile columns
    webfile_url = Column(Text)

    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    def as_dict(self):
        file_bytes = len(self.file_bytes) if self.file_bytes is not None else None
        return {
            "id": self.id,
            "type": self.file_type,
            "size": format_size(file_bytes),
            "name": self.file_name,
            "progress": self.progress,
        }

