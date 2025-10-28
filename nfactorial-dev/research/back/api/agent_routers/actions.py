from datetime import datetime, timezone
import json
import logging
import random
import uuid
from dataclasses import dataclass, field
from typing import List, Optional

from fastapi import APIRouter, Depends, Form, UploadFile
from fastapi.responses import Response
from fastapi.exceptions import HTTPException
from pydantic import BaseModel
from sqlalchemy import and_, desc, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from api.notifier import AsyncNotifier, get_async_notifier
from core.config import config
from core.posthog_log import posthog_log as posthog
from database.session import get_db
from models import Workspace, Agent, File, FileType, User, Insight, ExportFile, Message
from models.agent import AgentType, Status
from models.answer_attempt import AnswerAttempt
from models.question import Question
from models.quiz import Quiz
from api.dependencies import clerk_authentication_with_user, get_usage_service, protected_route
from api.recruiter.actions import process_excel_file
from services.usage_service import UsageService
from tasks.agent_tasks import validate_file_task, process_file_task, split_file_task
from tasks.tasks import (
    chat_message as chat_message_task,
    chat_message_arthur as chat_message_arthur_task,
    chat_message_nurlan as chat_message_nurlan_task,
    chat_message_oleg as chat_message_oleg_task,
    chat_message_elvira as chat_message_elvira_task,
    create_workspace as create_workspace_task,
)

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

@router.get("/api/agent/export-file/{file_id}/preview")
async def preview_table_file(
    file_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(clerk_authentication_with_user),
):
    """
    Endpoint to preview an exported Excel file.
    Returns processed data in the same format as the upload endpoint.
    """
    try:
        # Get the file from database
        table_file = (
            await db.execute(
                select(ExportFile)
                .where(ExportFile.id == file_id)
            )
        ).scalars().first()
        
        if not table_file:
            raise HTTPException(status_code=404, detail="Table file not found.")
        
        # Process the Excel file using the same function as upload endpoint
        excel_data = process_excel_file(table_file.excel_bytes)
        
        return {
            "status": "success",
            "message": "Excel file processed successfully",
            "data": excel_data
        }
        
    except Exception as e:
        logger.error(f"Error processing Excel file for preview: {e}")
        raise HTTPException(status_code=500, detail=f"Error generating preview: {str(e)}")   

