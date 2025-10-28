from sqlalchemy import create_engine
from graphs.base import Graph
from models import Agent
from models.agent import Status, AgentType
from core.config import config
from sqlalchemy.schema import CreateSchema

class AgentInitGraph(Graph):
    """
    Create a new agent and initialize it
    """

    graph_version = "InitAgentGraph"

    def run(self, user_id: str, language: str) -> str:

        agent = Agent(
            status=Status.PARSING, 
            progress=0, 
            user_id=user_id,
            prompt="Be useful to the user",
            type=AgentType.OLEG,
            name="Дата аналитик" if language == "ru" else "Data Analyst",
            faq=[],
            language=language
        )
        self.db.add(agent)

        self.db.commit()
                
        engine = create_engine(config.BA_AI_DB_URL)

        with engine.begin() as connection:
            
            schema_name = f"schema_{agent.id}"
            schema_name = schema_name.replace('-', '_')

            connection.execute(CreateSchema(schema_name))

        return agent.id