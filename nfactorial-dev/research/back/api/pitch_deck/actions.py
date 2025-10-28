from typing import List
import uuid
from fastapi import APIRouter, Depends, Response, UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database.session import get_db
from models import User, ReportFile
from api.dependencies import clerk_authentication_with_user
from tasks.agent_tasks import generate_report

import logging

logger = logging.getLogger(__name__)

def format_size(size):
    if size is None:
        return "0 B"
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size < 1024:
            return f"{size:.2f} {unit}"
        size /= 1024
    return f"{size:.2f} PB"

router = APIRouter()



@router.post("/api/upload_pitch_deck")
async def upload_pitch_deck(
        files: List[UploadFile] = [],
        db: AsyncSession = Depends(get_db),
        user: User = Depends(clerk_authentication_with_user)
):
    report_file = (await db.execute(select(ReportFile).filter_by(user_id=user.id))).scalars().first()
    if not report_file:
        for file in files:
            file_data = await file.read()
            # print(file_data)
            temp_id = str(uuid.uuid4())
            row = ReportFile(
                id=temp_id,
                user_id = user.id,
                file_type="processing",
                file_name=file.filename,
                file_bytes=file_data,
            )
            db.add(row)
            await db.commit()
            generate_report.delay(temp_id, file_data)
    else:
        for file in files:
            file_data = await file.read()
            report_file.file_bytes = file_data
            report_file.file_type = "processing"
            await db.commit()
            generate_report.delay(report_file.id, file_data)

    return {
        "status":"ok"
    }

@router.get("/api/check_report")
async def check_report(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(clerk_authentication_with_user)
):
    report_file = await db.execute(select(ReportFile).filter(ReportFile.user_id == user.id))
    report_file = report_file.scalars().first()

    if report_file is None:
        return {
            "status":"no",
        }

    return {
        "status":report_file.file_type
    }


@router.get("/api/download_report")
async def download_report(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(clerk_authentication_with_user)
):
    report_file = (await db.execute(select(ReportFile).filter_by(user_id=user.id))).scalars().first()
    return Response(content=report_file.report_bytes, media_type="application/octet-stream")


@router.get("/api/delete_report")
async def delete_report(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(clerk_authentication_with_user)
):
    report_file  = (await db.execute(select(ReportFile).filter_by(user_id=user.id))).scalars().first()
    report_file.report_bytes = None
    report_file.file_type = "no"
    await db.commit()


    return {
            "status":"ok"
    }


