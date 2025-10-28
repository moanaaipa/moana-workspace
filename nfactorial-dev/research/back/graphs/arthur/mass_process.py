from sqlalchemy import and_, func, select
from graphs.base import AgentGraph
from graphs.common.file_processing.prompting import PromptingNode
from models.user import User
from research.back.models.usage import Usage
from .init_table import InitTable

class MassFileProcess(AgentGraph):

    graph_version = "mass_file_process"
    
    def get_usage_info(self):
        usage = self.db.execute(
            select(Usage).where(
                and_(
                    Usage.user_id == self.agent.user_id,
                    Usage.is_active == True,
                    func.json_extract_path_text(Usage.details, 'agent_type') == 'table'
                )
            )
        ).scalar_one_or_none()
        
        return (
            usage.details['files_upload_limit'],
            usage.details['files_uploaded']
        )

    def run(self):
        self.run_node(InitTable, self.agent)
        self.run_node(PromptingNode, self.agent.id)
 