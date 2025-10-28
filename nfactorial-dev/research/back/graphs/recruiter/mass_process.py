import json
from sqlalchemy import and_, func, select
from graphs.base import AgentGraph
from graphs.recruiter.candidate_evaluator import CandidateEvaluator
from models.candidate import Candidate
from models.usage import Usage
class MassFileProcess(AgentGraph):
    graph_version = "mass_file_process"
    
    def update_candidate_status(self, candidate: Candidate):
        self.db.commit()
        for workspace in self.agent.workspaces:
            self.notifier.notify(
                workspace.id,
                json.dumps({
                    "action": "update",
                    "item": "candidate",
                    "object": candidate.as_dict(),
                }),
            )

    def notify_limit_reached(self, remaining_slots: int, limit: int):
        notification = json.dumps({
            "action": "update",
            "item": "message",
            "object": {
                "type": "usage_limit",
                "message": f"Candidate upload limit reached. We will process only {remaining_slots} candidates.",
                "uploaded": limit,
                "limit": limit
            }
        })
        for workspace in self.agent.workspaces:
            self.notifier.notify(workspace.id, notification)
            
    def notify_excel_ready(self):
        notification = json.dumps({
            "action": "update",
            "item": "message",
            "object": {
                "type": "excel_ready",
                "message": "Table is ready for processing"
            }
        })
        for workspace in self.agent.workspaces:
            self.notifier.notify(workspace.id, notification)

    def get_usage_info(self):
        usage = self.db.execute(
            select(Usage).where(
                and_(
                    Usage.user_id == self.agent.user_id,
                    Usage.is_active == True,
                    func.json_extract_path_text(Usage.details, 'agent_type') == 'recruiter'
                )
            )
        ).scalar_one_or_none()
        
        return (
            usage.details['candidates_upload_limit'],
            usage.details['candidates_uploaded']
        )

    def process_candidates(self, candidates, count):
        for candidate in candidates[:count]:
            evaluation = self.run_node(CandidateEvaluator, candidate, self.agent.job_description, self.agent.ideal_candidate_description)
            candidate.evaluation = evaluation
            candidate.status = 'evaluated'
            self.update_candidate_status(candidate)

    def run(self):
        candidates = self.db.execute(
            select(Candidate).filter(
                and_(
                    Candidate.agent_id == self.agent.id,
                    Candidate.status == "extracted"
                )
            )
        ).scalars().all()

        limit, current_count = self.get_usage_info()
        remaining_slots = limit - current_count
        candidates_to_process = min(len(candidates), remaining_slots)

        if candidates_to_process < len(candidates):
            self.notify_limit_reached(candidates_to_process, limit)

        if candidates_to_process > 0:
            self.process_candidates(candidates, candidates_to_process)
            usage = self.db.execute(
                select(Usage).where(
                    and_(
                        Usage.user_id == self.agent.user_id,
                        Usage.is_active == True,
                        func.json_extract_path_text(Usage.details, 'agent_type') == 'recruiter'
                    )
                )
            ).scalar_one_or_none()
            usage.details['candidates_uploaded'] += candidates_to_process
            self.db.commit()
        self.notify_excel_ready()