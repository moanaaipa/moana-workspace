import json
from graphs.base import AgentGraph
from graphs.elvira.kaspi_parsers import ParseDetailedTransactions, ParseAccountDetails, ParseCardDetails
from graphs.elvira.mass_process import MassFileProcess
from models import File, FileType
from sqlalchemy import select, func
from models.agent import Status
from .insighter import Insighter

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
        file_name_no_ext = file.file_name.split('.')[0]

        if file_name_no_ext == 'detailed_info' or file_name_no_ext == 'account_details' or file_name_no_ext == 'card_details':
            parsed_data = []
            if file_name_no_ext == 'detailed_info':
                parsed_data = self.run_node(ParseDetailedTransactions, file)

            if file_name_no_ext == 'account_details':
                parsed_data = self.run_node(ParseAccountDetails, file)

            if file_name_no_ext == 'card_details':
                parsed_data = self.run_node(ParseCardDetails, file)

            self.run_node(MassFileProcess, file.file_name, parsed_data)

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
            self.agent.status = Status.DONE
            self.db.commit()
            self.run_node(Insighter)
