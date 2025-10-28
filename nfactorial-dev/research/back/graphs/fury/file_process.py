import json
from graphs.base import AgentGraph
from models import File, FileType
from sqlalchemy import select, func

from models.agent import Agent
from graphs.common.file_processing.parsing import FileParsing
from graphs.common.file_processing.rag import RAGNode

from graphs.common.file_processing.prompting import PromptingNode

from ..fury.JSONParsing import JSONParsing
from ..fury.SQLing import SqlNode
from redis.lock import Lock

from tasks.agent_tasks import jsonify_file_task, mass_process_file_task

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
        # Parse file - generate and save file.content based on file.type(File, Wenfile, Google drive, and etc)
        self.run_node(FileParsing, file)
        self.update_file_progress(file, 50)        

        # Upload to RAG - file.content is uploaded to RAG (depends only on file.content and not on file.type)
        self.run_node(RAGNode, self.agent.id, file.id)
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

        # Generating prompt and json schema
        if total_files_count == parsed_files_count:
            mass_process_file_task.delay(self.agent.id, self.agent.type)

        # Generating json based on json schema
        if self.agent.criteria is not None and file.jsonb is None:
            jsonify_file_task.delay(self.agent.id, file.id)


class JsonProcess(AgentGraph):

    graph_version = "file_process_json"


    def run(self, file_id: str):
        file = self.db.execute(select(File).filter_by(id=file_id)).scalars().one()
        self.run_node(JSONParsing, self.agent.id, file)
