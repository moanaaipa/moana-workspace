import json
from graphs.base import AgentGraph
from models import File, FileType
from sqlalchemy import select, func

from models.agent import Agent

from graphs.common.file_processing.parsing import FileParsing

from redis.lock import Lock

from tasks.agent_tasks import mass_process_file_task, table_parse_file_task

class FileProcess(AgentGraph):

    graph_version = "file_process"

    def update_file_progress(self, file: File, progress: int):
        file.progress = progress
        self.db.commit()
        for workspace in self.agent.workspaces:
            self.notifier.notify(
                workspace.id,
                json.dumps(
                    {
                        "action": "update",
                        "item": "message",
                        "object": file.as_dict(),
                    }
                ),
            )

    def run(self, file_id: str):

        file = self.db.execute(select(File).filter_by(id=file_id)).scalars().one()

        self.update_file_progress(file, 0)        
        self.run_node(FileParsing, file)

        if self.agent.actual_criteria:
            for workspace in self.agent.workspaces:
                table_parse_file_task(workspace.id, file.id, [], self.agent.criteria)
        else:
            file.jsonb = {}

        self.update_file_progress(file, 100)        


        total_files_count = (
            self.db.execute(
                select(func.count(File.id)).filter_by(agent_id=file.agent_id)
            )
            .scalars()
            .one()
        )
        parsed_files_count = None

        with self.redis.lock(f"file_process_{file.agent_id}"):
            self.db.refresh(self.agent)
            self.agent.parsed_files_count += 1
            self.db.commit()            
            parsed_files_count = self.agent.parsed_files_count

        if total_files_count == parsed_files_count and not self.agent.actual_criteria:
            mass_process_file_task.delay(self.agent.id, self.agent.type)

