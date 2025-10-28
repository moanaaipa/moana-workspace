import csv
from datetime import datetime, timedelta, timezone
from math import ceil
from typing import List
import uuid
from fastapi import APIRouter, Depends, Response, UploadFile, Query
from fastapi.exceptions import HTTPException
from sqlalchemy import and_, select, func, text
from sqlalchemy.ext.asyncio import AsyncSession
from io import BytesIO
from database.session import get_db
from models import User, Call
from api.dependencies import get_usage_service, clerk_authentication_with_user
from models.usage import Usage
from services.usage_service import UsageService
from .dependencies import clerk_authentication
from tasks.agent_tasks import process_unified_call_task
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload
import json
import logging
from dataclasses import dataclass
import pandas as pd
from pydantic import BaseModel
from core.config import Config

logger = logging.getLogger(__name__)
router = APIRouter()

config = Config()

class DownloadAllRequest(BaseModel):
    report_ids: List[str]

class GoogleDriveFile(BaseModel):
    id: str
    name: str
    file_type: str
    isFolder: bool

class GoogleDriveUploadRequest(BaseModel):
    files: List[GoogleDriveFile]
    accessToken: str

@router.post("/api/calls/google-drive/upload")
async def calls_upload_from_drive(
    request: GoogleDriveUploadRequest,
    db: AsyncSession = Depends(get_db),
    clerk_user_id: str = Depends(clerk_authentication),
    user: User = Depends(clerk_authentication_with_user),
    usage_service: UsageService = Depends(get_usage_service)    
):
    try:
        user = (await db.execute(select(User).filter_by(clerk_user_id=clerk_user_id))).scalars().first()
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        # Initialize Google Drive API client
        try:
            creds = Credentials(token=request.accessToken)
            drive_service = build("drive", "v3", credentials=creds)
        except Exception as e:
            logger.error(f"Error initializing Google Drive API: {str(e)}")
            raise HTTPException(status_code=500, detail="Failed to initialize Google Drive API")

        # Get or validate usage limits
        usage = (await db.execute(
            select(Usage)
            .where(
                and_(
                    Usage.user_id == user.id,
                    Usage.is_active == True,
                    func.json_extract_path_text(Usage.details, 'agent_type') == 'calls'
                )
            )
        )).scalar_one_or_none()

        if not usage:
            default_details = {
                "agent_type": "calls",
                "media_uploaded": 0,
                "media_upload_limit": 10,
                "free_trial_days": 3
            }
            
            usage = Usage(
                id=str(uuid.uuid4()),
                user_id=user.id,
                details=default_details,
                is_active=True
            )
            db.add(usage)
            await db.commit()
            await db.refresh(usage)

        # Check limits
        current_count = usage.details.get("media_uploaded", 0)
        limit = usage.details.get("media_upload_limit", 0)
        
        if current_count + len(request.files) > limit:
            raise HTTPException(
                status_code=402, 
                detail=f"Upload limit exceeded. Current: {current_count}, Limit: {limit}, Trying to upload: {len(request.files)}"
            )

        call_ids = []
        processed_files = 0

        for file in request.files:
            try:
                # Get file metadata
                metadata = drive_service.files().get(fileId=file.id, fields="name,mimeType").execute()
                file_name = metadata.get("name", f"unknown_{file.id}")
                mime_type = metadata.get("mimeType", "")

                # Download file content
                request = drive_service.files().get_media(fileId=file.id)
                file_content = BytesIO()
                downloader = MediaIoBaseDownload(file_content, request)

                done = False
                while not done:
                    status, done = downloader.next_chunk()

                file_content.seek(0)
                input_data = file_content.read()

                # Check file type
                file_ext = file_name.lower().split(".")[-1]
                is_media = file_ext in {"mp3", "wav", "mp4", "mov", "avi"}
                is_call_data = file_ext in {"csv", "xls", "xlsx"}

                if not (is_media or is_call_data):
                    continue  # Skip unsupported files

                input_id = str(uuid.uuid4())

                if is_call_data:
                    # Process CSV/Excel
                    if file_ext == "csv":
                        df = pd.read_csv(BytesIO(input_data))
                    else:
                        df = pd.read_excel(BytesIO(input_data))
                    
                    call = Call(
                        id=input_id,
                        user_id=user.id,
                        input_bytes=bytes(),
                        input_json=df.to_dict(orient='records'),
                        status="Queued for processing"
                    )
                else:
                    # Process media file
                    call = Call(
                        id=input_id,
                        user_id=user.id,
                        input_bytes=input_data,
                        input_json=[{
                            "original_filename": file_name,
                            "file_size": len(input_data)
                        }],
                        status="Queued for processing"
                    )

                db.add(call)
                call_ids.append(input_id)
                processed_files += 1

                # Update usage counter
                await db.execute(
                    text("""
                        UPDATE usages 
                        SET details = jsonb_set(
                            details::jsonb, 
                            '{media_uploaded}', 
                            (COALESCE((details->>'media_uploaded')::int, 0) + 1)::text::jsonb
                        )
                        WHERE user_id = :user_id 
                        AND is_active = true 
                        AND details->>'agent_type' = 'calls'
                    """),
                    {"user_id": user.id}
                )
                
                await db.commit()
                
                # Queue processing task
                process_unified_call_task.delay(input_id)

            except Exception as e:
                logger.error(f"Error processing Google Drive file {file.id}: {str(e)}")
                continue

        if not call_ids:
            raise HTTPException(status_code=400, detail="No valid files were processed")

        return {
            "status": "ok",
            "report_ids": call_ids,
            "eta": f"5 minutes per file, {len(call_ids)} files queued"
        }

    except HTTPException as he:
        raise he
    except Exception as e:
        logger.error(f"Unexpected error in calls_upload_from_drive: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Unexpected error: {str(e)}")

