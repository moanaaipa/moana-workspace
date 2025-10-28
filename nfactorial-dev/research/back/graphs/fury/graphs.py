from sqlalchemy import select, update
from graphs.base import Graph, State, WorkspaceGraph
from models.workspace import Workspace
from .workspace import SetupNode, CleanupNode
from .chat import ChatNode
from graphs.common.suggestions import SuggestionsNode
import json
from celery import chord, chain, group, signature
from core.posthog_log import posthog_log as posthog
# from tasks.agent_tasks import rag_task
from models import File, Webfile, Usage

class ChatMessageGraph(WorkspaceGraph):

    graph_version = "chat_message"

    def run(self, message: str, is_deep_search: bool):
        self.run_node(ChatNode, message=message, is_deep_search=is_deep_search)
        self.workspace.global_status = {"color": "green", "desc": "Ready"}
        self.notifier.notify(
            self.workspace.id,
            json.dumps(
                {
                    "action": "update",
                    "item": "workspace",
                    "object": self.workspace.as_global_status(),
                }
            ),
        )
        self.run_node(SuggestionsNode)
        self.db.commit()


class SetupGraph(Graph):

    graph_version = "setup_graph"

    def run(self, agent_id, workspace_id, user_id):
        self.run_node(SetupNode, agent_id, workspace_id, user_id)

