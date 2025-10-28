import uuid
from datetime import datetime

from sqlalchemy import select

from models import Workspace, Message

from datetime import datetime
from sqlalchemy import select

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



class CleanupNode(Node):
    
    node_name = "cleanup_node"

    def run(self):
        messages = self.db.execute(select(Message).where(Message.workspace_id == self.workspace.id)).scalars().all()
        for message in messages:
            self.db.delete(message)

        self.db.delete(self.workspace)
        self.db.commit()
