from datetime import timedelta

from models import Integration, File
from tasks.celery_app import app


@app.task
def throw_error_task():
    """
    A task that deliberately throws an error for testing purposes.
    This can be useful for testing error handling, monitoring, and alerting systems.
    """
    # Deliberately raise an exception
    raise Exception("This is a deliberately thrown error from the throw_error_task")

@app.task
def daily_schema_task():
    from graphs.oleg.graphs import DailySchemaGraph
    from sqlalchemy import select
    from database.session import SessionLocal
    from models.agent import Agent, AgentType
    from models.insight import Insight
    from datetime import datetime

    # TODO REPLACE IT
    db = SessionLocal()
    try:
        agent = db.execute(select(Agent)).scalars().first()
        if agent:
            DailySchemaGraph.invoke(agent_id=agent.id)
    except Exception as e:
        print(e)
        print(f"Error generating daily schemas for integrations")
    finally:
        db.close()

@app.task
def daily_insight_task():
    from graphs.oleg.graphs import InsightGraph
    from sqlalchemy import select
    from database.session import SessionLocal
    from models.agent import Agent, AgentType
    from models.insight import Insight
    from datetime import datetime

    db = SessionLocal()
    today = datetime.now().date()
    query = select(Agent).where(
        Agent.type == AgentType.OLEG,
        Agent.is_active == True,
        Agent.id.notin_(
            select(Insight.agent_id).where(
                Insight.created_at >= today,
                Insight.created_at < today + timedelta(days=1)
            )
        )
    )
    agents = db.execute(query).scalars().all()
    db.commit()
    db.close()
        
    if not agents:
        return
    for agent in agents:
        try:
            InsightGraph.invoke(agent_id=agent.id)
        except Exception as e:
            print(f"Error generating insight for agent {agent.id}: {e}")
            continue

# TODO rename
@app.task
def create_agent_task(user_id, agent_type, language):
    from graphs.graph_manager import create_agent
    agent_id = create_agent(user_id, agent_type, language)
    return agent_id

@app.task
def split_file_task(agent_id, agent_type, file_id):
    from graphs.graph_manager import split_file
    split_file(agent_id, agent_type, file_id)

@app.task
def validate_file_task(agent_id, agent_type, file_id):
    from graphs.graph_manager import validate_file
    result = validate_file(agent_id, agent_type, file_id)
    return result

@app.task
def process_file_task(agent_id, agent_type, file_id):
    from graphs.graph_manager import process_file
    process_file(agent_id, agent_type, file_id)

@app.task
def mass_process_file_task(agent_id, agent_type):
    from graphs.graph_manager import mass_process_file

    mass_process_file(agent_id, agent_type)

@app.task
def jsonify_file_task(agent_id, file_id):
    from graphs.fury.file_process import JsonProcess

    JsonProcess.invoke(
        agent_id=agent_id,
        file_id=file_id,
    )


@app.task
def upload_youtube_video_task(url, user_id):
    from graphs.mctube.process import ProcessUrl
    
    return ProcessUrl.invoke(url, user_id)

@app.task
def process_youtube_video_task(youtuve_video_id):
    from graphs.mctube.process import PutOrderForNuggets

    return PutOrderForNuggets.invoke(youtuve_video_id)


@app.task
def upload_zarina_video_task(url, title, user_id):
    from graphs.zarina.process import ProcessUrl
    
    return ProcessUrl.invoke(url, title, user_id)

@app.task
def process_zarina_video_task(zarina_video_id):
    from graphs.zarina.process import ProcessVideo

    return ProcessVideo.invoke(zarina_video_id)

@app.task
def process_budget_task(budget_id, user_id):
    from graphs.budget.process import ProcessBudget
    
    return ProcessBudget.invoke(budget_id, user_id)

@app.task
def process_unified_call_task(call_id):
    """Unified task for processing both regular calls and media files."""
    from graphs.call.unified import UnifiedCallProcessor
    return UnifiedCallProcessor.invoke(call_id)

@app.task
def delete_budget_task():
    from database.session import SessionLocal
    from datetime import datetime, timedelta
    from models import Budget
    from sqlalchemy import select
    from sqlalchemy.orm import selectinload

    db = SessionLocal()
    long_ago = datetime.now() - timedelta(hours=24)
    budget_list = db.execute(select(Budget).options(selectinload(Budget.bank_statements)).where(Budget.created_at <= long_ago)).scalars().all()
    for budget in budget_list:
        for statement in budget.bank_statements:
            db.delete(statement)
        db.delete(budget)
    db.commit()
    db.close()

@app.task
def generate_report(file_id,file_bytes):
    from graphs.morgan.process import ProcessDeckFileBytes

    ProcessDeckFileBytes.invoke(file_bytes=file_bytes, file_id=file_id)

@app.task
def generate_audit(file_bytes_list,question_bytes,final_file_id):
    from graphs.audit.process import RequestAuditGraph


    RequestAuditGraph.invoke(file_bytes_list, question_bytes, final_file_id)

@app.task
def structure_agent_task(files,schema,user_id):
    from graphs.categorizer.process import CategorizerGraph

    print("Starting task for categorize")
    CategorizerGraph.invoke(files, schema, user_id)

