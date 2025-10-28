import json
import uuid
from graphs.base import AgentGraph
from models import File
from sqlalchemy import func, select

from graphs.common.file_processing.parsing import FileParsing
from graphs.trebek.question_generator import QuestionsGenerationNode

from models.quiz import Quiz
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

    def run(self, file_id: str):

        file = self.db.execute(select(File).filter_by(id=file_id)).scalars().one()
        quiz = self.db.execute(select(Quiz).filter_by(agent_id=self.agent.id)).scalars().first()
        
        if quiz is None:
            quiz = Quiz(
                id=str(uuid.uuid4()),
                agent_id=self.agent.id,
                owner_id=self.agent.user_id,
            )
            self.db.add(quiz)
            self.db.commit()

        self.update_file_progress(file, 0)        
        # Parse file - generate and save file.content based on file.type(File, Wenfile, Google drive, and etc)
        self.run_node(FileParsing, file)
        self.update_file_progress(file, 40)        

        # Upload to Questions Generation Node
        self.run_node(QuestionsGenerationNode, quiz.id, file.id)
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

        # Generating quiz name and description
        if total_files_count == parsed_files_count:
            mass_process_file_task.delay(self.agent.id, self.agent.type)