@router.get("/api/agent/export-file/{file_id}/download")
async def download_table_file(
        file_id: str,
        db: AsyncSession = Depends(get_db),
        user: User = Depends(clerk_authentication_with_user),
):
    table_file = (
        await db.execute(
            select(ExportFile)
            .where(ExportFile.id == file_id)
        )
    ).scalars().first()

    if not table_file:
        raise HTTPException(status_code=404, detail="Table file not found.")

    return Response(content=table_file.excel_bytes,
                    media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


@router.get('/api/status')
async def get_status():
    return {"status": "ok"}


@router.post("/api/agent/{agent_id}/chat")
async def create_chat(
    agent_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(clerk_authentication_with_user),
):
    agent = (
        (await db.execute(select(Agent).filter_by(id=agent_id)))
        .scalars()
        .first()
    )
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    

    workspace_id = str(uuid.uuid4())
    create_workspace_task.apply(args=[agent.id, workspace_id, user.id])

    # get workspace by agent_id and workspace_id
    workspace = (
        (
            await db.execute(
                select(Workspace).filter_by(
                    id=workspace_id,
                    agent_id=agent.id,
                )
            )
        )
        .scalars()
        .first()
    )
    
    return {
        "status": "Workspace created",
        "workspace_id": workspace.id,
    }


@dataclass(frozen=True)
class ChatRequest:
    prompt: str
    workspace_id: str
    agent_id: str
    deep_search: bool = False

@router.post("/api/message/")
async def chat_message(
    request: ChatRequest,
    db: AsyncSession = Depends(get_db),
    notifier: AsyncNotifier = Depends(get_async_notifier),
    user: User = Depends(clerk_authentication_with_user),
    usage_service: UsageService = Depends(get_usage_service),
):
    agent = (
        (await db.execute(select(Agent).filter_by(id=request.agent_id)))
        .scalars()
        .first()
    )
    print(agent.type)

    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    posthog.capture(f'user_id_{user.id}', 'Chat Message Received', {
        'agent_id': request.agent_id,
        'prompt': request.prompt
    })

    workspace_id = request.workspace_id
    if workspace_id:
        workspace = (
            (
                await db.execute(
                    select(Workspace).filter_by(
                        id=request.workspace_id,
                        agent_id=agent.id,
                    )
                )
            )
            .scalars()
            .first()
        )
        
        posthog.capture(f'user_id_{user.id}', 'Workspace Retrieved', {
            'workspace_id': workspace_id,
            'agent_id': agent.id
        })

        if not workspace:
            raise HTTPException(status_code=404, detail="Workspace not found")
    else:
        workspace_id = str(uuid.uuid4())
        create_workspace_task.apply(args=[agent.id, workspace_id, user.id])
        # get workspace by agent_id and workspace_id
        workspace = (
            (
                await db.execute(
                    select(Workspace).filter_by(
                        id=workspace_id,
                        agent_id=agent.id,
                    )
                )
            )
            .scalars()
            .first()
        )
        
        posthog.capture(f'user_id_{user.id}', 'Workspace Created', {
            'workspace_id': workspace_id,
            'agent_id': agent.id
        })
    
    message = request.prompt

    if workspace.agent.language == "ru":
        workspace.global_status = {"color": "yellow", "desc": "Думаю"}
    else:
        workspace.global_status = {"color": "yellow", "desc": "Processing"}
    await db.commit()
    await notifier.notify(
        workspace.id,
        json.dumps(
            {
                "action": "update",
                "item": "workspace",
                "object": workspace.as_global_status(),
            }
        ),
    )

    print(workspace.agent.type)

    # refactor this
    if workspace.agent.type == AgentType.FURY:
        await usage_service.usage_validate(user.id, 'q/a')
        chat_message_task.delay(workspace.id, message, request.deep_search)
    elif workspace.agent.type == AgentType.ARTHUR:
        chat_message_arthur_task.delay(workspace.id, message)
    elif workspace.agent.type == AgentType.NURLAN:
        await usage_service.usage_validate(user.id, 'hr')
        chat_message_nurlan_task.delay(workspace.id, message)
    elif workspace.agent.type == AgentType.OLEG:
        await usage_service.usage_validate(user.id, AgentType.OLEG)
        chat_message_oleg_task.delay(workspace.id, message)
    elif workspace.agent.type == AgentType.ELVIRA:
        await usage_service.usage_validate(user.id, AgentType.ELVIRA)
        chat_message_elvira_task.delay(workspace.id, message)
    else:
        raise ValueError(f"Unknown agent type: {workspace.agent.type}") 
     
    posthog.capture(f'user_id_{user.id}', 'Chat Message Task Initiated', {
        'workspace_id': workspace.id,
        'message': message,
        'deep_search': request.deep_search
    })

    return {
        "status": "Message sent",
        "workspace_id": workspace.id,
    }

@dataclass(frozen=True)
class FeedbackRequest:
    message_id: int
    is_liked: Optional[bool] = None
    feedback_text: Optional[str] = None
    feedback_category: Optional[str] = None

@router.post("/api/message/feedback")
async def submit_message_feedback(
    request: FeedbackRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(clerk_authentication_with_user),
):
    message = (
        (await db.execute(select(Message).filter_by(id=request.message_id)))
        .scalars()
        .first()
    )
    
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")
    
    message.is_liked = request.is_liked
    message.feedback_text = request.feedback_text
    message.feedback_category = request.feedback_category
    message.feedback_submitted_at = datetime.now(timezone.utc)
    
    await db.commit()
    
    posthog.capture(f'user_id_{user.id}', 'Message Feedback Submitted', {
        'message_id': message.id,
        'workspace_id': message.workspace_id,
        'is_liked': request.is_liked,
        'has_feedback_text': request.feedback_text is not None,
        'feedback_category': request.feedback_category
    })
    
    return {
        "status": "Feedback submitted",
        "message_id": message.id
    }

@dataclass(frozen=True)
class ShareAgentRequest:
    agent_id: str
    is_shareable: bool

@router.post("/api/agent/share")
async def share_agent(
        request: ShareAgentRequest, 
        db: AsyncSession = Depends(get_db), 
        user: User = Depends(clerk_authentication_with_user),
    ):

    agent = (
        (await db.execute(select(Agent).filter_by(id=request.agent_id, user_id=user.id)))
        .scalars()
        .first()
    )
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    if agent.user_id != user.id and user.email != 'support@nfactorial.dev':
        raise HTTPException(status_code=403, detail="User not allowed to share this agent")

    agent.is_shareable = request.is_shareable
    await db.commit()
    return {
        "status": f"Agent shareable status updated to {request.is_shareable}",
        "agent_id": agent.id,
        "is_shareable": agent.is_shareable,
    }

@protected_route()
@router.get('/api/workspaces/{workspace_id}')
async def get_workspace_by_id(
    workspace_id: str,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Workspace).where(Workspace.id == workspace_id)
    )
    workspace = result.scalar_one_or_none()

    if not workspace:
        raise HTTPException(status_code=404, detail="Workspace not found")

    return {
        "workspace_id": workspace.id,
        "name": workspace.name,
        "global_status": workspace.global_status,
    }

