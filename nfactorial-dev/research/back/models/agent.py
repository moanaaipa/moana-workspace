import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, Float, Column, DateTime, ForeignKey, String, Text, JSON, Integer
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import JSONB

from .base import Base

# TODO refactor statuses since they are not used in the logic
class Status():
    DONE = "ready"
    DRAFT = "draft"
    ERROR = "error"
    PARSING = "parsing_files"
    CRAFTING = "crafting_agent"
    RAGGING = "preparing_rag"
    SPOTTED_MORE_FILES = "spotted_more_files"

class AgentType():
    FURY = "fury"
    ARTHUR = "arthur"
    TREBEK = "trebek"
    NURLAN = "nurlan"
    RECRUITER = "recruiter"
    OLEG = "oleg"
    ELVIRA = "elvira"

class Agent(Base):
    __tablename__ = "agents"
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(255), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    user = relationship("User", back_populates="agents")
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    language = Column(String(255), nullable=False, default="en")
    
    name = Column(String(255), nullable=True)
    prompt = Column(String(255), nullable=True)
    status = Column(String(255), nullable=False)  
    type = Column(String(255), nullable=False, default=AgentType.FURY)    
    system_prompt = Column(Text, nullable=True)
    title = Column(String(255), nullable=True)
    faq = Column(JSON, nullable=True)
    loading_messages = Column(JSON, nullable=True)
    assistant_id = Column(String(255), nullable=True)
    vector_store_id = Column(String(255), nullable=True)
    is_shareable = Column(Boolean, default=False, nullable=True) 
    progress = Column(Float, nullable=True, default=0.0)
    total_files_count = Column(Integer, nullable=False, default=0)
    parsed_files_count = Column(Integer, nullable=False, default=0)
    is_active = Column(Boolean, nullable=False, default=True)
    criteria = Column(JSONB, nullable=True)
    logo_url = Column(String(255), nullable=True)
    extra_information = Column(Text, nullable=True, default=None)

    # actual schema that was used to parse the data last time
    actual_criteria = Column(JSONB, nullable=True)
    
    ideal_candidate_description = Column(Text, nullable=True)
    job_description = Column(Text, nullable=True)

    workspaces = relationship("Workspace", back_populates="agent", cascade="all, delete-orphan")
    integrations = relationship("Integration", back_populates="agent", cascade="all, delete-orphan")
    files = relationship("File", back_populates="agent", cascade="all, delete-orphan")
    quizzes = relationship("Quiz", back_populates="agent", cascade="all, delete-orphan")
    candidates = relationship("Candidate", back_populates="agent", cascade="all, delete-orphan")
    insights = relationship("Insight", back_populates="agent", cascade="all, delete-orphan")