from typing import List
from fastapi import APIRouter, Depends, Form, UploadFile
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from database.session import get_db
from models import File, User, CategorizerFile
from api.dependencies import clerk_authentication_with_user
from tasks.agent_tasks import structure_agent_task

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



@router.post("/api/upload_categorizer")
async def upload_audit(
    files: List[UploadFile] = File(),
    schema: str = Form(),
    user: User = Depends(clerk_authentication_with_user)
):
    print(schema)

    serialized_files = []
    for file in files:
        content = await file.read()  # Read file content into memory
        serialized_files.append({
            "filename": file.filename,
            "content": content
        })

    structure_agent_task.delay(serialized_files, schema, user.id)

    return {
        "status": "ok"
    }

@router.get("/api/check_categorizer")
async def check_report(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(clerk_authentication_with_user)
):
    # Retrieve the audit file with file_type='reviewed'
    categorize_model = (
        await db.execute(
            select(CategorizerFile).where(
                and_(
                    CategorizerFile.user_id == user.id,
                )
            )
        )
    ).scalars().first()

    if not categorize_model:
        return {
            "status": "ready_to_categorize",
            "content": None
        }

    if categorize_model.status == 'error':
        return {
            "status": "error",
            "content": None
        }
    elif categorize_model.status == 'finished':
        return {
            "status": "finished",
            "content": categorize_model.content
        }
    else:
        return {
            "status":"processing",
            "content": None
        }