def agent_type_to_name(agent_type):
    if agent_type == AgentType.FURY:
        return "Q/A agent"
    if agent_type == AgentType.ARTHUR:
        return "Table agent"
    if agent_type == AgentType.NURLAN:
        return "Data analyst agent"
    return agent_type

@router.get('/api/agents/')
async def get_user_agents_with_workspaces(
    user: User = Depends(clerk_authentication_with_user),
    db: AsyncSession = Depends(get_db)
):
    # Check if user is a super account
    is_super_account = user.email == 'support@nfactorial.dev'

    if is_super_account:
        # Super accounts can see all agents + workspaces
        agents_query = (
            select(Agent)
            .where(
                Agent.is_active == True,
                Agent.status == Status.DONE
            )
            .options(
                selectinload(Agent.workspaces)
            )
            .order_by(
                Agent.created_at.desc()
            ).limit(
                40 # Limit to 40 agents 
            )
        )
    else:
        # Regular user query (unchanged)
        workspace_exists_subquery = (
            select(1)
            .filter(
                Workspace.owner_id == user.id,
                Workspace.agent_id == Agent.id
            )
            .exists()
        )

        agents_query = (
            select(Agent)
            .where(
                or_(
                    Agent.user_id == user.id,
                    and_(
                        Agent.is_shareable == True,
                        workspace_exists_subquery
                    )
                ),
                Agent.is_active == True,
                Agent.status == Status.DONE
            )
            .options(
                selectinload(Agent.workspaces)
            )
            .order_by(
                Agent.created_at.desc()
            )
        )

    result = await db.execute(agents_query)
    agents = result.scalars().all()

    return [
        {
            "agent_id": agent.id,
            "name": agent.name if agent.name else agent_type_to_name(agent.type),
            "title": agent.title,
            "is_shareable": agent.is_shareable,
            "language": agent.language,
            "workspaces": [
                {
                    "id": ws.id,
                    "name": ws.name,
                    "created_at": ws.created_at,
                }
                for ws in agent.workspaces
            ],
        }
        for agent in agents
    ]

@protected_route()
@router.get("/api/chat/{chat_id}")
async def get_chat_by_id(
    chat_id: str,
    db: AsyncSession = Depends(get_db),
):
    """
    Get a chat by ID. Primarily serves for checking if a particular chat can be shown to a particalar user or not.

    Args:
        chat_id (str): ID of the chat.

    Returns:
        A dict with the chat ID, user ID, and whether the chat is shareable.
    """
    query = select(Workspace).where(Workspace.id == chat_id)
    result = await db.execute(query)
    chat = result.scalar_one_or_none()

    if chat is None:
        raise HTTPException(status_code=404, detail="Chat not found")

    return {
        "chat_id": chat.id,
        "user_id": chat.owner_id,
        "is_shareable": chat.is_shareable,
    }

