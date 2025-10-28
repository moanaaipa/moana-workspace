from urllib.parse import quote
from fastapi import APIRouter, Depends, Response
from fastapi.exceptions import HTTPException
from sqlalchemy import and_, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from database.session import get_db
from models import (
    ZarinaVideo,
    User,
)
from models.usage import Usage
from api.dependencies import clerk_authentication_with_user
from dataclasses import dataclass

from tasks.agent_tasks import upload_zarina_video_task, process_zarina_video_task
import logging
from fastapi import HTTPException


logger = logging.getLogger(__name__)

router = APIRouter()


@dataclass(frozen=True)
class UploadRequest:
    url: str
    title: str


@router.post("/api/zarina")
async def process_url(
    request: UploadRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(clerk_authentication_with_user),
):
    try:
        usage = (await db.execute(
            select(Usage).filter(
                and_(
                    Usage.user_id == user.id,
                    Usage.is_active == True,
                    text("(details->>'agent_type') = :agent_type")
                )
            ).params(agent_type="lecture")
        )).scalars().first()
        
        # check if user has enough usage
        if not usage or not usage.has_available_quota():
            raise HTTPException(status_code=402, detail="No available usage. Please purchase a plan.")
        
        zarina_video_id = upload_zarina_video_task(request.url, request.title, user.id)

        process_zarina_video_task.delay(zarina_video_id)

        return {
            "status": "ok",
            "zarina_video_id": zarina_video_id,
        }

    except HTTPException as e:
        if e.status_code == 402:
            raise e
        logger.error(f"Error uploading video: {e}")
        await db.rollback()
        raise HTTPException(status_code=500, detail="Error uploading video")
    except Exception as e:
        logger.error(f"Error uploading video: {e}")
        await db.rollback()
        raise HTTPException(status_code=500, detail="Error uploading video")


@router.get("/api/zarina")
async def list_videos(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(clerk_authentication_with_user),
):
    videos = (
        (await db.execute(select(ZarinaVideo).filter_by(user_id=user.id)))
        .scalars()
        .all()
    )

    result = [
        {
            "id": video.id,
            "url": video.url,
            "title": video.title,
            "markdown": video.markdown,
            "created_at": video.created_at,
            "updated_at": video.updated_at,
        }
        for video in videos
    ]

    return result


@router.get("/api/zarina/{video_id}")
async def get_pdf(
    video_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(clerk_authentication_with_user),
):
    video = (
        (await db.execute(select(ZarinaVideo).filter_by(id=video_id))).scalars().first()
    )

    if not video:
        raise HTTPException(status_code=404, detail="Video not found")

    if video.user_id != user.id and user.email != 'support@nfactorial.dev':
        raise HTTPException(status_code=403, detail="Forbidden")

    from graphs.common.md_to_pdf import markdown_to_pdf_bytes

    pdf_bytes = markdown_to_pdf_bytes(video.markdown)

    encoded_filename = quote(f"{video.title}.pdf")

    headers = {
        "Content-Disposition": f"attachment; filename*=UTF-8''{encoded_filename}"
    }

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers=headers,
    )


@dataclass(frozen=True)
class UpdateRequest:
    title: str
    markdown: str


@router.post("/api/zarina/{video_id}")
async def update_video(
    video_id: str,
    request: UpdateRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(clerk_authentication_with_user),
):
    video = (
        (await db.execute(select(ZarinaVideo).filter_by(id=video_id))).scalars().first()
    )

    if not video:
        raise HTTPException(status_code=404, detail="Video not found")

    if video.user_id != user.id and user.email != 'support@nfactorial.dev':
        raise HTTPException(status_code=403, detail="Forbidden")

    if request.title:
        video.title = request.title
    if request.markdown:
        video.markdown = request.markdown

    await db.commit()

    return {
        "id": video.id,
        "url": video.url,
        "title": video.title,
        "markdown": video.markdown,
        "created_at": video.created_at,
        "updated_at": video.updated_at,
    }