@router.post("/api/calls/upload")
async def calls_upload(
    files: List[UploadFile] = [],
    db: AsyncSession = Depends(get_db),
    clerk_user_id: str = Depends(clerk_authentication),
    user: User = Depends(clerk_authentication_with_user),
    usage_service: UsageService = Depends(get_usage_service)    
):
    try:
        user = (await db.execute(select(User).filter_by(clerk_user_id=clerk_user_id))).scalars().first()
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        if not files:
            raise HTTPException(status_code=400, detail="No file uploaded")

        # Get or create usage record
        usage = (await db.execute(
            select(Usage)
            .where(
                and_(
                    Usage.user_id == user.id,
                    Usage.is_active == True,
                    func.json_extract_path_text(Usage.details, 'agent_type') == 'calls'
                )
            )
        )).scalar_one_or_none()

        if not usage:
            default_details = {
                "agent_type": "calls",
                "media_uploaded": 0,
                "media_upload_limit": 10,
                "trial_end": (datetime.now(timezone.utc) + timedelta(days=3)).isoformat(),
                "is_trial": True,
                "trial_status": "active"
            }
            
            usage = Usage(
                id=str(uuid.uuid4()),
                user_id=user.id,
                details=default_details,
                is_active=True
            )
            db.add(usage)
            await db.commit()
            await db.refresh(usage)

        # Check limits before processing
        current_count = usage.details.get("media_uploaded", 0)
        limit = usage.details.get("media_upload_limit", 0)
        
        if current_count + len(files) > limit:
            raise HTTPException(
                status_code=402, 
                detail=f"Upload limit exceeded. Current: {current_count}, Limit: {limit}, Trying to upload: {len(files)}"
            )

        first_ext = files[0].filename.lower().split(".")[-1]
        is_media = first_ext in {"mp3", "wav", "mp4", "mov", "avi"}
        is_call_data = first_ext in {"csv", "xls", "xlsx"}

        if not (is_media or is_call_data):
            raise HTTPException(status_code=400, detail="Unsupported file type")

        if is_call_data and len(files) > 1:
            raise HTTPException(status_code=400, detail="Only one file allowed for call analysis")

        call_ids = []
        processed_files = 0

        try:
            if is_call_data:
                # Process CSV/Excel
                file = files[0]
                input_data = await file.read()
                file_extension = file.filename.lower().split(".")[-1]

                if file_extension == "csv":
                    csv_reader = csv.DictReader(input_data.decode('utf-8-sig').splitlines())
                    the_list = [row for row in csv_reader]
                else:  # xls/xlsx
                    file_stream = BytesIO(input_data)
                    df_dict = pd.read_excel(file_stream, sheet_name=None)
                    the_list = next(iter(df_dict.values())).to_dict(orient='records')

                input_id = str(uuid.uuid4())
                call = Call(
                    id=input_id,
                    user_id=user.id,
                    input_bytes=bytes(),
                    input_json=the_list,
                    status="Queued for processing"
                )
                db.add(call)
                call_ids.append(input_id)
                await db.commit()
                
                # Queue processing task immediately
                process_unified_call_task.delay(input_id)

            else:
                # Process media files one by one
                for file in files:
                    input_id = str(uuid.uuid4())
                    input_data = await file.read()
                    call = Call(
                        id=input_id,
                        user_id=user.id,
                        input_bytes=input_data,
                        input_json=[{
                            "original_filename": file.filename,
                            "file_size": len(input_data)
                        }],
                        status="Queued for processing"
                    )
                    db.add(call)
                    call_ids.append(input_id)
                    processed_files += 1

                    # Update usage counter for each file
                    await db.execute(
                        text("""
                            UPDATE usages 
                            SET details = jsonb_set(
                                details::jsonb, 
                                '{media_uploaded}', 
                                (COALESCE((details->>'media_uploaded')::int, 0) + 1)::text::jsonb
                            )
                            WHERE user_id = :user_id 
                            AND is_active = true 
                            AND details->>'agent_type' = 'calls'
                        """),
                        {"user_id": user.id}
                    )
                    
                    await db.commit()
                    
                    # Queue processing task immediately after each file is saved
                    process_unified_call_task.delay(input_id)

            return {
                "status": "ok",
                "report_ids": call_ids,
                "eta": f"5 minutes per file, {len(call_ids)} files queued"
            }

        except Exception as e:
            await db.rollback()
            logger.error(f"Error processing files: {str(e)}")
            raise HTTPException(status_code=500, detail=f"Error processing files: {str(e)}")

    except HTTPException as he:
        raise he
    except Exception as e:
        logger.error(f"Unexpected error in calls_upload: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Unexpected error: {str(e)}")
    