@router.get("/api/agent/{agent_id}")
async def get_agent_by_id(
    agent_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(clerk_authentication_with_user),
):
    query = select(Agent).where(Agent.id == agent_id)
    result = await db.execute(query)
    agent = result.scalar_one_or_none()

    if agent is None:
        raise HTTPException(status_code=404, detail="Agent not found")
    if user.email != 'support@nfactorial.dev':
        if agent.user_id != user.id and not agent.is_shareable:
            raise HTTPException(status_code=403, detail="User not allowed to access this agent")
    # Query for files (do not fetch all fields in files tables!)
    files_data = (
        await db.execute(
            select(
                File.id,
                File.file_name,
                File.progress,
                func.octet_length(File.file_bytes).label("file_size"),
                File.file_type,
                func.count(File.id).over().label("files_count"),
                func.sum(File.progress).over().label("files_progress_sum")
            ).where(File.agent_id == agent_id)
        )
    ).all()

    insight = (
        (await db.execute(select(Insight).filter_by(agent_id=agent_id).order_by(Insight.created_at.desc()).limit(1)))
        .scalars()
        .first()
    )

    files = [(row.id, row.file_name, row.progress, row.file_size, row.file_type) for row in files_data]
    files_count = files_data[0].files_count if files_data else 0
    files_progress_sum = files_data[0].files_progress_sum if files_data else 0

    total_progress = files_count * 100.0 if files_count else 1.0
    progress = (files_progress_sum / total_progress) * 100.0 if files_progress_sum else 0.0

    status = Status.CRAFTING if progress > 99.998 else Status.PARSING

    response = {
        "agent_id": agent.id,
        "name": agent.name,
        "type": agent.type,
        "status": status,
        "progress": progress,
        "title": agent.title,
        "quick_actions": agent.faq,
        "loading_messages": agent.loading_messages,
        "clerk_user_id": user.clerk_user_id,
        "is_shareable": agent.is_shareable,
        "system_prompt": agent.system_prompt,
        "language": agent.language,
        "logo_url": agent.logo_url,
        "latest_insight": insight.as_dict() if insight else None,
        "sources": [
            {
                "id": file_id,
                "name": file_name,
                "progress": file_progress,
                "size": format_size(file_size),  # Convert file size to human-readable format
                "type": file_type
            }
            for file_id, file_name, file_progress, file_size, file_type in files
        ],
    }

    if agent.name is not None and len(agent.name) > 0:
        response['status'] = Status.DONE

    if agent.type == AgentType.NURLAN:
        response['status'] = Status.DONE
    
    if agent.type in [AgentType.OLEG, AgentType.ELVIRA]:
        response['status'] = agent.status
        
    if agent.type == AgentType.TREBEK:
        quiz = (await db.execute(select(Quiz).where(Quiz.agent_id == agent.id))).scalars().first()
        response['quiz_id'] = quiz.id
        response['status'] = Status.DONE

    if agent.type == AgentType.ARTHUR:
        response['schema'] = agent.criteria
        
    if agent.type == AgentType.RECRUITER:
        response['status'] = Status.DONE

    return response

@router.get("/api/agent/{agent_id}/insights")
async def get_agent_insights(
    agent_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(clerk_authentication_with_user),
):
    agent = (
        (await db.execute(select(Agent).filter_by(id=agent_id)))
        .scalars()
        .first()
    )
    
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")

    if user.email != 'support@nfactorial.dev':
        if agent.user_id != user.id and not agent.is_shareable:
            raise HTTPException(status_code=403, detail="User not allowed to access this agent")

    insights = (
        (await db.execute(select(Insight).filter_by(agent_id=agent_id)))
        .scalars()
        .all()
    )
    insights = sorted(insights, key=lambda x: x.created_at, reverse=True)

    result = [insight.as_dict() for insight in insights]
    
    return result

@dataclass(frozen=True)
class UpdateAgentRequest:
    name: str

@protected_route()
@router.patch("/api/agent/{agent_id}")
async def update_agent_by_id(
    agent_id: str,
    request: UpdateAgentRequest,
    db: AsyncSession = Depends(get_db),
):
    query = select(Agent).where(Agent.id == agent_id)
    result = await db.execute(query)
    agent = result.scalar_one_or_none()

    if agent is None:
        raise HTTPException(status_code=404, detail="Agent not found")

    agent.name = request.name

    await db.commit()

    return Response(status_code=204)

