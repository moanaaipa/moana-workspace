from graphs.base import Graph
from models import Agent
from models.agent import Status, AgentType

class AgentInitGraph(Graph):
    """
    Create a new agent and initialize it
    """

    node_name = "Initialize Agent"

    def run(self, user_id: str, language: str) -> str:
        
        agent = Agent(
            status=Status.DONE, 
            progress=0, 
            user_id=user_id,
            prompt="Be useful to the user",
            type=AgentType.RECRUITER,
            language=language
        )
        self.db.add(agent)

        self.db.commit()

        return agent.id