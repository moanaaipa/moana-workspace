from io import BytesIO

import requests
from core.config import config
from graphs.base import Graph
from models import Agent, File, FileType
from models.agent import Status, AgentType
from openai import OpenAI
from core.posthog_log import posthog_log as posthog

class InitAgentNode(Graph):

    node_name = "agent setup"

    def run(self, user_id: str, language: str) -> str: 
               
        agent = Agent(
            type=AgentType.ARTHUR,
            status=Status.DONE, 
            progress=0, 
            user_id=user_id,
            criteria={},
            actual_criteria={},
            prompt="Be useful to the user",
            language=language
        )
        self.db.add(agent)

        self.db.commit()

        return agent.id