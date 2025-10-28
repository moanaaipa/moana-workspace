import uuid
from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text, LargeBinary
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
from .base import Base


class ExportFile(Base):
    __tablename__ = "export_files"
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    workspace_id = Column(String(36), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False)
    json_data = Column(JSONB, nullable=True)
    excel_bytes = Column(LargeBinary, nullable=True)

    workspace = relationship("Workspace", back_populates="export_files")

