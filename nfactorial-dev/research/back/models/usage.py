from datetime import datetime, timedelta, timezone
import json
from typing import Optional, Dict, Any
from sqlalchemy import JSON, Boolean, Column, String, DateTime, ForeignKey, and_, text
from sqlalchemy.orm import relationship
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import uuid
from .base import Base

# Model
class Usage(Base):
    __tablename__ = "usages"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(255), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    stripe_product_id = Column(String(255), nullable=True)
    details = Column(JSON, default={})
    is_active = Column(Boolean, default=True)
    
    created_at = Column(
        DateTime(timezone=True), 
        default=lambda: datetime.now(timezone.utc)
    )
    updated_at = Column(
        DateTime(timezone=True), 
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc)
    )
    
    user = relationship("User", back_populates="usages")

    def get_agent_type(self) -> Optional[str]:
        """Get the agent type from details"""
        return self.details.get("agent_type")
        
    def as_dict(self) -> Dict[str, Any]:
        """Get the details as a dictionary"""
        return self.details
        
    def is_in_free_trial(self) -> bool:
        """Check if the agent is in free trial period"""
        try:
            if not self.details.get("is_trial"):
                return False
                
            if not self.details.get("trial_end"):
                return False
                
            trial_end = datetime.fromisoformat(self.details["trial_end"])
            return datetime.now(timezone.utc) <= trial_end
        except (ValueError, TypeError):
            return False
    
    def get_trial_days_left(self) -> int:
        """Get remaining trial days"""
        try:
            if not self.details.get("is_trial"):
                return 0
                
            if not self.details.get("trial_end"):
                return 0
                
            trial_end = datetime.fromisoformat(self.details["trial_end"])
            delta = trial_end - datetime.now(timezone.utc)
            days_left = delta.days + (1 if delta.seconds > 0 else 0)
            return max(0, days_left)
        except (ValueError, TypeError):
            return 0

    def has_available_quota(self) -> bool:
        """Check quota limits for specific agent type"""
        agent_type = self.get_agent_type()
        
        match agent_type:
            case "youtube" | "lecture":
                videos_created = self.details.get("videos_created", 0)
                limit_key = f"{agent_type}_video_limit"
                video_limit = self.details.get(limit_key, 0)
                return video_limit > 0 and videos_created < video_limit
                
            case "q/a":
                shallow_used = self.details.get("shallow_search_used", 0)
                shallow_limit = self.details.get("shallow_search_limit", 0)
                deep_used = self.details.get("deep_search_used", 0)
                deep_limit = self.details.get("deep_search_limit", 0)
                
                has_shallow = shallow_limit > 0 and shallow_used < shallow_limit
                has_deep = deep_limit > 0 and deep_used < deep_limit
                return has_shallow or has_deep
                
            case "librarian":
                input_pages_used = self.details.get("input_files_pages_uploaded", 0)
                input_pages_limit = self.details.get("input_files_pages_limit", 0)
                question_pages_used = self.details.get("question_files_pages_uploaded", 0)
                question_pages_limit = self.details.get("question_files_pages_limit", 0)
                
                has_input_quota = input_pages_limit > 0 and input_pages_used < input_pages_limit
                has_question_quota = question_pages_limit > 0 and question_pages_used < question_pages_limit
                return has_input_quota and has_question_quota
                
            case "hr" | "oleg" | "elvira":
                chat_messages_sent = self.details.get("chat_messages_sent", 0)
                chat_messages_limit = self.details.get("chat_messages_limit", 0)
                return chat_messages_limit > 0 and chat_messages_sent < chat_messages_limit
            
            case "budget":
                budgets_created = self.details.get("budgets_created", 0)
                budgets_limit = self.details.get("budgets_limit", 0)
                return budgets_limit > 0 and budgets_created < budgets_limit
            
            case "recruiter":
                candidates_uploaded = self.details.get("candidates_uploaded", 0)
                cadndiates_upload_limit = self.details.get("candidates_upload_limit", 0)
                return cadndiates_upload_limit > 0 and candidates_uploaded < cadndiates_upload_limit
                
            case "calls":
                media_uploaded = self.details.get("media_uploaded", 0)
                media_upload_limit = self.details.get("media_upload_limit", 0)
                return media_upload_limit > 0 and media_uploaded < media_upload_limit
                
            case _:
                return False

    def is_trial_expired(self) -> bool:
        """Check if the agent's free trial has expired"""
        return self.details.get("is_trial", False) and self.get_trial_days_left() == 0
        
    def get_usage_stats(self):
        agent_type = self.get_agent_type()
        
        match agent_type:
            case 'q/a':
                base_stats = {
                    "shallow_search_used": self.details.get("shallow_search_used", 0),
                    "shallow_search_limit": self.details.get("shallow_search_limit", 0),
                    "deep_search_used": self.details.get("deep_search_used", 0),
                    "deep_search_limit": self.details.get("deep_search_limit", 0),
                }
            case "table":
                base_stats = {
                    "files_upload_limit": self.details.get("files_upload_limit", 0),
                    "files_uploaded": self.details.get("files_uploaded", 0),
                }
            case 'youtube':
                base_stats = {
                    "videos_created": self.details.get("videos_created", 0),
                    "youtube_video_limit": self.details.get("youtube_video_limit", 0),
                }
            case 'lecture':
                base_stats = {
                    "videos_created": self.details.get("videos_created", 0),
                    "lecture_video_limit": self.details.get("lecture_video_limit", 0),
                }
            case 'librarian':
                base_stats = {
                    "input_files_pages_uploaded": self.details.get("input_files_pages_uploaded", 0),
                    "input_files_pages_limit": self.details.get("input_files_pages_limit", 0),
                    "question_files_pages_uploaded": self.details.get("question_files_pages_uploaded", 0),
                    "question_files_pages_limit": self.details.get("question_files_pages_limit", 0),
                }
            case 'hr' | 'oleg' | 'elvira':
                base_stats = {
                    "chat_messages_sent": self.details.get("chat_messages_sent", 0),
                    "chat_messages_limit": self.details.get("chat_messages_limit", 0),
                }
            case 'budget':
                base_stats = {
                    "budgets_created": self.details.get("budgets_created", 0),
                    "budgets_limit": self.details.get("budgets_limit", 0),
                }
            case 'recruiter':
                base_stats = {
                    "candidates_uploaded": self.details.get("candidates_uploaded", 0),
                    "candidates_upload_limit": self.details.get("candidates_upload_limit", 0),
                }
            case 'calls':
                base_stats = {
                    "media_uploaded": self.details.get("media_uploaded", 0),
                    "media_upload_limit": self.details.get("media_upload_limit", 0),
                }
        
        # Add trial information
        base_stats.update({
            "is_trial": self.details.get("is_trial", False),
            "trial_days_left": self.get_trial_days_left(),
            "trial_status": self.details.get("trial_status"),
            "trial_end": self.details.get("trial_end")
        })
        
        return base_stats

    def get_quota_message(self) -> str:
        """Get quota exceeded message based on agent type"""
        if not self.is_active:
            return "Your subscription is not active. Please check your subscription status."
            
        agent_type = self.get_agent_type()
        match agent_type:
            case "q/a":
                shallow_used = self.details.get("shallow_search_used", 0)
                shallow_limit = self.details.get("shallow_search_limit", 0)
                deep_used = self.details.get("deep_search_used", 0)
                deep_limit = self.details.get("deep_search_limit", 0)
                
                if shallow_limit > 0 and shallow_used >= shallow_limit and deep_limit > 0 and deep_used >= deep_limit:
                    return "Both quick search and deep search limits reached"
                elif shallow_limit > 0 and shallow_used >= shallow_limit:
                    return "Quick search limit reached"
                elif deep_limit > 0 and deep_used >= deep_limit:
                    return "Deep search limit reached"
            
            case "table":
                files_uploaded = self.details.get("files_uploaded", 0)
                files_upload_limit = self.details.get("files_upload_limit", 0)
                
                if files_upload_limit > 0 and files_uploaded >= files_upload_limit:
                    return "Table upload limit reached"
                
            case "youtube" | "lecture":
                videos_created = self.details.get("videos_created", 0)
                limit_key = f"{agent_type}_video_limit"
                video_limit = self.details.get(limit_key, 0)
                
                if video_limit > 0 and videos_created >= video_limit:
                    prefix = "Lecture video" if agent_type == "lecture" else "Video"
                    return f"{prefix} creation limit reached"
                
            case "librarian":
                input_used = self.details.get("input_files_pages_uploaded", 0)
                input_limit = self.details.get("input_files_pages_limit", 0)
                question_used = self.details.get("question_files_pages_uploaded", 0)
                question_limit = self.details.get("question_files_pages_limit", 0)
                
                if input_limit > 0 and input_used >= input_limit and question_limit > 0 and question_used >= question_limit:
                    return "Both input and question page limits reached"
                elif input_limit > 0 and input_used >= input_limit:
                    return "Input page limit reached"
                elif question_limit > 0 and question_used >= question_limit:
                    return "Question page limit reached"
                
            case "hr" | "oleg" | "elvira":
                messages_sent = self.details.get("chat_messages_sent", 0)
                messages_limit = self.details.get("chat_messages_limit", 0)
                
                if messages_limit > 0 and messages_sent >= messages_limit:
                    return "Chat message limit reached"
            
            case "budget":
                budgets_created = self.details.get("budgets_created", 0)
                budgets_limit = self.details.get("budgets_limit", 0)
                
                if budgets_limit > 0 and budgets_created >= budgets_limit:
                    return "Budget creation limit reached"
            
            case "recruiter":
                candidates_uploaded = self.details.get("candidates_uploaded", 0)
                cadndiates_upload_limit = self.details.get("cadndiates_upload_limit", 0)
                
                if cadndiates_upload_limit > 0 and candidates_uploaded >= cadndiates_upload_limit:
                    return "Candidate upload limit reached"
                
            case "calls":
                media_uploaded = self.details.get("media_uploaded", 0)
                media_upload_limit = self.details.get("media_upload_limit", 0)
                
                if media_upload_limit > 0 and media_uploaded >= media_upload_limit:
                    return "Calls media upload limit reached"
            case _:
                return "Invalid agent type"
        
        if self.is_in_free_trial():
            return "Free trial expired"
            
        return "No available quota. Please purchase a plan."

