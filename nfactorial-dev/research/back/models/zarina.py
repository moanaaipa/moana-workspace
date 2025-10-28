from datetime import datetime, timezone
import uuid

from sqlalchemy import JSON, Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import JSONB

from .base import Base

from openai.types.audio.transcription_verbose import TranscriptionVerbose

class ZarinaVideo(Base):
    __tablename__ = "zarina_videos"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))

    user_id = Column(String(255), ForeignKey("users.id"), nullable=True)
    user = relationship("User", back_populates="zarina_videos")
    
    url = Column(String(255), nullable=False)

    title = Column(String(255), nullable=True)

    slice_size = Column(Integer, nullable=True)
    slice_offset = Column(Integer, nullable=True)

    # list of TranscriptionVerbose in order
    transcripts = Column(JSONB, nullable=True)
    markdown = Column(Text, nullable=True)
    
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    
    frames = relationship("ZarinaVideoFrame", back_populates="video")

class ZarinaVideoFrame(Base):
    __tablename__ = "zarina_video_frames"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    
    video_id = Column(String(36), ForeignKey("zarina_videos.id"), nullable=False)
    video = relationship("ZarinaVideo", back_populates="frames")
    
    # in seconds
    frame_time = Column(Integer, nullable=False)
    reason = Column(Text, nullable=False)
    
    b64_img = Column(Text, nullable=True)
    description = Column(Text, nullable=True)
    
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    
        