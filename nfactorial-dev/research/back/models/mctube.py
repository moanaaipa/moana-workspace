from datetime import datetime, timezone
import uuid

from sqlalchemy import JSON, Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import JSONB

from .base import Base

from openai.types.audio.transcription_verbose import TranscriptionVerbose


class YouTubeVideoStatus:
    PENDING = "pending"
    DOWNLOADING = "downloading"
    SLICING = "slicing"
    TRANSCRIBING = "transcribing"
    NUGGETSING = "nuggetsing"
    PACKING = "packing"
    ERROR = "error"
    DONE = "done"
    
class YoutubeVideo(Base):
    __tablename__ = "youtube_videos"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))

    user_id = Column(String(255), ForeignKey("users.id"), nullable=True)
    user = relationship("User", back_populates="youtube_videos")
    
    url = Column(String(255), nullable=False)
    status = Column(String(255), nullable=False)
    status_message = Column(Text, nullable=False, default="")
    
    
    title = Column(String(255), nullable=True)
    thumbnail_url = Column(String(255), nullable=True)

    duration = Column(Integer, nullable=True)
    
    slice_size = Column(Integer, nullable=False)
    slice_offset = Column(Integer, nullable=False)

    # list of TranscriptionVerbose in order
    transcripts = Column(JSONB, nullable=True)
    
    nuggets = relationship("YoutubeNugget", back_populates="video")

    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

class YoutubeNugget(Base):
    __tablename__ = "youtube_nuggets"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))

    video_id = Column(String(36), ForeignKey("youtube_videos.id"), nullable=False)
    video = relationship("YoutubeVideo", back_populates="nuggets")

    text = Column(Text, nullable=False)
    reason = Column(Text, nullable=False)
    url = Column(String(255), nullable=False)


    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

# class YoutubeCheeseBurger(Base):
#     __tablename__ = "youtube_cheeseburgers"

#     id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))

#     video_id = Column(String(36), ForeignKey("youtube_videos.id"), nullable=False)
#     video = relationship("YoutubeVideo")

#     nugget_id = Column(String(36), ForeignKey("youtube_nuggets.id"), nullable=False)
#     nugget = relationship("YoutubeNugget")

#     created_at = Column(DateTime, default=datetime.now)
#     updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)