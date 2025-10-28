from io import BytesIO

import requests
from core.config import config
from graphs.base import Node
from models import Agent, File, FileType
from models.agent import Status
from openai import OpenAI
from core.posthog_log import posthog_log as posthog


class AssistantInitNode(Node):
    """
    Initialize OpenAI Assistant with file search tool
    """
    
    node_name = "Initialize OpenAI Assistant"

    def run(self, agent: Agent):

        print(agent.id)

        client = OpenAI(api_key=config.OPENAI_API_KEY)

        if agent.assistant_id is not None:
            self.log("Assistant already initialized")           
            return

        assistant = client.beta.assistants.create(
            name=f"rag-{agent.id}",
            instructions=agent.system_prompt,
            model="gpt-4o-mini",
            tools=[{"type": "file_search"}],
        )
        agent.assistant_id = assistant.id

        self.db.commit()

        posthog.capture(
            "rag_node",
            "Assistant Initialized",
            {"agent_id": agent.id, "assistant_id": assistant.id},
        )
