import json
from graphs.base import AgentGraph
from models import File, FileType
from sqlalchemy import select, func

from models.agent import Agent
from graphs.common.file_processing.prompting import PromptingNode

from ..fury.JSONParsing import JSONParsing
from ..fury.SQLing import SqlNode

from redis.lock import Lock

from tasks.agent_tasks import jsonify_file_task

class MassFileProcess(AgentGraph):

    graph_version = "mass_file_process"

    def run(self):
        self.run_node(PromptingNode, self.agent.id)
 
        total_files_count = (
            self.db.execute(
                select(func.count(File.id)).filter_by(agent_id=self.agent.id)
            )
            .scalars()
            .one()
        )

        if self.agent.user.is_premium and total_files_count > 5 and self.agent.criteria is None:
            self.run_node(SqlNode, self.agent.id)

        if self.agent.criteria is not None:
            files = self.db.execute(select(File).filter_by(agent_id=self.agent.id).filter(File.jsonb == None).filter(File.content != None)).scalars().all()
            for file in files:
                jsonify_file_task.delay(self.agent.id, file.id)

