import io
import json
import logging
import urllib
from typing import List
from google.auth.transport.requests import Request
from dotenv import load_dotenv
from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from api.agent_routers.actions import upload_files_and_urls
from api.calls.dependencies import clerk_authentication
from core.config import config
from database.session import get_db
from models import Agent, User, Integration
from tasks.agent_tasks import download_google_drive_files

load_dotenv()

router = APIRouter()
logger = logging.getLogger(__name__)
REDIRECT_URI = config.FRONTEND_URL +'/oauth-callback'
SCOPES = ["https://www.googleapis.com/auth/drive.readonly"]


@router.get('/api/google/auth')
async def initiate_google_auth(
        db: AsyncSession = Depends(get_db),
        clerk_user_id: str = Depends(clerk_authentication),
        state: str = Query(None)
):
    try:
        user = (await db.execute(select(User).filter_by(clerk_user_id=clerk_user_id))).scalars().first()
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        flow = Flow.from_client_config(
            {
                "web": {
                    "client_id": config.CLIENT_ID_DRIVE,
                    "client_secret": config.CLIENT_SECRET_DRIVE,
                    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                    "token_uri": "https://oauth2.googleapis.com/token",
                }
            },
            redirect_uri=REDIRECT_URI,
            scopes=SCOPES,
        )

        auth_url, _ = flow.authorization_url(
            prompt="consent",
            state=state
        )

        return {"auth_url": auth_url}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate authorization URL: {str(e)}")


class OAuthCallbackRequest(BaseModel):
    code: str
    state: str


@router.post('/api/google/callback')
async def handle_google_callback(
        request: OAuthCallbackRequest,
        db: AsyncSession = Depends(get_db),
    ):
    try:

        decoded_state = json.loads(request.state)
        redirect = decoded_state.get('redirect', '/')
        agent_id = redirect.split('/')[-1]

        flow = Flow.from_client_config(
            {
                "web": {
                    "client_id": config.CLIENT_ID_DRIVE,
                    "client_secret": config.CLIENT_SECRET_DRIVE,
                    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                    "token_uri": "https://oauth2.googleapis.com/token",
                }
            },
            redirect_uri=REDIRECT_URI,
            scopes=SCOPES,
        )
        flow.fetch_token(code=request.code)
        credentials = flow.credentials

        newIntegration = Integration(
            creds=json.loads(credentials.to_json()),
            agent_id=agent_id,
            name="google_drive",
            status="ready"
        )
        db.add(newIntegration)
        await db.commit()

        return {
            "message": "okay",
            "redirect": redirect
        }
    except Exception as e:
        print(str(e))
        raise HTTPException(status_code=400, detail="Token exchange failed")



class FileRequest(BaseModel):
    id: str
    name: str
    file_type: str
    isFolder: bool

class FileRequestList(BaseModel):
    files: List[FileRequest]
    agentId: str


@router.get('/api/google/token')
async def get_google_access_token(

    agent_id: str = Query(..., description="ID агента"),
    clerk_user_id: str = Depends(clerk_authentication),
    db: AsyncSession = Depends(get_db),
):
    user = (await db.execute(select(User).filter_by(clerk_user_id=clerk_user_id))).scalars().first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user_integration = await db.execute(
        select(Integration).filter_by(name="google_drive", agent_id=agent_id)
    )
    integration = user_integration.scalars().first()

    if not integration:
        raise HTTPException(status_code=404, detail="Google Drive integration not found")

    creds = integration.creds
    refresh_token = creds.get("refresh_token")

    if not refresh_token:
        raise HTTPException(status_code=400, detail="No refresh token available")

    try:
        credentials = Credentials.from_authorized_user_info(creds)
        if credentials and credentials.expired and credentials.refresh_token:
            credentials.refresh(Request())

        creds["token"] = credentials.token
        integration.creds = json.loads(credentials.to_json())
        await db.commit()

        return {"access_token": credentials.token}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to refresh access token: {str(e)}")


#
@router.post('/api/google_drive/upload')
async def drive_files_upload(
        request: FileRequestList,
        db: AsyncSession = Depends(get_db),
        clerk_user_id: str = Depends(clerk_authentication),
):
    try:
        user = (await db.execute(select(User).filter_by(clerk_user_id=clerk_user_id))).scalars().first()
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        # Validate agent
        agent_id = request.agentId
        agent = (
            await db.execute(select(Agent).filter_by(id=agent_id))
        ).scalars().first()

        if not agent:
            raise HTTPException(status_code=404, detail="Agent not found")

        integration = (
            await db.execute(select(Integration).filter_by(name="google_drive", agent_id=agent_id))
        ).scalars().first()

        if not integration:
            raise HTTPException(status_code=404, detail="Google Drive integration not found")

        creds = integration.creds
        access_token = creds.get("token")
        if not access_token:
            raise HTTPException(status_code=400, detail="Access token is missing for Google Drive integration")

        # Initialize Google Drive API client
        gdrive_creds = Credentials.from_authorized_user_info(creds)

        # Check if token is expired; refresh if necessary
        if gdrive_creds and gdrive_creds.expired and gdrive_creds.refresh_token:
            try:
                gdrive_creds.refresh(Request())
                creds["token"] = gdrive_creds.token
                integration.creds = json.loads(gdrive_creds.to_json())
                await db.commit()
            except Exception as e:
                logger.error("Failed to refresh Google Drive access token", exc_info=True)
                raise HTTPException(status_code=500, detail="Failed to refresh access token")

        drive_service = build("drive", "v3", credentials=gdrive_creds)

        upload_files = []

        for file in request.files:
            upload_files.append(file.id)

        # TODO SOME TASK TO HANDLE FILE BY GOOGLE FILE ID


        # Process the uploaded files
        # await upload_files_and_urls(db=db, agent_id=agent_id, files=upload_files, links=[])

        return {
            "message": "Files fetched and transformed successfully",
            "agent_id": agent_id,
            "file_count": len(upload_files),
        }
    except Exception as e:
        logger.error("Error handling Google Drive upload", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))
