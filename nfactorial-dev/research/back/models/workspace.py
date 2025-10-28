import uuid
from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, String, Integer, JSON
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
from sqlalchemy_json import mutable_json_type

from .base import Base


TABLE_COLUMN_MIN_WIDTH = 100
TABLE_COLUMN_MAX_WIDTH = 400
TABLE_COLUMN_WIDTH_OFFSET = 32
TABLE_COLUMN_WIDTH_HEADER_MULTIPLIER = 10
TABLE_COLUMN_WIDTH_ROW_MULTIPLIER = 8


class Workspace(Base):
    __tablename__ = "workspaces"
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    created_at = Column(DateTime, default=datetime.utcnow)
    
    name = Column(String(255))    
    global_status = Column(JSON)
    owner_id = Column(String(36))

    chat_agent = Column(mutable_json_type(dbtype=JSONB, nested=True))  
    agent_id = Column(String(36), ForeignKey("agents.id", ondelete="CASCADE"), nullable=False)
    is_shareable = Column(Boolean, default=False, nullable=True)

    messages = relationship("Message", back_populates="workspace", cascade="all, delete-orphan")
    agent = relationship("Agent", back_populates="workspaces")
    export_files = relationship("ExportFile", back_populates="workspace", cascade="all, delete-orphan")
    
    table_settings = Column(JSON)

    def as_global_status(self):
        return self.global_status if self.global_status else {}
    
    def calc_table_settings(self, table, schema):
        if not table or len(table) == 0:
            self.table_settings = {}
            return

        # Get all unique keys across all rows
        all_keys = set()
        for row in table:
            all_keys.update(row.keys())

        if schema:
            for row in schema:
                all_keys.add(row["name"])                
            
        # Calculate max width for each column based on content length
        widths = {}
        for key in all_keys:
            # Start with length of header
            max_width = len(str(key)) * TABLE_COLUMN_WIDTH_HEADER_MULTIPLIER + TABLE_COLUMN_WIDTH_OFFSET
            
            # Check width needed for each row's value
            for row in table:
                if key in row:
                    value_width = len(str(row[key])) * TABLE_COLUMN_WIDTH_ROW_MULTIPLIER + TABLE_COLUMN_WIDTH_OFFSET
                    max_width = max(max_width, value_width)

            widths[key] = min(max(max_width, TABLE_COLUMN_MIN_WIDTH), TABLE_COLUMN_MAX_WIDTH)

        return {
            "widths": widths,
            "schema": schema
        }

    def get_table_settings(self, table, schema):
        if not self.table_settings:
            self.table_settings = self.calc_table_settings(table, schema)
        return self.table_settings
