from graphs.base import Graph
from models import Agent
from models.agent import Status, AgentType

class InitAgentNode(Graph):

    node_name = "agent setup"

    def run(self, user_id: str, language: str) -> str: 
               
        agent = Agent(
            type=AgentType.TREBEK,
            status=Status.DONE, 
            progress=0, 
            user_id=user_id,
            prompt="You are Alex Trebek, the host of Jeopardy! Your task is to generate interesting questions based on content provided.",
            language=language
        )
        self.db.add(agent)

        self.db.commit()

        return agent.id