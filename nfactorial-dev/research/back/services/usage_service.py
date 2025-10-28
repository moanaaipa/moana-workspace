from datetime import datetime, timedelta, timezone
from fastapi import HTTPException
from sqlalchemy import and_, func, select, update
from models.usage import Usage
from database.session import AsyncSession

class UsageService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_active_usage(self, user_id, agent_type):
        result = await self.db.execute(
            select(Usage)
            .where(
                and_(
                    Usage.user_id == user_id,
                    Usage.is_active == True,
                    func.json_extract_path_text(Usage.details, 'agent_type') == agent_type
                )
            )
        )
        usage = result.scalar_one_or_none()
        return usage

    async def create_agent_with_trial(self, user_id, agent_type):
        # Calculate trial end date
        trial_end = (datetime.now(timezone.utc) + timedelta(days=3)).isoformat()
        
        usage = Usage(
            user_id=user_id, 
            is_active=True, 
            details={
                'agent_type': agent_type,
                'is_trial': True,
                'trial_end': trial_end,
                'trial_status': 'active'
            }
        )
        
        match agent_type:
            case 'q/a':
                usage.details.update({
                    'shallow_search_limit': 100,
                    'deep_search_limit': 0,
                    'shallow_search_used': 0,
                    'deep_search_used': 0,
                    'model': 'gpt'
                })
            case 'table':
                usage.details.update({
                    'file_upload_limit': 100,
                    'files_uploaded': 0
                })
            case 'youtube':
                usage.details.update({
                    'youtube_video_limit': 10,
                    'videos_created': 0
                })
            case 'lecture':
                usage.details.update({
                    'lecture_video_limit': 10,
                    'videos_created': 0
                })
            case 'librarian':
                usage.details.update({
                    'input_files_pages_limit': 100,
                    'question_files_pages_limit': 100,
                    'input_files_pages_uploaded': 0,
                    'question_files_pages_uploaded': 0
                })
            case 'hr':
                usage.details.update({
                    'chat_messages_limit': 10,
                    'chat_messages_sent': 0
                })
            case 'oleg':
                usage.details.update({
                    'chat_messages_limit': 10,
                    'chat_messages_sent': 0
                })
            case 'elvira':
                usage.details.update({
                    'chat_messages_limit': 10,
                    'chat_messages_sent': 0
                })
            case 'budget':
                usage.details.update({
                    'budgets_limit': 1,
                    'budgets_created': 0
                })
            case 'recruiter':
                usage.details.update({
                    'candidates_upload_limit': 1000,
                    'candidates_uploaded': 0
                })
            case 'calls':
                usage.details.update({
                    'media_upload_limit': 10,
                    'media_uploaded': 0
                })
            case _:
                raise HTTPException(status_code=400, detail="Invalid agent type")
        
        self.db.add(usage)
        await self.db.commit()
        await self.db.refresh(usage)
        return usage  

    async def usage_validate(self, user_id: str, agent_type: str) -> Usage:
        print('validating usage', agent_type)
        # Retrieve usage by user_id and agent_type
        usage = await self.get_active_usage(user_id, agent_type)
        if not usage:
            paywalled_agent = agent_type in ['oleg']
            if paywalled_agent:
                # If paywalled agent, raise an exception
                raise HTTPException(
                    status_code=402, 
                    detail={
                        "message": "Trial required",
                        "trial_required": True,
                    }
                )
            # If not exists, create a usage with free trial
            usage = await self.create_agent_with_trial(user_id, agent_type)
            return usage
        print(usage.as_dict()) 
        # Check if user has enough usage
        if not usage.has_available_quota():
            # If not, raise an exception
            raise HTTPException(
                status_code=402, 
                detail={
                    "message": usage.get_quota_message(),
                    "usage_stats": usage.get_usage_stats(),
                    "trial_expired": usage.is_trial_expired(),
                    "limit_reached": not usage.has_available_quota()
                }
            )
        return usage
    
    ### AGENT SPECIFIC METHODS ###
    
    async def increment_videos_created(self, usage):
        currently_created_videos = usage.details.get('videos_created', 0)
        usage.details['videos_created'] = currently_created_videos + 1
        await self.db.execute(
            update(Usage)
            .where(Usage.id == usage.id)
            .values(details=usage.details)
        )
        await self.db.commit()
        return usage