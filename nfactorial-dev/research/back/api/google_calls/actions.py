import io
import json
import logging
import urllib
from typing import List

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
from core.config import config
from database.session import get_db
from models import Agent

load_dotenv()

router = APIRouter()
logger = logging.getLogger(__name__)
REDIRECT_URI = config.FRONTEND_URL +'/oauth-calls-callback'
SCOPES = ["https://www.googleapis.com/auth/drive.readonly"]


@router.get('/api/google_calls/auth')
async def initiate_google_auth(state: str = Query(None)):
    try:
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
            state=state  # Pass the encoded state directly
        )

        return {"auth_url": auth_url}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate authorization URL: {str(e)}")


class OAuthCallbackRequest(BaseModel):
    code: str
    state: str


@router.post('/api/google_calls/callback')
async def handle_google_callback(request: OAuthCallbackRequest):
    try:
        # Decode the state parameter
        decoded_state = urllib.parse.unquote(request.state)
        state_data = json.loads(decoded_state)
        redirect = state_data.get('redirect', '/')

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

        return {
            "access_token": credentials.token,
            "refresh_token": credentials.refresh_token,
            "expires_in": credentials.expiry.isoformat(),
            "redirect": redirect  # Include the redirect path in the response
        }
    except Exception as e:
        print(str(e))
        raise HTTPException(status_code=400, detail="Token exchange failed")

# Define input model
class FileRequest(BaseModel):
    id: str
    name: str
    file_type: str
    isFolder: bool

class FileRequestList(BaseModel):
    files: List[FileRequest]
    accessToken: str
    agentId: dict

@router.post('/api/google_drive/upload')
async def drive_files_upload(
    request: FileRequestList,
    db: AsyncSession = Depends(get_db),
):
    # Validate agent
    request.agentId = request.agentId['agentId']
    agent = (
        await db.execute(select(Agent).filter_by(id=request.agentId))
    ).scalars().first()

    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")

    access_token = request.accessToken

    # Initialize Google Drive API client
    try:
        creds = Credentials(token=access_token)
        drive_service = build("drive", "v3", credentials=creds)
    except Exception as e:
        print(f"Error initializing Google Drive API: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to initialize Google Drive API")

    # Fetch files from Google Drive and transform into UploadFile objects
    upload_files = []

    for file in request.files:
        file_id = file.id
        try:
            # Fetch file metadata (to get the file name)
            metadata = drive_service.files().get(fileId=file_id, fields="name").execute()
            file_name = metadata.get("name", f"unknown_{file_id}")

            # Fetch file content
            file_request = drive_service.files().get_media(fileId=file_id)
            file_content = io.BytesIO()
            downloader = MediaIoBaseDownload(file_content, file_request)

            done = False
            while not done:
                status, done = downloader.next_chunk()
                logger.info(f"Downloading {file_name}: {int(status.progress() * 100)}%")

            # Reset the stream position for UploadFile
            file_content.seek(0)

            # Create UploadFile object
            upload_file = UploadFile(
                filename=file_name,
                file=file_content,
            )
            upload_files.append(upload_file)

        except Exception as e:
            print(f"Error fetching file {file_id}: {str(e)}")
            raise HTTPException(status_code=500, detail=f"Failed to fetch file {file_id}")

    # Log and process the uploaded files (Example: associate with agent)
    print(f"Uploading {len(upload_files)} files for agent {request.agentId}")
    await upload_files_and_urls(db=db, agent_id=request.agentId, files=upload_files, links=[])

    return {
        "message": "Files fetched and transformed successfully",
        "agent_id": request.agentId,
        "file_count": len(upload_files),
    }