@protected_route()
@router.delete("/api/agent/{agent_id}")
async def delete_agent_by_id(
    agent_id: str,
    db: AsyncSession = Depends(get_db),
):
    query = select(Agent).where(Agent.id == agent_id)
    result = await db.execute(query)
    agent = result.scalar_one_or_none()

    if agent is None:
        raise HTTPException(status_code=404, detail="Agent not found")

    # Soft delete the agent
    await db.execute(
        update(Agent).where(Agent.id == agent_id).values(is_active=False)
    )
    # Hard delete the agent
    # db.delete(agent)
    await db.commit()

    return Response(status_code=204)

# a router endpoint to get all the workspaces of agent by agent_id
@protected_route()
@router.get("/api/agent/{agent_id}/workspaces")
async def get_agent_workspaces_by_id(
    agent_id: str,
    db: AsyncSession = Depends(get_db),
):
    # Fetch workspaces and eagerly load their messages
    result = await db.execute(
        select(Workspace)
        .where(Workspace.agent_id == agent_id)
        .options(selectinload(Workspace.messages))
    )
    workspaces = result.scalars().all()

    # Prepare the response, including the first message if available
    return [
        {
            "workspace_id": workspace.id,
            "name": workspace.name,
            "first_message": {
                "content": workspace.messages[0].content,
            } if workspace.messages else None,
        }
        for workspace in workspaces
    ]
    

@dataclass(frozen=True)
class CreateAgentRequest:
    # type: str = field(default=AgentType.ARTHUR)
    type: str = field(default=AgentType.FURY)
    language: str = field(default="en")
    
@router.post("/api/agent/")
async def create_agent(
    request: CreateAgentRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(clerk_authentication_with_user),
    usage_service: UsageService = Depends(get_usage_service),
):  
    if request.type in [AgentType.RECRUITER, AgentType.FURY, AgentType.NURLAN, AgentType.OLEG, AgentType.ELVIRA]:
        if request.type == AgentType.FURY:
            await usage_service.usage_validate(user.id, 'q/a')
        elif request.type == AgentType.NURLAN:
            await usage_service.usage_validate(user.id, 'hr')
        else:
            await usage_service.usage_validate(user.id, request.type)
    agent_id, status = await create_user_agent(db, user.id, request.type, request.language)
    
    posthog.capture(f'user_id_{user.id}', 'Agent Creation Started', {
        'agent_id': agent_id,
        'status': status
    })

    return {
        "agent_id": agent_id,
        "status": status,
    }


@router.post("/api/agent/{agent_id}/one/file")
async def upload_agent_files(
    agent_id: str,
    links: List[str] = Form([]),
    files: List[UploadFile] = [],
    db: AsyncSession = Depends(get_db),
    user: User = Depends(clerk_authentication_with_user)
):
    logger.log(logging.INFO, f"Uploading one file for agent {agent_id}")

    query = select(Agent).where(Agent.id == agent_id)
    result = await db.execute(query)
    agent = result.scalar_one_or_none()
    if agent is None:
        raise HTTPException(status_code=404, detail="Agent not found")

    if agent.user_id != user.id and user.email != 'support@nfactorial.dev':
        raise HTTPException(status_code=403, detail="User not allowed to upload files to this agent")

    if not files and not links:
        raise HTTPException(status_code=400, detail="No files or links uploaded")
    
    if len(files) + len(links) != 1:
        raise HTTPException(status_code=400, detail="Can process one file only")
    
    if len(files) == 1:
        await upload_file(db=db, agent_id=agent_id, file=files[0])
    elif len(links) == 1:
        await upload_url(db=db, agent_id=agent_id, link=links[0])

    posthog.capture(f'user_id_{user.id}', 'One File Uploaded for Agent', {
        'agent_id': agent_id,
        'file_count': len(files),
        'link_count': len(links)
    })

    return {
        "agent_id": agent_id,
        "status": agent.status,
    }


