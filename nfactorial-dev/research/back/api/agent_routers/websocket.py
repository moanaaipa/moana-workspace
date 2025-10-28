import json

from fastapi import APIRouter, Depends, WebSocket
from fastapi.websockets import WebSocketDisconnect
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from api.notifier import AsyncNotifier, get_async_notifier
from database.session import get_db
from models import Message, Workspace, File
from models.file import FileType, format_size
from models.agent import Agent, AgentType
from models.candidate import Candidate

router = APIRouter()


@router.websocket("/ws/{workspace_id}")
async def connect_via_websocket(
    websocket: WebSocket,
    workspace_id: str,
    db: AsyncSession = Depends(get_db),
    notifier: AsyncNotifier = Depends(get_async_notifier),
):
    await websocket.accept()

    messages = (
        (
            await db.execute(
                select(Message)
                .filter_by(workspace_id=workspace_id)
                .order_by(Message.id)
            )
        )
        .scalars()
        .all()
    )
    workspace = (
        (await db.execute(select(Workspace).filter_by(id=workspace_id)))
        .scalars()
        .first()
    )
    agent = (await db.execute(select(Agent).filter_by(id=workspace.agent_id))).scalars().first()
    
    table = None
    if agent.type == AgentType.ARTHUR:
        files = (await db.execute(
            select(File.id, File.file_type, File.jsonb)
            .filter_by(agent_id=workspace.agent_id)
            .order_by(File.created_at)
        )).all()

        table = [
            {
                **file.jsonb, 
                "source_id": file.id,
                "source_type": file.file_type  
            }
            for file in files
        ]
        
    if not workspace:
        await websocket.close()
        await db.close()
        return

    messages_formatted = [u.as_dict() for u in messages]

    files = (
        (await db.execute(select(File.id, File.file_name, File.progress, func.octet_length(File.file_bytes), File.file_type).filter_by(agent_id=workspace.agent_id)))
        .all()
    )
    await db.close()
    files_formatted = [
        {
            "id": file_id,
            "name": file_name.replace("http://", "").replace("https://", "") if file_type == FileType.WEBFILE else file_name,
            "progress": file_progress,
            "size": format_size(file_size),
            "type": file_type,
        }
        for file_id, file_name, file_progress, file_size, file_type in files
    ]
    # Send initial response
    initial_response = {
        "action": "initial",
        "object": {
            "message": messages_formatted,
            "workspace": workspace.as_global_status(),
            "files": files_formatted,
        },
    }
    if agent.type == AgentType.ARTHUR:
        initial_response["object"]["table"] = table
        initial_response["object"]["table_settings"] = workspace.get_table_settings(table, agent.criteria)
    
    if agent.type == AgentType.RECRUITER:
        candidates = (await db.execute(select(Candidate).filter_by(agent_id=workspace.agent_id))).scalars().all()        
        candidates_formatted = [candidate.as_dict() for candidate in candidates]
        initial_response["object"]["candidates"] = candidates_formatted
        excel_ready = True
        for candidate in candidates:
            if candidate.status != 'evaluated':
                excel_ready = False
                break
        if excel_ready:
            initial_response["object"]["excel_ready"] = excel_ready

    await websocket.send_text(json.dumps(initial_response))

    try:
        async for data in notifier.subscribe(workspace_id):
            item = json.loads(data)
            await websocket.send_text(
                json.dumps(
                    {
                        "action": item["action"],
                        "item": item["item"],
                        "object": item["object"],
                    }
                )
            )
    except WebSocketDisconnect:
        print(f"User disconnected from workspace {workspace_id}")
    except Exception as e:
        print(f"Error in WebSocket connection: {e}")
    finally:
        if websocket.application_state != "CLOSED":
            await websocket.close()
