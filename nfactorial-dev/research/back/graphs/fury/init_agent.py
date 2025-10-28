from io import BytesIO

import requests
from core.config import config
from graphs.base import Graph
from models import Agent, File, FileType
from models.agent import Status
from openai import OpenAI
from core.posthog_log import posthog_log as posthog
from graphs.common.agent_init import AssistantInitNode, VectorStoreInitNode

class AgentInitGraph(Graph):
    """
    Create a new fury agent and initialize it
    """

    node_name = "Initialize Agent"

    def run(self, user_id: str, language: str) -> str:

        agent = Agent(
            status=Status.DONE, 
            progress=0, 
            user_id=user_id,
            prompt="Be useful to the user",
            language=language
        )
        self.db.add(agent)

        self.db.commit()
    
        self.run_node(AssistantInitNode, agent)
        
        self.run_node(VectorStoreInitNode, agent)

        return agent.id