from .base import Base
from sqlalchemy import Column, DateTime, String, Text, ForeignKey, LargeBinary, Enum, JSON
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
import uuid
from datetime import datetime
from enum import Enum as PyEnum

class ScoreEnum(str, PyEnum):
    MISSED = "MISSED"
    BAD = "BAD"
    NOT_BAD = "NOT_BAD"
    GOOD = "GOOD"
    EXCELLENT = "EXCELLENT"

class Call(Base):
    __tablename__ = "calls"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    user = relationship("User", back_populates="call_list")
    status = Column(String(255), nullable=True)
    input_bytes = Column(LargeBinary)
    input_json = Column(JSONB)
    output_bytes = Column(LargeBinary)
    
    # Add full transcription
    transcription = Column(Text, nullable=True)
    
    # Scoring columns
    greeting_score = Column(Enum(ScoreEnum, name="scoreenum"), nullable=True)
    needs_analysis_score = Column(Enum(ScoreEnum, name="scoreenum"), nullable=True)
    solution_presentation_score = Column(Enum(ScoreEnum, name="scoreenum"), nullable=True)
    objection_handling_score = Column(Enum(ScoreEnum, name="scoreenum"), nullable=True)
    closing_attempt_score = Column(Enum(ScoreEnum, name="scoreenum"), nullable=True)
    communication_skills_score = Column(Enum(ScoreEnum, name="scoreenum"), nullable=True)
    overall_structure_score = Column(Enum(ScoreEnum, name="scoreenum"), nullable=True)
    
    # Analysis columns with detailed feedback for each category
    greeting_analysis = Column(JSONB, nullable=True)
    needs_analysis_analysis = Column(JSONB, nullable=True)
    solution_presentation_analysis = Column(JSONB, nullable=True)
    objection_handling_analysis = Column(JSONB, nullable=True)
    closing_attempt_analysis = Column(JSONB, nullable=True)
    communication_skills_analysis = Column(JSONB, nullable=True)
    overall_structure_analysis = Column(JSONB, nullable=True)
    
    # Additional non-scored analysis sections
    client_profile = Column(JSONB, nullable=True)
    call_summary = Column(Text, nullable=True)
    key_points = Column(JSONB, nullable=True)
    action_items = Column(JSONB, nullable=True)
    language_quality = Column(JSONB, nullable=True)
    
    # Add timestamp columns back
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    @property
    def total_score(self):
        score_mapping = {
            None: 0,
            ScoreEnum.MISSED: 0,
            ScoreEnum.BAD: 1,
            ScoreEnum.NOT_BAD: 2,
            ScoreEnum.GOOD: 3,
            ScoreEnum.EXCELLENT: 4
        }
        scores = [
            self.greeting_score,
            self.needs_analysis_score,
            self.solution_presentation_score,
            self.objection_handling_score,
            self.closing_attempt_score,
            self.communication_skills_score,
            self.overall_structure_score
        ]
        return sum(score_mapping[score] for score in scores)
    
    @property
    def max_possible_score(self):
        return 28  # 7 criteria * 4 points max each