from io import BytesIO

import requests
from core.config import config
from graphs.base import Node
from models import Agent, File, FileType
from models.agent import Status
from openai import OpenAI
from core.posthog_log import posthog_log as posthog


class VectorStoreInitNode(Node):
    """
    Initialize OpenAI Vector Store and associate it with the assistant
    """

    node_name = "Initialize OpenAI Vector Store"

    def run(self, agent: Agent):

        client = OpenAI(api_key=config.OPENAI_API_KEY)

        if not agent.assistant_id:
            raise ValueError("Assistant not initialized")

        
        if agent.vector_store_id:
            self.log("Vector Store already initialized")
            return
        
        vector_store = client.beta.vector_stores.create(
            name=f"rag-store-{agent.id}",
        )
        agent.vector_store_id = vector_store.id
        
        client.beta.assistants.update(
            assistant_id=agent.assistant_id,
            tool_resources={
                "file_search": {"vector_store_ids": [agent.vector_store_id]}
            },
        )
        
        self.db.commit()
        
        posthog.capture(
            "rag_node",
            "Vector Store Created",
            {"agent_id": agent.id, "vector_store_id": vector_store.id},
        )

        