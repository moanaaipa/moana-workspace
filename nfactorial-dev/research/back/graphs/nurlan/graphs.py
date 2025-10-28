from graphs.base import Graph, WorkspaceGraph
from .chat import ChatNode
from .workspace import SetupNode


class MessageGraph(WorkspaceGraph):

    graph_version = "Nurlan recieves a message"

    def run(self, message: str):
        self.run_node(
            ChatNode, 
            message=message,
        )

class SetupGraph(Graph):

    graph_version = "Nurlan wakes up"

    def run(self, agent_id, workspace_id, user_id):
        self.run_node(SetupNode, agent_id, workspace_id, user_id)