@app.task
def table_parse_file_task(workspace_id, file_id, fields_to_remove, fields_to_add):
    from graphs.arthur.extract import FileDataExtractorGraph

    FileDataExtractorGraph.invoke(
        file_id,
        fields_to_remove,
        fields_to_add,
        workspace_id=workspace_id,
    )

@app.task
def table_fill_task(workspace_id):
    from graphs.arthur.extract import DataExtractorGraph

    DataExtractorGraph.invoke(
        workspace_id=workspace_id,
    )


@app.task
def swarm_query_task(previous_results, file_id, query, node_type):
    from graphs.fury.swarm import GptSwarmQueryNode
    from graphs.fury.swarm import LlamaSwarmQueryNode
    if node_type == 'gpt':
        current_result = GptSwarmQueryNode.invoke(file_id, query)
    else:
        current_result = LlamaSwarmQueryNode.invoke(file_id, query)
    previous_results.append(current_result)
    return previous_results

@app.task
def download_google_drive_files(agent_id):
    from datetime import datetime, timedelta, timezone
    from google.oauth2.credentials import Credentials as GoogleCredentials
    from google.auth.transport.requests import Request
    from googleapiclient.discovery import build
    from database.session import SessionLocal
    from sqlalchemy import select
    from models import Integration
    import json
    import io
    import googleapiclient.discovery

    db = SessionLocal()
    try:
        # Retrieve the integration for Google Drive
        integration = db.execute(
            select(Integration).where(
                Integration.agent_id == agent_id,
                Integration.name == 'google_drive'
            )
        ).scalars().first()


        creds = integration.creds

        expires_at = datetime.fromisoformat(creds.get("expiry").replace("Z", "+00:00"))
        current_time = datetime.now(timezone.utc)

        if current_time >= expires_at:
            google_creds = GoogleCredentials(
                token=None,
                refresh_token=creds.get("refresh_token"),
                client_id=creds.get("client_id"),
                client_secret=creds.get("client_secret"),
                token_uri="https://oauth2.googleapis.com/token"
            )
            google_creds.refresh(Request())
            integration.creds = json.loads(google_creds.to_json())
            db.commit()

        credentials = GoogleCredentials(
            token=creds["token"],
            refresh_token=creds.get("refresh_token"),
            client_id=creds.get("client_id"),
            client_secret=creds.get("client_secret"),
            token_uri="https://oauth2.googleapis.com/token",
            scopes=creds.get("scopes", [])
        )

        drive_service = googleapiclient.discovery.build(
            'drive', 'v3', credentials=credentials, cache_discovery=False
        )

        mime_types = [
            "application/vnd.google-apps.spreadsheet",
            "application/pdf",
            "application/vnd.google-apps.presentation"
        ]
        query = "({}) and 'me' in owners".format(" or ".join([f"mimeType='{mime}'" for mime in mime_types]))

        # Fetch files from Google Drive
        files = []
        page_token = None
        while True:
            response = drive_service.files().list(
                q=query,
                fields="nextPageToken, files(id, name, mimeType)",
                pageToken=page_token
            ).execute()
            files.extend(response.get("files", []))
            page_token = response.get("nextPageToken")
            if not page_token:
                break

        # Print the retrieved files
        # Inside your loop for processing Google Drive files

        for file in files:
            file_id = file["id"]
            file_name = file["name"]
            mime_type = file["mimeType"]

            file_stream = io.BytesIO()

            try:
                if mime_type in [
                    "application/vnd.google-apps.document",
                    "application/vnd.google-apps.spreadsheet",
                    "application/vnd.google-apps.presentation"
                ]:
                    # Define the export format based on the file type
                    export_mime_types = {
                        "application/vnd.google-apps.document": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                        # DOCX
                        "application/vnd.google-apps.spreadsheet": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        # XLSX
                        "application/vnd.google-apps.presentation": "application/vnd.openxmlformats-officedocument.presentationml.presentation"
                        # PPTX
                    }

                    export_mime_type = export_mime_types[mime_type]

                    # Export the file instead of downloading
                    request = drive_service.files().export_media(fileId=file_id, mimeType=export_mime_type)
                else:
                    # Direct binary download for non-Google files (e.g., PDFs, images, etc.)
                    request = drive_service.files().get_media(fileId=file_id)

                from googleapiclient.http import MediaIoBaseDownload
                downloader = MediaIoBaseDownload(file_stream, request)
                done = False
                while not done:
                    _, done = downloader.next_chunk()

                # Save to the database as before
                file_instance = File(
                    content=None,
                    content_summary=None,
                    agent_id=agent_id,
                    progress=0.0,
                    file_type=mime_type,
                    file_name=file_name,
                    file_bytes=file_stream.getvalue(),
                    webfile_url=None,
                    integration_id=integration.id,
                )
                db.add(file_instance)
                db.commit()

                print(f"Saved File: {file_name}, File ID: {file_id}, MimeType: {mime_type}")

            except Exception as e:
                print(f"Failed to download file {file_name} ({file_id}): {str(e)}")

        integration.agent.status = 'ready'
        db.commit()
    finally:
        db.close()
