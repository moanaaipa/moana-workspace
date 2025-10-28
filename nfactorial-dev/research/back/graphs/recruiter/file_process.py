import json
from graphs.base import AgentGraph
from models import File, Candidate, Usage
from sqlalchemy import select, func, and_
from redis.lock import Lock

from graphs.common.file_processing.parsers.excel_tables_parser import ExcelTablesParser
from graphs.common.file_processing.parsing import FileParsing
from graphs.recruiter.candidate_extractor import CandidateExtractor
from graphs.recruiter.candidate_evaluator import CandidateEvaluator
from tasks.agent_tasks import mass_process_file_task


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

    def update_candidate_status(self, candidate: Candidate):
        self.db.commit()
        for workspace in self.agent.workspaces:
            self.notifier.notify(
                workspace.id,
                json.dumps(
                    {
                        "action": "update",
                        "item": "candidate",
                        "object": candidate.as_dict(),
                    }
                ),
            )

    def run(self, file_id: str):
        file = self.db.execute(select(File).filter_by(id=file_id)).scalars().one()
        self.update_file_progress(file, 0)

        # Parse file depending on its extension
        ext = file.file_name.split(".")[-1].lower()
        if ext in ["xls", "xlsx"]:
            self.run_node(ExcelTablesParser, file)
        else:
            self.run_node(FileParsing, file)

        self.update_file_progress(file, 50)

        candidates = self.run_node(CandidateExtractor, file)

        for candidate_data in candidates:
            new_candidate = Candidate(
                agent_id=self.agent.id,
                candidate_data=candidate_data,
                status="extracted"
            )
            self.db.add(new_candidate)
            self.db.commit()
            self.update_candidate_status(new_candidate)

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

        if total_files_count == parsed_files_count:
            mass_process_file_task.delay(self.agent.id, self.agent.type)
