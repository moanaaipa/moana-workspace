from datetime import datetime

from models import Workspace

from datetime import datetime

from graphs.base import Node

class SetupNode(Node):
    
    node_name = "setup_node"

    def run(self, agent_id, workspace_id, user_id):

        # workspace_id = str(uuid.uuid4())
        
        workspace = Workspace(
            id=workspace_id,
            created_at=datetime.now(),
            name=workspace_id,
            owner_id=user_id,
            agent_id=agent_id,
            global_status={
                "color": "green", 
                "desc": "Ask me anything"
            },
            chat_agent={
                "history": [],                
            },
        )

        self.db.add(workspace)

        self.db.commit()
