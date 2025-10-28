from sqlalchemy import Column, DateTime, String, Text, ForeignKey, LargeBinary, Enum, Float, BINARY
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
import uuid
from .base import Base
from datetime import datetime


class Budget(Base):
    __tablename__ = "budget"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))

    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    user = relationship("User", back_populates="budget_list")

    status = Column(String(255), nullable=True)

    report_json = Column(JSONB)
    report_bytes = Column(LargeBinary)
    bank_statements = relationship("BankStatement", back_populates="budget")
    insights = Column(Text, nullable=True)

    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)


class BankStatement(Base):
    __tablename__ = "bank_statements"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    budget_id = Column(String(36), ForeignKey("budget.id", ondelete="CASCADE"), nullable=False)
    budget = relationship("Budget", back_populates="bank_statements")

    file_bytes = Column(LargeBinary)

    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
