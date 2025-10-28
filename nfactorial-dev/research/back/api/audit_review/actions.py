from typing import List
import uuid
from fastapi import APIRouter, Depends, Response, UploadFile
from fastapi.exceptions import HTTPException
from sqlalchemy import and_, func, select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from database.session import get_db
from models import File, User, Usage
from models.audit_file import AuditFile
from api.dependencies import clerk_authentication_with_user
from tasks.agent_tasks import generate_audit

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



@router.post("/api/upload_audit")
async def upload_audit(
        files: List[UploadFile] = File(),
        question_file: UploadFile = File(),
        db: AsyncSession = Depends(get_db),
        user: User = Depends(clerk_authentication_with_user)
):
    # Get librarian usage
    result = await db.execute(
        select(Usage)
        .where(
            and_(
                Usage.user_id == user.id,
                Usage.is_active == True,
                func.json_extract_path_text(Usage.details, 'agent_type') == 'librarian'
            )
        )
    )
    usage = result.scalar_one_or_none()
    
    if not usage:
        raise HTTPException(
            status_code=402,
            detail={
                "message": "No active subscription or trial",
                "trial_expired": True
            }
        )

    if not usage.has_available_quota():
        stats = usage.get_usage_stats()
        raise HTTPException(
            status_code=402,
            detail={
                "message": "Page limit exceeded",
                "usage_stats": stats
            }
        )

    try:
        # Process question file
        if question_file:
            file_data = await question_file.read()
            question_file_row = AuditFile(
                id=str(uuid.uuid4()),
                user_id=user.id,
                file_type="question_file",
                file_name=question_file.filename,
                file_bytes=file_data,
            )
            db.add(question_file_row)
            
            # Create empty reviewed file
            reviewed_empty_file = AuditFile(
                id=str(uuid.uuid4()),
                user_id=user.id,
                file_type="reviewed",
                file_name=f"audit_for_{user.email}.pdf",
            )
            final_file_id = reviewed_empty_file.id
            db.add(reviewed_empty_file)

            # Process input files
            file_bytes_list = []
            for file in files:
                file_data = await file.read()
                audit_file_row = AuditFile(
                    id=str(uuid.uuid4()),
                    user_id=user.id,
                    file_type="audit_file",
                    file_name=file.filename,
                    file_bytes=file_data,
                )
                db.add(audit_file_row)
                file_bytes_list.append((file.filename, file_data))

            await db.commit()

            # Start auditing process
            generate_audit.delay(file_bytes_list, file_data, final_file_id)

            return {
                "status": "ok",
                "usage_stats": usage.get_usage_stats()
            }
            
    except Exception as e:
        logger.error(f"Error in upload_audit: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail="An error occurred while processing your files"
        )

@router.get("/api/check_audit")
async def check_report(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(clerk_authentication_with_user)
):
    # Retrieve the audit file with file_type='reviewed'
    audit_file = (
        await db.execute(
            select(AuditFile).where(
                and_(
                    AuditFile.user_id == user.id,
                    AuditFile.file_type == 'reviewed'
                )
            )
        )
    ).scalars().first()

    if not audit_file:
        return {
            "status": "ready_to_review",
        }

    if audit_file.file_bytes:
        return {
            "status": "ready_to_download"
        }
    else:
        return {
            "status": "processing"
        }




@router.get("/api/download_audit")
async def download_report(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(clerk_authentication_with_user)
):
    # Retrieve the audit file with file_type='reviewed'
    audit_file = (
        await db.execute(
            select(AuditFile).where(
                and_(
                    AuditFile.user_id == user.id,
                    AuditFile.file_type == 'reviewed'
                )
            )
        )
    ).scalars().first()

    if not audit_file:
        raise HTTPException(status_code=404, detail="Reviewed audit file not found")

    return Response(content=audit_file.file_bytes, media_type="application/octet-stream")


@router.get("/api/delete_audit")
async def delete_report(
        db: AsyncSession = Depends(get_db),
        user: User = Depends(clerk_authentication_with_user)
):
    await db.execute(
        delete(AuditFile).where(AuditFile.user_id == user.id)
    )
    await db.commit()

    return {
        "status": "ok"
    }


