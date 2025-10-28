from sqlalchemy import UUID, Boolean, Column, String, Text, ForeignKey, LargeBinary, Uuid
from sqlalchemy.orm import relationship
import uuid
from .base import Base

class User(Base):
    __tablename__ = "users"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    email = Column(String(255), unique=True, nullable=False)
    clerk_user_id = Column(String(255), nullable=False, unique=True)
    stripe_user_id = Column(String(255), nullable=True, unique=True)
    is_premium = Column(Boolean, default=False)
    fullname = Column(String(255), nullable=True)  # Added nullable fullname field
    image_url = Column(String(2083), nullable=True)  # Added nullable image_url field 

    # Relationships
    usages = relationship("Usage", back_populates="user", cascade="all, delete-orphan") 
    agents = relationship("Agent", back_populates="user", cascade="all, delete-orphan")
    reportfiles = relationship("ReportFile", back_populates="user",cascade="all, delete-orphan")
    auditfiles = relationship("AuditFile", back_populates="user", cascade="all, delete-orphan")
    categorizerfiles = relationship("CategorizerFile", back_populates="user", cascade="all, delete-orphan")
    youtube_videos = relationship("YoutubeVideo", back_populates="user",cascade="all, delete-orphan")
    quizzes = relationship("Quiz", back_populates="owner", cascade="all, delete-orphan")
    answer_attempts = relationship("AnswerAttempt", back_populates="user", cascade="all, delete-orphan")
    budget_list = relationship("Budget", back_populates="user", cascade="all, delete-orphan")
    zarina_videos = relationship("ZarinaVideo", back_populates="user", cascade="all, delete-orphan")
    call_list = relationship("Call", back_populates="user", cascade="all, delete-orphan")