from datetime import datetime, timezone
from dataclasses import dataclass
from dateutil.relativedelta import relativedelta
import json
import logging

from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy import and_, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
import redis.asyncio as aioredis

from database.session import get_db
from models import YoutubeVideo, User
from models.usage import Usage
from api.dependencies import clerk_authentication_with_user, get_usage_service
from services.usage_service import UsageService
from tasks.agent_tasks import upload_youtube_video_task, process_youtube_video_task
from core.config import config


logger = logging.getLogger(__name__)

router = APIRouter()


@dataclass(frozen=True)
class UploadRequest:
    url: str


@router.post("/api/mctube")
async def order_nuggets(
    request: UploadRequest,
    usage_service: UsageService = Depends(get_usage_service),
    user: User = Depends(clerk_authentication_with_user),
):
    try:
        usage = await usage_service.usage_validate(user.id, 'youtube')
                
        youtube_video_id = upload_youtube_video_task(request.url, user.id)
        
        await usage_service.increment_videos_created(usage)
        
        updated_stats = usage.get_usage_stats()
        videos_left = updated_stats["youtube_video_limit"] - updated_stats["videos_created"]
        
        process_youtube_video_task.delay(youtube_video_id)

        return {
            "status": "ok",
            "youtube_video_id": 1,
            "is_new_trial": usage.created_at == datetime.now(timezone.utc).replace(microsecond=0),
            "videos_left": videos_left,
            "trial_days_left": usage.get_trial_days_left()
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error uploading video: {e}")
        raise HTTPException(status_code=500, detail="Error uploading video")

@router.get("/api/mctube")
async def list_videos(
    db: AsyncSession = Depends(get_db),
    page: int = Query(1, ge=1, description="Page number, must be 1 or higher"),
    page_size: int = Query(
        10, ge=1, le=1000, description="Number of items per page, between 1 and 1000"
    ),
):
    cache_key = f"mctube_videos:{page}:{page_size}"    
    redis = aioredis.from_url(config.CELERY_BROKER_URL)
    cached_data = await redis.get(cache_key)
    if cached_data:
        return json.loads(cached_data)

    offset = (page - 1) * page_size

    # Query for videos with limit and offset
    videos_query = (
        select(YoutubeVideo)
        .filter(YoutubeVideo.status == "done")
        .options(selectinload(YoutubeVideo.nuggets))
        .order_by(YoutubeVideo.created_at.desc())
        .offset(offset)
        .limit(page_size)
    )

    result = await db.execute(videos_query)
    videos = result.scalars().all()

    result = [
        {
            "id": video.id,
            "url": video.url,
            "title": video.title,
            "thumbnail_url": video.thumbnail_url,
            "nuggets": [
                {
                    "id": nugget.id,
                    "text": nugget.text,
                    "reason": nugget.reason,
                    "url": nugget.url,
                    "created_at": nugget.created_at,
                    "updated_at": nugget.updated_at,
                }
                for nugget in video.nuggets
            ],
            "status": video.status,
            "status_message": video.status_message,
            "created_at": video.created_at,
            "updated_at": video.updated_at,
        }
        for video in videos
    ]

    
    # Cache for 10 minutes
    # Convert datetime objects to ISO format strings before JSON serialization
    for video in result:
        video["created_at"] = video["created_at"].isoformat()
        video["updated_at"] = video["updated_at"].isoformat()
        for nugget in video["nuggets"]:
            nugget["created_at"] = nugget["created_at"].isoformat()
            nugget["updated_at"] = nugget["updated_at"].isoformat()
    await redis.set(cache_key, json.dumps(result), ex=600)

    return result


@router.get("/api/mctube/my")
async def list_videos(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(clerk_authentication_with_user),
):
    videos = (
        (
            await db.execute(
                select(YoutubeVideo)
                .filter_by(user_id=user.id)
                .options(selectinload(YoutubeVideo.nuggets))
                .order_by(YoutubeVideo.created_at.desc())
            )
        )
        .scalars()
        .all()
    )

    def get_eta(video):
        if not video:
            return ""
        if not video.duration:
            return ""
        eta = max((video.duration // 25) * 60, 300)
        intervals = ["days", "hours", "minutes", "seconds"]
        eta_ai = relativedelta(seconds=eta)
        eta_ai_str = " ".join(
            "{} {}".format(getattr(eta_ai, k), k)
            for k in intervals
            if getattr(eta_ai, k)
        )
        return eta_ai_str

    result = [
        {
            "id": video.id,
            "url": video.url,
            "title": video.title,
            "thumbnail_url": video.thumbnail_url,
            "eta": get_eta(video),
            "nuggets": [
                {
                    "id": nugget.id,
                    "text": nugget.text,
                    "reason": nugget.reason,
                    "url": nugget.url,
                    "created_at": nugget.created_at,
                    "updated_at": nugget.updated_at,
                }
                for nugget in video.nuggets
            ],
            "status": video.status,
            "status_message": video.status_message,
            "created_at": video.created_at,
            "updated_at": video.updated_at,
        }
        for video in videos
    ]

    return result

@router.get("/api/mctube/video/{video_id}")
async def get_video_by_id(
    video_id: str,
    db: AsyncSession = Depends(get_db),
):
    # Get video with eager loading of nuggets
    video = (
        (await db.execute(
            select(YoutubeVideo)
            .filter_by(id=video_id)
            .options(selectinload(YoutubeVideo.nuggets))
        ))
        .scalars()
        .first()
    )

    if not video:
        raise HTTPException(status_code=404, detail="Video not found")

    def get_eta(video):
        if not video:
            return ""
        if not video.duration:
            return ""
        eta = max((video.duration // 25) * 60, 300)
        intervals = ["days", "hours", "minutes", "seconds"]
        eta_ai = relativedelta(seconds=eta)
        eta_ai_str = " ".join(
            "{} {}".format(getattr(eta_ai, k), k)
            for k in intervals
            if getattr(eta_ai, k)
        )
        return eta_ai_str

    # Format response using the same structure as list endpoint
    result = {
        "id": video.id,
        "url": video.url,
        "title": video.title,
        "thumbnail_url": video.thumbnail_url,
        "eta": get_eta(video),
        "nuggets": [
            {
                "id": nugget.id,
                "text": nugget.text,
                "reason": nugget.reason,
                "url": nugget.url,
                "created_at": nugget.created_at,
                "updated_at": nugget.updated_at,
            }
            for nugget in video.nuggets
        ],
        "status": video.status,
        "status_message": video.status_message,
        "created_at": video.created_at,
        "updated_at": video.updated_at,
    }

    return result

@router.post("/api/mctube/promo")
async def apply_promo_code(
    request: dict,
    usage_service: UsageService = Depends(get_usage_service),
    user: User = Depends(clerk_authentication_with_user),
):
    if request.get("code") != "PRODUCTHUNT":
        raise HTTPException(status_code=400, detail="Invalid promo code")

    try:
        existing_usage = await usage_service.get_active_usage(user.id, 'youtube')
        if existing_usage:
            existing_usage.is_active = False
            await usage_service.db.commit()

        # Create new trial usage
        usage = await usage_service.create_agent_with_trial(user.id, 'youtube')
        
        return {
            "status": "ok",
            "usage_stats": usage.get_usage_stats(),
            "trial_days_left": usage.get_trial_days_left()
        }

    except Exception as e:
        logger.error(f"Error applying promo code: {str(e)}")
        raise HTTPException(status_code=500, detail="Error applying promo code")