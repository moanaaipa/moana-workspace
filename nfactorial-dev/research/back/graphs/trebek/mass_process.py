from graphs.base import AgentGraph
from graphs.trebek.prompting import PromptingNode

class MassFileProcess(AgentGraph):

    graph_version = "mass_file_process"

    def run(self):
        self.run_node(PromptingNode, self.agent.id)
 