@router.post("/api/agent/{agent_id}/files")
async def upload_agent_files(
    agent_id: str,
    links: List[str] = Form([]),
    files: List[UploadFile] = [],
    db: AsyncSession = Depends(get_db),
    user: User = Depends(clerk_authentication_with_user),
):
    logger.log(logging.INFO, f"Uploading files for agent {agent_id}")
    # please someone review status codes
    query = select(Agent).where(Agent.id == agent_id)
    result = await db.execute(query)
    agent = result.scalar_one_or_none()
    if agent is None:
        raise HTTPException(status_code=404, detail="Agent not found")

    if agent.user_id != user.id and user.email != 'support@nfactorial.dev':
        raise HTTPException(status_code=403, detail="User not allowed to upload files to this agent")

    if not files and not links:
        raise HTTPException(status_code=400, detail="No files or links uploaded")

    await upload_files_and_urls(db=db, agent_id=agent_id, files=files, links=links)

    posthog.capture(f'user_id_{user.id}', 'Files Uploaded for Agent', {
        'agent_id': agent_id,
        'file_count': len(files),
        'link_count': len(links)
    })

    return {
        "agent_id": agent_id,
        "status": agent.status,
    }

async def create_user_agent(db: AsyncSession, user_id: str, agent_type: str, language: str):
    from tasks.agent_tasks import create_agent_task
    task = create_agent_task.delay(user_id, agent_type, language)
    agent_id = task.wait(timeout=None, interval=0.5)
    
    agent = (await db.execute(select(Agent).filter_by(id=agent_id))).scalars().first()

    posthog.capture(f'user_id_{user_id}', 'User Agent Created', {
        'agent_id': agent.id,
        'status': agent.status
    })

    return agent.id, agent.status


async def upload_files_and_urls(db: AsyncSession, agent_id: str, files: List[UploadFile], links: List[str]):
    agent = (await db.execute(select(Agent).filter_by(id=agent_id))).scalars().first()
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")

    row_ids = []

    # Upload files
    for file in files:
        file_data = await file.read()
        row = File(
            agent_id=agent.id,
            file_type=FileType.FILE,
            file_name=file.filename,
            file_bytes=file_data,
        )
        db.add(row)
        await db.commit()
        row_ids.append(row.id)

    # Upload webfiles
    for link in links:
        row = File(
            agent_id=agent.id,
            file_type=FileType.WEBFILE,
            file_name=link,
            webfile_url=link,
        )
        db.add(row)
        await db.commit()
        row_ids.append(row.id)
    
    agent.total_files_count = agent.total_files_count + len(files) + len(links)
    await db.commit()

    # Validate file only for agent types ELVIRA and OLEG
    if agent.type in [AgentType.ELVIRA, AgentType.OLEG]:
        for row_id in row_ids:
            task = validate_file_task.delay(agent.id, agent.type, row_id)
            validation_error = task.wait(timeout=None, interval=0.5)
            if validation_error:
                raise HTTPException(status_code=422, detail=validation_error)

    # Process files in parallel
    for row_id in row_ids:
        process_file_task.delay(agent.id, agent.type, row_id)

    posthog.capture(f'agent_id_{agent_id}', 'Files and Links Uploaded', {
        'file_count': len(files),
        'link_count': len(links)
    })


async def upload_file(db: AsyncSession, agent_id: str, file: UploadFile):
    agent = (await db.execute(select(Agent).filter_by(id=agent_id))).scalars().first()
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")

    file_data = await file.read()
    row = File(
        agent_id=agent.id,
        file_type=FileType.FILE,
        file_name=file.filename,
        file_bytes=file_data,
    )
    db.add(row)
    await db.commit()
    split_file_task.delay(agent.id, agent.type, row.id)

    posthog.capture(f'agent_id_{agent_id}', 'One File Uploaded')


async def upload_url(db: AsyncSession, agent_id: str, link: str):
    agent = (await db.execute(select(Agent).filter_by(id=agent_id))).scalars().first()
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")

    row = File(
        agent_id=agent.id,
        file_type=FileType.WEBFILE,
        file_name=link,
        webfile_url=link,
    )
    db.add(row)
    await db.commit()
    split_file_task.delay(agent.id, agent.type, row.id)

    posthog.capture(f'agent_id_{agent_id}', 'One Link Uploaded')