@router.get("/api/calls/status/{call_id}")
async def get_status(
    call_id: str,
    db: AsyncSession = Depends(get_db),
    clerk_user_id: str = Depends(clerk_authentication)
):
    result = await db.execute(select(Call).where(Call.id == call_id))
    call = result.scalar_one_or_none()
    if not call:
        raise HTTPException(status_code=404, detail="Call not found")

    result = await db.execute(select(User).where(User.clerk_user_id == clerk_user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if call.user_id != user.id and user.email != 'support@nfactorial.dev':
        raise HTTPException(status_code=403, detail="Forbidden")

    return {
        "status": call.status,
    }


@dataclass(frozen=True)
class DownloadRequest:
    report_id: str


@router.post("/api/calls/download")
async def download(
    request: DownloadRequest,
    db: AsyncSession = Depends(get_db),
    clerk_user_id: str = Depends(clerk_authentication)
):
    result = await db.execute(select(Call).where(Call.id == request.report_id))
    call = result.scalar_one_or_none()
    if not call:
        raise HTTPException(status_code=404, detail="Call not found")

    result = await db.execute(select(User).where(User.clerk_user_id == clerk_user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if call.user_id != user.id and user.email != 'support@nfactorial.dev':
        raise HTTPException(status_code=403, detail="Forbidden")
    
    if not call.output_bytes:
        raise HTTPException(status_code=400, detail="Report not ready yet")
    
    return Response(
        content=call.output_bytes,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

@router.get("/api/calls/history")
async def get_call_history(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    clerk_user_id: str = Depends(clerk_authentication)
):
    try:
        # Get user
        user = (await db.execute(
            select(User).filter_by(clerk_user_id=clerk_user_id)
        )).scalar_one_or_none()
        
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        # Get total count
        total_count = await db.execute(
            select(func.count(Call.id)).filter_by(user_id=user.id)
        )
        total = total_count.scalar()
        
        # Get paginated calls with proper ordering
        query = select(Call).filter_by(user_id=user.id)
        
        # Use created_at for ordering if it exists
        if hasattr(Call, 'created_at'):
            query = query.order_by(Call.created_at.desc())
        else:
            # Fallback to ID-based ordering
            query = query.order_by(Call.id.desc())
        
        calls = (await db.execute(
            query.offset((page - 1) * page_size).limit(page_size)
        )).scalars().all()
        
        # Helper function to safely get enum value
        def get_score_value(score):
            if not score:
                return None
            try:
                return score.value  # This gets the string value of the enum
            except:
                return str(score)  # Fallback to string representation
        
        return {
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": ceil(total / page_size) if total else 1,
            "calls": [
                {
                    "id": call.id,
                    "status": call.status,
                    "created_at": call.created_at.isoformat() if hasattr(call, 'created_at') and call.created_at else None,
                    "filename": call.input_json[0].get("original_filename") if call.input_json else "Unknown",
                    "scores": {
                        "total": call.total_score,
                        "max_possible": call.max_possible_score,
                        "details": {
                            "greeting": get_score_value(call.greeting_score),
                            "needs_analysis": get_score_value(call.needs_analysis_score),
                            "solution_presentation": get_score_value(call.solution_presentation_score),
                            "objection_handling": get_score_value(call.objection_handling_score),
                            "closing_attempt": get_score_value(call.closing_attempt_score),
                            "communication_skills": get_score_value(call.communication_skills_score),
                            "overall_structure": get_score_value(call.overall_structure_score)
                        }
                    }
                }
                for call in calls
            ]
        }
    except Exception as e:
        print(f"Error in get_call_history: {str(e)}")
        # Include more detailed error information
        import traceback
        error_details = traceback.format_exc()
        print(f"Detailed error: {error_details}")
        raise HTTPException(
            status_code=500,
            detail=f"Internal server error: {str(e)}"
        )

@router.get("/api/calls/{call_id}")
async def get_call_details(
    call_id: str,
    db: AsyncSession = Depends(get_db),
    clerk_user_id: str = Depends(clerk_authentication)
):
    try:
        # Get user
        user = (await db.execute(
            select(User).filter_by(clerk_user_id=clerk_user_id)
        )).scalar_one_or_none()
        
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        # Get call with validation
        call = (await db.execute(
            select(Call).filter_by(id=call_id, user_id=user.id)
        )).scalar_one_or_none()
        
        if not call:
            raise HTTPException(status_code=404, detail="Call not found")
        
        # Parse or extract data from input_json if available
        call_details = call.input_json[0] if call.input_json else {}
        
        # Helper function to safely get enum value
        def get_score_value(score):
            if not score:
                return None
            try:
                return score.value  # This gets the string value of the enum
            except:
                return str(score)  # Fallback to string representation
        
        scores_details = {
            "greeting": get_score_value(call.greeting_score),
            "needs_analysis": get_score_value(call.needs_analysis_score),
            "solution_presentation": get_score_value(call.solution_presentation_score),
            "objection_handling": get_score_value(call.objection_handling_score),
            "closing_attempt": get_score_value(call.closing_attempt_score),
            "communication_skills": get_score_value(call.communication_skills_score),
            "overall_structure": get_score_value(call.overall_structure_score)
        }
        
        # Build response with detailed analysis
        response = {
            "id": call.id,
            "status": call.status,
            "created_at": call.created_at.isoformat() if hasattr(call, 'created_at') and call.created_at else None,
            "updated_at": call.updated_at.isoformat() if hasattr(call, 'updated_at') and call.updated_at else None,
            "filename": call_details.get("original_filename", "Unknown"),
            "scores": {
                "total": call.total_score if hasattr(call, 'total_score') else None,
                "max_possible": call.max_possible_score if hasattr(call, 'max_possible_score') else None,
                "details": scores_details
            },
            "analysis": {
                "transcript": call.transcription or call_details.get("transcript", ""),
                "call_summary": call.call_summary or call_details.get("call_summary", ""),
                "client_profile": call.client_profile or call_details.get("client_profile", {}),
                "key_points": call.key_points or call_details.get("key_points", []),
                "action_items": call.action_items or call_details.get("action_items", []),
                "language_quality": call.language_quality or call_details.get("language_quality", {})
            },
            "detailed_analysis": {
                "greeting": call.greeting_analysis or {},
                "needs_analysis": call.needs_analysis_analysis or {},
                "solution_presentation": call.solution_presentation_analysis or {},
                "objection_handling": call.objection_handling_analysis or {},
                "closing_attempt": call.closing_attempt_analysis or {},
                "communication_skills": call.communication_skills_analysis or {},
                "overall_structure": call.overall_structure_analysis or {}
            }
        }
        
        return response
    
    except Exception as e:
        print(f"Error in get_call_details: {str(e)}")
        import traceback
        error_details = traceback.format_exc()
        print(f"Detailed error: {error_details}")
        raise HTTPException(
            status_code=500,
            detail=f"Internal server error: {str(e)}"
        )
@router.post("/api/calls/download-all")
async def download_all(
    request: DownloadAllRequest = None,
    db: AsyncSession = Depends(get_db),
    clerk_user_id: str = Depends(clerk_authentication)
):
    user = (await db.execute(
        select(User).filter_by(clerk_user_id=clerk_user_id)
    )).scalar_one_or_none()
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Если переданы конкретные report_ids, используем их
    if request and request.report_ids:
        calls = (await db.execute(
            select(Call)
            .where(Call.user_id == user.id)
            .where(Call.id.in_(request.report_ids))
        )).scalars().all()
    else:
        # Иначе получаем все отчеты пользователя с output_bytes
        calls = (await db.execute(
            select(Call)
            .where(Call.user_id == user.id)
            .where(Call.output_bytes != None)
            .order_by(Call.created_at.desc())
        )).scalars().all()
    
    if not calls:
        raise HTTPException(status_code=404, detail="No processed reports found")

    combined_data = []
    summary_data = []

    # Helper function to safely get enum value
    def get_score_value(score):
        if not score:
            return None
        try:
            return score.value  # This gets the string value of the enum
        except:
            return str(score)  # Fallback to string representation

    for idx, call in enumerate(calls):
        try:
            # Добавляем данные для сводной таблицы
            filename = call.input_json[0].get('original_filename', 'Unknown') if call.input_json else f'Report_{idx+1}'
            
            summary_entry = {
                'Filename': filename,
                'Created At': call.created_at,
                'Status': call.status,
                'Total Score': call.total_score,
                'Max Possible': call.max_possible_score,
                'Report ID': call.id,
                # Добавляем все критерии оценок
                'Greeting': get_score_value(call.greeting_score),
                'Needs Analysis': get_score_value(call.needs_analysis_score),
                'Solution Presentation': get_score_value(call.solution_presentation_score),
                'Objection Handling': get_score_value(call.objection_handling_score),
                'Closing Attempt': get_score_value(call.closing_attempt_score),
                'Communication Skills': get_score_value(call.communication_skills_score),
                'Overall Structure': get_score_value(call.overall_structure_score),
            }
            summary_data.append(summary_entry)
            
            # Обрабатываем детальные данные отчета
            if call.output_bytes:
                df = pd.read_excel(BytesIO(call.output_bytes))
                df['Report Source'] = filename
                df['Report ID'] = call.id
                combined_data.append(df)
                
        except Exception as e:
            logger.error(f"Error processing report {call.id}: {str(e)}")
            continue

    output = BytesIO()
    
    if not summary_data:
        raise HTTPException(status_code=400, detail="No valid report data found.")
    
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        # Создаем сводный лист со всеми критериями
        summary_df = pd.DataFrame(summary_data)
        summary_df.to_excel(writer, sheet_name='Summary', index=False)
        
        # Создаем детальный лист по каждому звонку
        for idx, call in enumerate(calls):
            if idx < 10:  # Ограничиваем количество листов для предотвращения ошибок
                try:
                    sheet_name = f"Call_{idx+1}_{call.id[:8]}"  # Короткое имя листа
                    
                    # Получаем все данные анализа для этого звонка
                    call_data = {
                        'Report ID': call.id,
                        'Filename': call.input_json[0].get('original_filename', 'Unknown') if call.input_json else f'Report_{idx+1}',
                        'Created At': call.created_at,
                        'Status': call.status,
                        'Total Score': call.total_score,
                        'Max Possible': call.max_possible_score,
                        
                        # Добавляем детальную информацию о каждом критерии
                        'Greeting Score': get_score_value(call.greeting_score),
                        'Needs Analysis Score': get_score_value(call.needs_analysis_score),
                        'Solution Presentation Score': get_score_value(call.solution_presentation_score),
                        'Objection Handling Score': get_score_value(call.objection_handling_score),
                        'Closing Attempt Score': get_score_value(call.closing_attempt_score),
                        'Communication Skills Score': get_score_value(call.communication_skills_score),
                        'Overall Structure Score': get_score_value(call.overall_structure_score),
                        
                        # Добавляем транскрипцию и саммари
                        'Transcription': call.transcription,
                        'Call Summary': call.call_summary,
                    }
                    
                    # Преобразуем JSON-поля в строки для Excel
                    detail_fields = [
                        ('Greeting Analysis', call.greeting_analysis),
                        ('Needs Analysis', call.needs_analysis_analysis),
                        ('Solution Presentation', call.solution_presentation_analysis),
                        ('Objection Handling', call.objection_handling_analysis),
                        ('Closing Attempt', call.closing_attempt_analysis),
                        ('Communication Skills', call.communication_skills_analysis),
                        ('Overall Structure', call.overall_structure_analysis),
                        ('Client Profile', call.client_profile),
                        ('Key Points', call.key_points),
                        ('Action Items', call.action_items),
                        ('Language Quality', call.language_quality)
                    ]
                    
                    for field_name, field_value in detail_fields:
                        if field_value:
                            try:
                                if isinstance(field_value, dict) or isinstance(field_value, list):
                                    call_data[field_name] = json.dumps(field_value, ensure_ascii=False)
                                else:
                                    call_data[field_name] = str(field_value)
                            except:
                                call_data[field_name] = str(field_value)
                    
                    # Создаем DataFrame и записываем в Excel
                    # Преобразуем словарь в DataFrame с двумя столбцами: Категория и Значение
                    df_details = pd.DataFrame({
                        'Category': list(call_data.keys()),
                        'Value': list(call_data.values())
                    })
                    df_details.to_excel(writer, sheet_name=sheet_name, index=False)
                    
                except Exception as e:
                    logger.error(f"Error creating detail sheet for call {call.id}: {str(e)}")
        
        # Объединяем все данные в один DataFrame (если есть)
        if combined_data:
            final_df = pd.concat(combined_data, ignore_index=True)
            final_df.to_excel(writer, sheet_name='Combined Reports', index=False)

    output.seek(0)
    current_date = datetime.now().strftime("%Y%m%d")
    filename = f"all_reports_{current_date}.xlsx"
    
    return Response(
        content=output.getvalue(),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"'
        }
    )