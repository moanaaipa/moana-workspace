from models.workspace import Workspace
from tasks.celery_app import app

from graphs import graph_manager


@app.task
def chat_message(workspace_id: str, message: str, is_deep_search: bool):
    graph_manager.chat_message(workspace_id, message, is_deep_search)


@app.task
def chat_message_arthur(workspace_id: str, message: str):
    graph_manager.chat_message_arthur(workspace_id, message)


@app.task
def chat_message_nurlan(workspace_id: str, message: str):
    graph_manager.chat_message_nurlan(workspace_id, message)


@app.task
def chat_message_oleg(workspace_id: str, message: str):
    graph_manager.chat_message_oleg(workspace_id, message)

@app.task
def chat_message_elvira(workspace_id: str, message: str):
    graph_manager.chat_message_elvira(workspace_id, message)


@app.task
def create_workspace(agent_id, workspace_id, user_id):
    workspace = graph_manager.create_workspace(agent_id, workspace_id, user_id)
    return workspace