@dataclass(frozen=True)
class SubmitSchemaRequest:
    workspace_id: str
    schema: list[dict]

@router.post("/api/submit_schema")
async def submit_scema(
    request: SubmitSchemaRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(clerk_authentication_with_user),
):
    workspace = (await db.execute(select(Workspace).filter_by(id=request.workspace_id))).scalars().one()
    agent = (await db.execute(select(Agent).filter_by(id=workspace.agent_id))).scalars().one()
    
    if agent.user_id != user.id and user.email != 'support@nfactorial.dev':
        raise HTTPException(status_code=403, detail="User not allowed to submit schema for this agent")
    
    workspace = (await db.execute(select(Workspace).filter_by(id=request.workspace_id))).scalars().first()
    agent = (await db.execute(select(Agent).filter_by(id=workspace.agent_id))).scalars().first()
    agent.criteria = request.schema
    await db.commit()
    
    from tasks.agent_tasks import table_fill_task
    table_fill_task.delay(request.workspace_id)
    
    return {
        "status": "ok"
    }


@dataclass(frozen=True)
class DownloadAgentFilesAsJsonRequest:
    agent_id: str
    cloud_function_key: str


@router.post("/api/download_agent_files_as_json")
async def download_agent_files_as_json(
    request: DownloadAgentFilesAsJsonRequest,
    db: AsyncSession = Depends(get_db),
):
    if request.cloud_function_key != config.CLOUD_FUNCTION_KEY:
        raise HTTPException(status_code=403, detail="Not allowed")
    files = (await db.execute(select(File.jsonb).filter_by(agent_id=request.agent_id))).scalars().all()
    combined_json = []
    for file in files:
        combined_json.append(file)
    return combined_json

@router.get("/api/quiz/{quiz_id}/question", response_model=dict)
async def get_random_unanswered_question(
    quiz_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(clerk_authentication_with_user),
):
    """
    Retrieve a random unanswered question and its answer choices for a specific quiz.

    Args:
        quiz_id (str): The ID of the quiz.

    Returns:
        dict: A dictionary containing a random unanswered question and its corresponding answer options.
    """

    # Fetch the quiz
    quiz = (
        await db.execute(
            select(Quiz)
            .filter_by(id=quiz_id)
        )
    ).scalars().first()

    if not quiz:
        raise HTTPException(status_code=404, detail="Quiz not found")

    # Fetch a random unanswered question for the user
    question_query = (
        select(Question)
        .filter(
            Question.quiz_id == quiz_id,
            ~Question.id.in_(
                select(AnswerAttempt.question_id).filter(
                    AnswerAttempt.user_id == user.id
                )
            )
        )
        .options(selectinload(Question.options))
        .order_by(func.random())
        .limit(1)
    )

    question = (await db.execute(question_query)).scalars().first()

    if not question:
        raise HTTPException(
            status_code=404, detail="No unanswered questions available for this quiz."
        )
        
    # Shuffle the options
    options = question.options[:]
    random.shuffle(options)

    # Get the correct option ID
    correct_option = next((opt for opt in options if opt.is_correct), None)
    correct_option_id = correct_option.id if correct_option else None

    # Build the response
    response = {
        "quiz_id": quiz.id,
        "question": {
            "question_id": question.id,
            "question": question.question,
            "correct_option_id": correct_option_id,
            "options": [
                {
                    "option_id": option.id,
                    "option": option.option,
                    "is_correct": option.is_correct,
                }
                for option in options
            ],
        },
    }

    return response

class AnswerSubmissionRequest(BaseModel):
    question_id: str
    selected_option_id: str
    fullname: Optional[str] = None  # User's full name
    image_url: Optional[str] = None  # User's image URL

@router.post("/api/quiz/{quiz_id}/submit")
async def submit_quiz_answer(
    quiz_id: str,
    request: AnswerSubmissionRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(clerk_authentication_with_user),
):
    """
    Submit an answer for a quiz question and get feedback.

    Args:
        quiz_id (str): The ID of the quiz.
        request (AnswerSubmissionRequest): Contains the question ID and the selected option ID.

    Returns:
        dict: Feedback on whether the answer is correct.
    """

    # Update user's fullname and image_url if not already set
    if not user.fullname and request.fullname:
        user.fullname = request.fullname
    if not user.image_url and request.image_url:
        user.image_url = request.image_url
    await db.commit()

    # Validate the question
    question = (
        await db.execute(
            select(Question)
            .filter_by(id=request.question_id, quiz_id=quiz_id)
            .options(selectinload(Question.options))  # Correctly load related options
        )
    ).scalars().first()

    if not question:
        raise HTTPException(status_code=404, detail="Question not found")

    # Validate the selected option
    option = next((opt for opt in question.options if opt.id == request.selected_option_id), None)
    if not option:
        raise HTTPException(status_code=404, detail="Selected option not found")

    # Check if the user has already submitted an answer for this question
    existing_attempt = (
        await db.execute(
            select(AnswerAttempt)
            .filter_by(user_id=user.id, question_id=question.id)
        )
    ).scalars().first()

    if existing_attempt:
        raise HTTPException(status_code=400, detail="Answer already submitted for this question")

    # Store the answer attempt
    answer_attempt = AnswerAttempt(
        user_id=user.id,
        question_id=question.id,
        option_id=option.id,
        is_correct = option.is_correct,
        attempt_count=1,  # Increment attempt count if needed
    )
    db.add(answer_attempt)
    await db.commit()

    # Dynamically calculate correctness
    is_correct = option.is_correct

    # Provide feedback
    return {
        "quiz_id": quiz_id,
        "question_id": question.id,
        "selected_option_id": option.id,
        "is_correct": is_correct,
        "message": "Correct!" if is_correct else "Incorrect. Try again."
    }

@router.get("/api/quiz/{quiz_id}/leaderboard", response_model=list[dict])
async def get_top_answerers_by_quiz(
    quiz_id: str,
    db: AsyncSession = Depends(get_db),
):
    """
    Retrieve the leaderboard with top answerers for a specific quiz.

    Args:
        quiz_id (str): The ID of the quiz.

    Returns:
        list[dict]: A list of top answerers with their fullname, image_url, email, answer count, and quiz name.
    """
    query = (
        select(
            User.email.label("email"),
            User.fullname.label("fullname"),
            User.image_url.label("image_url"),
            func.count(AnswerAttempt.id).label("correct_count"),
            Quiz.name.label("quiz_name")
        )
        .join(AnswerAttempt, User.id == AnswerAttempt.user_id)
        .join(Question, AnswerAttempt.question_id == Question.id)
        .join(Quiz, Question.quiz_id == Quiz.id)
        .filter(Quiz.id == quiz_id, AnswerAttempt.is_correct.is_(True))
        .group_by(User.id, Quiz.name)
        .order_by(desc(func.count(AnswerAttempt.id)))
    )

    result = await db.execute(query)
    leaderboard = result.mappings().all()

    if not leaderboard:
        raise HTTPException(status_code=404, detail="No leaderboard data available for this quiz")

    return [
        {
            "fullname": row["fullname"],
            "image_url": row["image_url"],
            "email": row["email"],
            "correct_count": row["correct_count"],
            "quiz_name": row["quiz_name"],
        }
        for row in leaderboard
    ]


class UpdateAgentInfoRequest(BaseModel):
    extra_information: Optional[str] = None
    system_prompt: Optional[str] = None


@router.post("/api/agent/{agent_id}/edit_extra_info")
async def edit_extra_info(
        agent_id: str,
        request: UpdateAgentInfoRequest,
        db: AsyncSession = Depends(get_db),
        user: User = Depends(clerk_authentication_with_user),
):
    agent = (await db.execute(select(Agent).filter_by(id=agent_id))).scalars().first()
    if agent is None:
        raise HTTPException(status_code=404, detail="Agent not found")

    if request.extra_information:
        agent.extra_information = request.extra_information

    if request.system_prompt:
        agent.system_prompt = request.system_prompt

    await db.commit()
    return {"status": "ok", "message": "Agent information updated successfully"}
